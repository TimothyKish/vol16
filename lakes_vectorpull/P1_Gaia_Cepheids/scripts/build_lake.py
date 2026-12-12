#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""
STAGE 1 — build_lake.py  (P1 lake layer, standalone)   [beast: needs Gaia TAP / network]

Raw ingest only: run the pre-registered ADQL against the Gaia DR3 archive (vari_cepheid x
gaia_source) and stash the untouched result in lake/raw/. No cuts, no derive — that is promote.py.
The cuts + extinction error columns follow the AM-LAKE-02 review.

    python build_lake.py [--limit N]
"""
import argparse
import os
from datetime import datetime, timezone

PROBE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW_DIR = os.path.join(PROBE_DIR, "lake", "raw")

ADQL = """
SELECT
    c.source_id, c.type_best_classification, c.mode_best_classification, c.pf, c.pf_error,
    s.ra, s.dec, s.phot_g_mean_mag, s.phot_g_mean_flux_over_error,
    s.parallax, s.parallax_error, s.parallax_over_error,
    s.ag_gspphot, s.ag_gspphot_lower, s.ag_gspphot_upper, s.mh_gspphot, s.ruwe
FROM gaiadr3.vari_cepheid AS c
INNER JOIN gaiadr3.gaia_source AS s ON c.source_id = s.source_id
WHERE s.parallax_over_error > 10
  AND c.pf IS NOT NULL
  AND c.type_best_classification = 'DCEP'
  AND s.ruwe < 1.4
ORDER BY c.source_id ASC
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None, help="optional TOP N for a quick pull")
    args = ap.parse_args()
    os.makedirs(RAW_DIR, exist_ok=True)

    from astroquery.gaia import Gaia
    q = ADQL
    if args.limit:
        q = q.replace("SELECT ", f"SELECT TOP {args.limit} ", 1)
    print("[PULL] Gaia DR3 vari_cepheid x gaia_source (DCEP, ruwe<1.4, S/N>10) ...")
    job = Gaia.launch_job_async(q)
    tbl = job.get_results().to_pandas()
    if tbl.empty:
        raise SystemExit("STRICT I/O ABORT: Gaia returned zero rows (check live DR3 schema names).")
    out = os.path.join(RAW_DIR, "gaia_dr3_dcep_raw.csv")
    tbl.to_csv(out, index=False)
    print(f"[RAW] {len(tbl)} rows -> lake/raw/gaia_dr3_dcep_raw.csv")
    with open(os.path.join(RAW_DIR, "RAW_MANIFEST.json"), "w") as f:
        import json
        json.dump({"pulled_utc": datetime.now(timezone.utc).isoformat(),
                   "rows": int(len(tbl)), "columns": list(tbl.columns), "adql": ADQL}, f, indent=2)
    print("[BUILD] raw ingest complete. NEXT: validate.py --on raw, then promote.py.")


if __name__ == "__main__":
    main()
