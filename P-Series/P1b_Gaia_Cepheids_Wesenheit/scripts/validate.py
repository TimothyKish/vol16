#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================
"""STAGE 2/4 — validate.py (P1b Wesenheit lake layer)."""
import argparse
import glob
import os
import numpy as np
import pandas as pd

PROBE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW_REQ = ["source_id", "pf", "phot_g_mean_mag", "phot_bp_mean_mag", "phot_rp_mean_mag",
           "bp_rp", "parallax", "parallax_error", "parallax_over_error", "ruwe"]
PROM_REQ = RAW_REQ + ["parallax_zp_mas", "log10_P", "W_G", "abs_W_G", "abs_W_G_err"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--on", choices=["raw", "promoted"], required=True)
    args = ap.parse_args()

    target_dir = os.path.join(PROBE_DIR, "lake", args.on)
    csvs = sorted(glob.glob(os.path.join(target_dir, "*.csv")))
    if not csvs:
        raise SystemExit(f"VALIDATE ABORT: no CSV found in {target_dir}")
    df = pd.read_csv(csvs[0])

    req = RAW_REQ if args.on == "raw" else PROM_REQ
    missing = [c for c in req if c not in df.columns]
    if missing:
        raise SystemExit(f"VALIDATE ABORT: missing columns {missing}")
    if len(df) < 20:
        raise SystemExit(f"VALIDATE ABORT: too few rows ({len(df)})")

    if args.on == "promoted":
        for c in ("log10_P", "W_G", "abs_W_G"):
            vals = df[c].to_numpy(float)
            if not np.isfinite(vals).all():
                raise SystemExit(f"VALIDATE ABORT: non-finite values in '{c}'")
        if df["source_id"].duplicated().any():
            raise SystemExit("VALIDATE ABORT: duplicate source_id in promoted lake")
        if (df["mode_best_classification"] != "FUNDAMENTAL").any():
            raise SystemExit("VALIDATE ABORT: non-FUNDAMENTAL mode leaked into promoted lake")

    print(f"[VALIDATE:{args.on.upper()}] PASS — {len(df)} rows, {len(df.columns)} cols ({os.path.basename(csvs[0])}).")


if __name__ == "__main__":
    main()