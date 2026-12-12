#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""
STAGE 1 — build_lake.py  (lake layer, standalone)   [beast: needs VizieR mirror / network]

Raw ingest only: pull the source catalog tables and stash them UNTOUCHED in lake/raw/.
No merge, no derive, no cut — that is promote.py. Ported from the monolith's Ingest layer,
including the 2026-11-14 incident amendment (CDS Strasbourg down -> VizieR mirror via
astroquery). Two phases, same as the monolith (the token-burn fix):

  python build_lake.py --discover [--mirror HOST]   # print each table's real columns, then STOP
  python build_lake.py            [--mirror HOST]   # pull the catalog tables -> lake/raw/

Fill the config column_map from --discover output before running promote.py.
"""
import argparse
import json
import os
from datetime import datetime, timezone

PROBE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW_DIR = os.path.join(PROBE_DIR, "lake", "raw")
CATALOGS = ["J/MNRAS/388/261", "J/MNRAS/364/1397"]  # Noutsos+08, Johnston+05
DEFAULT_MIRROR = "vizier.cfa.harvard.edu"
KNOWN_MIRRORS = ["vizier.cfa.harvard.edu", "vizier.idia.ac.za",
                 "vizier.nao.ac.jp", "vizier.china-vo.org"]


def _vizier(mirror):
    from astroquery.vizier import Vizier
    v = Vizier(vizier_server=mirror, columns=["**"])
    v.ROW_LIMIT = -1
    return v


def _tables(mirror):
    v = _vizier(mirror)
    out = {}
    for cat in CATALOGS:
        tl = v.get_catalogs(cat)
        for name in tl.keys():
            out[name] = tl[name].to_pandas()
    if not out:
        raise SystemExit(f"STRICT I/O ABORT: no tables resolved for {CATALOGS} via {mirror}.")
    return out


def discover(mirror):
    tables = _tables(mirror)
    print(f"[DISCOVER] {len(tables)} table(s) via {mirror}:")
    for tname, df in tables.items():
        print("=" * 78)
        print(f"TABLE {tname}  rows={len(df)}")
        print("  columns:", list(df.columns))
        print(df.head(5).to_string(index=False))
    print("\n[DISCOVER] Fill config column_map (spin.pa_col, velocity.pa_col or pm_ra/pm_de), then "
          "run build_lake.py (no --discover) and promote.py.")


def build(mirror):
    os.makedirs(RAW_DIR, exist_ok=True)
    tables = _tables(mirror)
    manifest = {"pulled_utc": datetime.now(timezone.utc).isoformat(), "mirror": mirror,
                "incident_amendment": "CDS Strasbourg down 2026-11-14; pulled via mirror per CDS fallback guidance",
                "tables": {}}
    for tname, df in tables.items():
        fn = tname.replace("/", "_") + "_raw.csv"
        df.to_csv(os.path.join(RAW_DIR, fn), index=False)
        manifest["tables"][tname] = {"file": fn, "rows": int(len(df)), "columns": list(df.columns)}
        print(f"[RAW] {tname} -> lake/raw/{fn}  ({len(df)} rows)")
    with open(os.path.join(RAW_DIR, "RAW_MANIFEST.json"), "w") as f:
        json.dump(manifest, f, indent=2, default=str)
    print("[BUILD] raw ingest complete. NEXT: validate.py --on raw, then promote.py.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--discover", action="store_true")
    ap.add_argument("--mirror", default=DEFAULT_MIRROR, help=f"VizieR mirror (default {DEFAULT_MIRROR}); "
                    f"others: {', '.join(KNOWN_MIRRORS[1:])}")
    args = ap.parse_args()
    (discover if args.discover else build)(args.mirror)


if __name__ == "__main__":
    main()
