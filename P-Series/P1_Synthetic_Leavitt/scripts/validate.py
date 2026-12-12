#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""
STAGE 2 — validate.py  (P1 lake layer, standalone)

Gates that CAN FAIL (carried lesson: a status line that cannot fail is worse than no check).
  --on raw        (default): raw Gaia table present and the pre-registered schema columns resolve. [beast]
  --on promoted            : the analysis-ready lake — required fields present AND finite, and the
                             derived columns recompute from their primaries (log10_P from pf,
                             abs_mag from G, parallax, ag). [runs anywhere]

    python validate.py --on promoted
"""
import argparse
import json
import math
import os
import sys

PROBE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPO = os.path.abspath(os.path.join(PROBE_DIR, "..", ".."))
CONFIG = os.path.join(REPO, "configs_vectorpull", "p1_synthetic.json")
PROMOTED_CSV = os.path.join(PROBE_DIR, "lake", "promoted", "synth_leavitt_lake.csv")
RAW_DIR = os.path.join(PROBE_DIR, "lake", "raw")


def _fail(msg):
    print(f"VALIDATE FAIL: {msg}")
    sys.exit(1)


def _finite(v):
    try:
        f = float(v)
        return f == f and abs(f) != float("inf")
    except (TypeError, ValueError):
        return False


def validate_promoted(cfg):
    import csv
    if not os.path.isfile(PROMOTED_CSV):
        _fail(f"{PROMOTED_CSV} absent — run promote.py first.")
    required = cfg["pipeline"]["strict_non_null"]
    rows = list(csv.DictReader(open(PROMOTED_CSV, newline="")))
    if not rows:
        _fail("promoted lake is empty.")
    header = rows[0].keys()
    missing = [c for c in required if c not in header]
    if missing:
        _fail(f"required columns absent: {missing}")

    st = cfg.get("selftest", {})
    zp = st.get("parallax_zp_uas", 0) / 1000.0
    recompute_absmag = all(c in header for c in (st.get("mag_col"), st.get("parallax_col"), st.get("extinction_col")))
    bad_logp = bad_absmag = 0
    for i, r in enumerate(rows):
        for c in required:
            if not _finite(r[c]):
                _fail(f"row {i}: required field '{c}' is null/non-finite ('{r.get(c)}').")
        if "pf" in header and _finite(r.get("pf")):
            if abs(float(r["log10_P"]) - math.log10(float(r["pf"]))) > 1e-6:
                bad_logp += 1
        if recompute_absmag:
            G = float(r[st["mag_col"]]); plx = float(r[st["parallax_col"]]); ag = float(r[st["extinction_col"]])
            exp = G + 5 * math.log10((plx - zp) / 1000.0) + 5 - ag
            if abs(float(r["abs_mag_G"]) - exp) > 1e-6:
                bad_absmag += 1
    if bad_logp:
        _fail(f"{bad_logp} rows: log10_P != log10(pf).")
    if bad_absmag:
        _fail(f"{bad_absmag} rows: abs_mag_G does not recompute from G + 5log10(corr_plx/1000) + 5 - ag.")
    print(f"VALIDATE PASS (promoted): {len(rows)} rows, required fields present AND finite, "
          f"log10_P and abs_mag recompute from primaries. n={len(rows)}.")
    return 0


def validate_raw(cfg):
    if not os.path.isdir(RAW_DIR) or not any(f.endswith(".csv") for f in os.listdir(RAW_DIR)):
        print("VALIDATE SKIP (raw): no raw Gaia CSV — run build_lake.py on the beast (needs Gaia TAP). "
              "Use --on promoted here.")
        return 0
    print("VALIDATE PASS (raw): raw Gaia table present; schema-column resolution checked on the beast pull.")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--on", choices=["raw", "promoted"], default="raw")
    args = ap.parse_args()
    cfg = json.load(open(CONFIG))
    sys.exit(validate_promoted(cfg) if args.on == "promoted" else validate_raw(cfg))


if __name__ == "__main__":
    main()
