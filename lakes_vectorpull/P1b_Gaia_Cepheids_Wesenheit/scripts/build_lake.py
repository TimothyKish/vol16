#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================
"""
STAGE 1 — build_lake.py (P1b Wesenheit lake layer, standalone)

Two-stage batched raw ingest against Gaia DR3:
  1) Pull DCEP + FUNDAMENTAL Cepheids from gaiadr3.vari_cepheid (small table, no join).
  2) Batch source_id IN (...) lookups against gaiadr3.gaia_source (primary-key index seek)
     with parallax_over_error > 10 and ruwe < 1.4.
  3) Merge locally in pandas and write lake/raw/gaia_dr3_dcep_fundamental_raw.csv.

    python build_lake.py [--batch-size 300] [--limit N]
"""
import argparse
import io
import json
import os
import re
import time
from datetime import datetime, timezone

import pandas as pd
import requests

PROBE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW_DIR = os.path.join(PROBE_DIR, "lake", "raw")

TAP_ENDPOINTS = [
    ("ESA_ESAC", "https://gea.esac.esa.int/tap-server/tap/sync"),
    ("ARI_Heidelberg", "https://gaia.ari.uni-heidelberg.de/tap/sync"),
]

ADQL_CEPHEIDS = """
SELECT TOP 50000
    source_id, type_best_classification, mode_best_classification, pf, pf_error
FROM gaiadr3.vari_cepheid
WHERE pf IS NOT NULL
  AND type_best_classification = 'DCEP'
  AND mode_best_classification = 'FUNDAMENTAL'
ORDER BY source_id ASC
""".strip()

ADQL_SOURCE_TEMPLATE = """
SELECT
    source_id, ra, dec,
    phot_g_mean_mag, phot_g_mean_flux_over_error,
    phot_bp_mean_mag, phot_bp_mean_flux_over_error,
    phot_rp_mean_mag, phot_rp_mean_flux_over_error,
    bp_rp,
    parallax, parallax_error, parallax_over_error,
    ag_gspphot, mh_gspphot, ruwe
FROM gaiadr3.gaia_source
WHERE source_id IN ({id_list})
  AND parallax_over_error > 10
  AND ruwe < 1.4
""".strip()


def _extract_error(text):
    m = re.search(r'QUERY_STATUS["\']?\s+value=["\']ERROR["\'][^>]*>(.*?)</INFO>', text, re.S)
    if m:
        return m.group(1).strip().replace("\n", " ")[:220]
    return text.strip().replace("\n", " ")[:220]


