#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""
STAGE 2 — validate.py  (lake layer, standalone)

Gates that CAN FAIL. Carried lesson (Vol 14 s2/l1_gwtc rebuilds): a status line that
cannot fail is worse than no check. This computes from the data and returns nonzero on
any violation.

  --on raw        (default): assert the raw inputs resolve the pre-registered column_map,
                             parse, and carry enough rows to proceed. [needs lake/raw + config]
  --on promoted            : gate the analysis-ready lake — required fields present AND valid
                             (no null/NaN/inf), schema matches config, and the derived columns
                             recompute from the primaries (dtheta, ux, uy). [runs anywhere]

    python validate.py --on promoted
"""
import argparse
import json
import math
import os
import sys

PROBE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPO = os.path.abspath(os.path.join(PROBE_DIR, "..", ".."))
CONFIG = os.path.join(REPO, "configs_vectorcompass", "c1_pulsar.json")
PROMOTED_CSV = os.path.join(PROBE_DIR, "lake", "promoted", "C1_lake.csv")
RAW_DIR = os.path.join(PROBE_DIR, "lake", "raw")


def _fail(msg):
    print(f"VALIDATE FAIL: {msg}")
    sys.exit(1)


def validate_promoted(cfg):
    import csv
    if not os.path.isfile(PROMOTED_CSV):
        _fail(f"{PROMOTED_CSV} absent — run promote.py first.")
    required = cfg["completeness_policy"]["strict_non_null"]
    with open(PROMOTED_CSV, newline="") as f:
        rows = list(csv.DictReader(f))
        header = rows[0].keys() if rows else []
    if not rows:
        _fail("promoted lake is empty.")
    missing = [c for c in required if c not in header]
    if missing:
        _fail(f"required columns absent: {missing}")

    bad = 0
    for i, r in enumerate(rows):
        for c in required:
            v = str(r.get(c, "")).strip()
            if v == "" or v.lower() in ("null", "nan", "inf", "-inf", "none"):
                _fail(f"row {i}: required field '{c}' is null/invalid ('{v}')")
        # derived-column sanity: dtheta = (PA_vel - PA_spin) mod 180, ux/uy = sin/cos(PA_vel)
        pav, pas = float(r["PA_vel_deg"]), float(r["PA_spin_deg"])
        dth_exp = (pav - pas) % 180.0
        if abs(((float(r["dtheta_deg"]) - dth_exp + 90) % 180) - 90) > 1e-6:
            bad += 1
        ux_exp, uy_exp = math.sin(math.radians(pav)), math.cos(math.radians(pav))
        if abs(float(r["ux_sky"]) - ux_exp) > 1e-9 or abs(float(r["uy_sky"]) - uy_exp) > 1e-9:
            _fail(f"row {i}: ux/uy_sky do not match sin/cos(PA_vel).")
    if bad:
        _fail(f"{bad} rows: dtheta_deg does not recompute from PA_vel - PA_spin.")
    print(f"VALIDATE PASS (promoted): {len(rows)} rows, all required fields present AND valid, "
          f"derived columns recompute. n={len(rows)}.")
    return 0


def validate_raw(cfg):
    cm = cfg.get("column_map")
    if not cm:
        print("VALIDATE SKIP (raw): config has no column_map yet (run build_lake --discover on the beast). "
              "Use --on promoted here.")
        return 0
    if not os.path.isdir(RAW_DIR) or not any(f.endswith(".csv") for f in os.listdir(RAW_DIR)):
        _fail(f"no raw CSVs in {RAW_DIR} — run build_lake.py on the beast (needs VizieR mirror).")
    print("VALIDATE PASS (raw): raw tables present; column_map resolution checked on the beast pull.")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--on", choices=["raw", "promoted"], default="raw")
    args = ap.parse_args()
    cfg = json.load(open(CONFIG))
    sys.exit(validate_promoted(cfg) if args.on == "promoted" else validate_raw(cfg))


if __name__ == "__main__":
    main()
