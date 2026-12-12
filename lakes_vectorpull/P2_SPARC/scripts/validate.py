#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================
"""
STAGE 2 / 4 — validate.py (P2_SPARC lake layer, standalone)

    python validate.py --on raw
    python validate.py --on promoted
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

PROBE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

REQ_PROMOTED = [
    "galaxy", "split", "Q", "D_mpc", "e_D_mpc", "Inc_deg", "e_Inc_deg",
    "R_kpc", "Reff_kpc", "Vobs_kms", "e_Vobs_kms", "Vgas_kms", "Vdisk_kms", "Vbul_kms",
    "g_obs", "g_gas", "g_disk", "g_bul", "g_star", "g_bar",
    "radius_norm", "surface_brightness", "gas_fraction",
    "err_kin_dex", "err_tot_dex",
]


def validate_raw():
    raw_dir = os.path.join(PROBE_DIR, "lake", "raw")
    for fn in ("SPARC_Lelli2016c.mrt", "MassModels_Lelli2016c.mrt"):
        fp = os.path.join(raw_dir, fn)
        if not os.path.isfile(fp) or os.path.getsize(fp) < 5000:
            raise SystemExit(f"VALIDATE:RAW ABORT — missing or tiny {fp}")
    print("[VALIDATE:RAW] PASS — SPARC_Lelli2016c.mrt and MassModels_Lelli2016c.mrt present.")


def validate_promoted():
    fp = os.path.join(PROBE_DIR, "lake", "promoted", "P2_SPARC_lake.csv")
    if not os.path.isfile(fp):
        raise SystemExit(f"VALIDATE:PROMOTED ABORT — {fp} missing.")
    df = pd.read_csv(fp)
    missing = [c for c in REQ_PROMOTED if c not in df.columns]
    if missing:
        raise SystemExit(f"VALIDATE:PROMOTED ABORT — missing columns: {missing}")
    num_cols = [c for c in REQ_PROMOTED if c not in ("galaxy", "split")]
    for c in num_cols:
        arr = df[c].to_numpy(float)
        if not np.isfinite(arr).all():
            raise SystemExit(f"VALIDATE:PROMOTED ABORT — non-finite values in '{c}'.")
    if (df["g_obs"] <= 0).any() or (df["g_bar"] <= 0).any():
        raise SystemExit("VALIDATE:PROMOTED ABORT — non-positive g_obs or g_bar.")
    if not set(df["split"].unique()).issubset({"train", "test"}):
        raise SystemExit("VALIDATE:PROMOTED ABORT — invalid split labels.")
    n_gal = df["galaxy"].nunique()
    n_train = df.loc[df["split"] == "train", "galaxy"].nunique()
    n_test = df.loc[df["split"] == "test", "galaxy"].nunique()
    if n_train < 50 or n_test < 30:
        raise SystemExit(f"VALIDATE:PROMOTED ABORT — split too small (train={n_train}, test={n_test}).")
    print(
        f"[VALIDATE:PROMOTED] PASS — {len(df)} radial points across {n_gal} galaxies "
        f"(train={n_train}, test={n_test})."
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--on", choices=["raw", "promoted"], required=True)
    args = ap.parse_args()
    if args.on == "raw":
        validate_raw()
    else:
        validate_promoted()


if __name__ == "__main__":
    main()