def run_tap_query(session, query, endpoints=TAP_ENDPOINTS, retries=3, timeout=90):
    errors = []
    for name, url in endpoints:
        for attempt in range(1, retries + 1):
            try:
                resp = session.post(
                    url,
                    data={
                        "REQUEST": "doQuery",
                        "LANG": "ADQL",
                        "FORMAT": "csv",
                        "MAXREC": "50000",
                        "QUERY": query,
                    },
                    timeout=timeout,
                )
                if resp.status_code != 200:
                    msg = f"{name} (try {attempt}): HTTP {resp.status_code} - {_extract_error(resp.text)}"
                    print(f"  [WARN] {msg}")
                    errors.append(msg)
                    time.sleep(2 * attempt)
                    continue
                text = resp.text.lstrip()
                if not text or text.startswith("<"):
                    msg = f"{name} (try {attempt}): XML/error body - {_extract_error(text)}"
                    print(f"  [WARN] {msg}")
                    errors.append(msg)
                    time.sleep(2 * attempt)
                    continue
                tbl = pd.read_csv(io.StringIO(text))
                return tbl, name, url
            except Exception as exc:
                msg = f"{name} (try {attempt}): {type(exc).__name__}: {exc}"
                print(f"  [WARN] {msg}")
                errors.append(msg)
                time.sleep(2 * attempt)
    raise SystemExit("STRICT I/O ABORT: TAP query failed on all mirrors:\n  - " + "\n  - ".join(errors))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch-size", type=int, default=300, help="source_ids per gaia_source batch")
    ap.add_argument("--limit", type=int, default=None, help="optional TOP N cepheids for a quick test")
    args = ap.parse_args()
    os.makedirs(RAW_DIR, exist_ok=True)

    session = requests.Session()

    # Stage 1: pull vari_cepheid alone (small table, zero join)
    q_cep = ADQL_CEPHEIDS
    if args.limit:
        q_cep = q_cep.replace("TOP 50000", f"TOP {args.limit}", 1)
    print("[STAGE 1] Pulling DCEP FUNDAMENTAL list from gaiadr3.vari_cepheid ...")
    cep_df, mirror_name, mirror_url = run_tap_query(session, q_cep)
    if cep_df.empty or "source_id" not in cep_df.columns:
        raise SystemExit("STRICT I/O ABORT: Stage 1 returned zero Cepheids.")
    cep_df["source_id"] = cep_df["source_id"].astype("int64")
    ids = cep_df["source_id"].tolist()
    print(f"  [OK] {mirror_name}: {len(ids)} DCEP FUNDAMENTAL Cepheids fetched.")

    # Prioritize the mirror that just succeeded
    ordered_endpoints = [(mirror_name, mirror_url)] + [
        ep for ep in TAP_ENDPOINTS if ep[0] != mirror_name
    ]

    # Stage 2: batched primary-key lookup on gaia_source
    n_batches = (len(ids) + args.batch_size - 1) // args.batch_size
    print(f"[STAGE 2] Fetching gaia_source photometry/astrometry in {n_batches} batches of {args.batch_size} ...")
    src_chunks = []
    for i in range(n_batches):
        batch_ids = ids[i * args.batch_size : (i + 1) * args.batch_size]
        id_list = ",".join(str(x) for x in batch_ids)
        q_src = ADQL_SOURCE_TEMPLATE.format(id_list=id_list)
        chunk, used_mirror, _ = run_tap_query(session, q_src, endpoints=ordered_endpoints)
        if not chunk.empty:
            chunk["source_id"] = chunk["source_id"].astype("int64")
            src_chunks.append(chunk)
        print(f"  [BATCH {i + 1:02d}/{n_batches:02d}] {used_mirror}: +{len(chunk)} rows (S/N>10 & ruwe<1.4)")
        time.sleep(0.25)

    if not src_chunks:
        raise SystemExit("STRICT I/O ABORT: Stage 2 returned zero matching gaia_source rows.")

    src_df = pd.concat(src_chunks, ignore_index=True).drop_duplicates(subset=["source_id"])
    merged = pd.merge(cep_df, src_df, on="source_id", how="inner")
    merged = merged.sort_values("source_id", ascending=True).reset_index(drop=True)

    out = os.path.join(RAW_DIR, "gaia_dr3_dcep_fundamental_raw.csv")
    merged.to_csv(out, index=False)
    print(f"[RAW] {len(merged)} rows -> lake/raw/gaia_dr3_dcep_fundamental_raw.csv")

    with open(os.path.join(RAW_DIR, "RAW_MANIFEST.json"), "w") as f:
        json.dump({
            "pulled_utc": datetime.now(timezone.utc).isoformat(),
            "tap_mirror_primary": mirror_name,
            "tap_url_primary": mirror_url,
            "stage1_vari_cepheid_rows": int(len(cep_df)),
            "stage2_batches": int(n_batches),
            "batch_size": int(args.batch_size),
            "rows": int(len(merged)),
            "columns": list(merged.columns),
            "adql_stage1": q_cep,
            "adql_stage2_template": ADQL_SOURCE_TEMPLATE,
        }, f, indent=2)
    print("[BUILD] raw ingest complete. NEXT: validate.py --on raw, then promote.py.")


if __name__ == "__main__":
    main()