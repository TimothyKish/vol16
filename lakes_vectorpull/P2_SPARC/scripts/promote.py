#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================
"""
STAGE 3 — promote.py (P2_SPARC lake layer, standalone)

Parses the official SPARC MRT tables, applies canonical McGaugh+2016 quality
cuts (Q in {1, 2}, Inc >= 30 deg, e_Vobs/Vobs <= 0.10, g_obs > 0, g_bar > 0),
computes SI accelerations (g_obs, g_gas, g_disk, g_bul, g_star, g_bar), allowed
non-leaky features (radius_norm, surface_brightness, gas_fraction), both
observational error budgets in dex (kinematic-only and full w/ 25% M/L scatter),
and assigns a deterministic SHA-256 galaxy-level train/test split (~67/33).

    python promote.py
"""
import hashlib
import json
import os
from datetime import datetime, timezone

import numpy as np
import pandas as pd

PROBE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW_DIR = os.path.join(PROBE_DIR, "lake", "raw")
PROMOTED = os.path.join(PROBE_DIR, "lake", "promoted")

# Exact SI conversion: (km/s)^2 / kpc -> m/s^2
KPC_M = 3.0856775814913673e19
KMS2_PER_KPC_TO_SI = 1.0e6 / KPC_M

# Canonical McGaugh-Lelli-Schombert (2016) fiducial mass-to-light ratios at 3.6 um
UPSILON_DISK_FID = 0.5
UPSILON_BUL_FID = 0.7
G_DAGGER_FID = 1.2e-10
ML_SCATTER_DEX = 0.11  # ~25% stellar M/L uncertainty (McGaugh+2016)
SPLIT_SALT = "SPARC_VOL16_SPLIT_V1"


def _parse_mrt_after_last_rule(path):
    """Return data lines strictly following the final '---' header rule in an AAS MRT file."""
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    last_rule = -1
    for i, ln in enumerate(lines):
        if ln.strip().startswith("---") and set(ln.strip()) == {"-"}:
            last_rule = i
    if last_rule < 0:
        raise SystemExit(f"PROMOTE ABORT: could not locate MRT header divider in {path}")
    return [ln for ln in lines[last_rule + 1 :] if ln.strip()]


def load_galaxy_table(path):
    rows = []
    for ln in _parse_mrt_after_last_rule(path):
        toks = ln.split()
        if len(toks) < 18:
            continue
        rows.append({
            "galaxy": toks[0].strip(),
            "T_hubble": int(toks[1]),
            "D_mpc": float(toks[2]),
            "e_D_mpc": float(toks[3]),
            "f_D": int(toks[4]),
            "Inc_deg": float(toks[5]),
            "e_Inc_deg": float(toks[6]),
            "L36_1e9": float(toks[7]),
            "e_L36_1e9": float(toks[8]),
            "Reff_kpc": float(toks[9]),
            "SBeff": float(toks[10]),
            "Rdisk_kpc": float(toks[11]),
            "SBdisk_gal": float(toks[12]),
            "MHI_1e9": float(toks[13]),
            "RHI_kpc": float(toks[14]),
            "Vflat_kms": float(toks[15]),
            "e_Vflat_kms": float(toks[16]),
            "Q": int(toks[17]),
        })
    df = pd.DataFrame(rows)
    if len(df) < 150:
        raise SystemExit(f"PROMOTE ABORT: parsed only {len(df)} galaxies from {path}")
    return df


def load_mass_models(path):
    rows = []
    for ln in _parse_mrt_after_last_rule(path):
        toks = ln.split()
        if len(toks) < 9:
            continue
        rows.append({
            "galaxy": toks[0].strip(),
            "D_mm_mpc": float(toks[1]),
            "R_kpc": float(toks[2]),
            "Vobs_kms": float(toks[3]),
            "e_Vobs_kms": float(toks[4]),
            "Vgas_kms": float(toks[5]),
            "Vdisk_kms": float(toks[6]),
            "Vbul_kms": float(toks[7]),
            "SBdisk": float(toks[8]),
            "SBbul": float(toks[9]) if len(toks) > 9 else 0.0,
        })
    df = pd.DataFrame(rows)
    if len(df) < 2000:
        raise SystemExit(f"PROMOTE ABORT: parsed only {len(df)} radial rows from {path}")
    return df


def assign_split(galaxy_name):
    h = hashlib.sha256(f"{SPLIT_SALT}:{galaxy_name}".encode("utf-8")).hexdigest()
    bucket = int(h[:8], 16) % 100
    return "train" if bucket < 67 else "test"


def main():
    gal_path = os.path.join(RAW_DIR, "SPARC_Lelli2016c.mrt")
    mm_path = os.path.join(RAW_DIR, "MassModels_Lelli2016c.mrt")
    gal = load_galaxy_table(gal_path)
    mm = load_mass_models(mm_path)

    n_gal_raw = len(gal)
    n_rows_raw = len(mm)

    # Merge galaxy properties onto radial profiles
    df = pd.merge(mm, gal, on="galaxy", how="inner")
    n_after_merge = len(df)

    # Canonical McGaugh+2016 quality cuts
    mask_q = df["Q"].isin([1, 2])
    mask_inc = df["Inc_deg"] >= 30.0
    mask_pos = (df["R_kpc"] > 0.0) & (df["Vobs_kms"] > 0.0) & (df["Reff_kpc"] > 0.0)
    mask_vrel = (df["e_Vobs_kms"] / df["Vobs_kms"]) <= 0.10
    df = df[mask_q & mask_inc & mask_pos & mask_vrel].copy()

    # Signed quadratic velocity -> SI accelerations
    R = df["R_kpc"].to_numpy(float)
    vobs = df["Vobs_kms"].to_numpy(float)
    vgas = df["Vgas_kms"].to_numpy(float)
    vdisk = df["Vdisk_kms"].to_numpy(float)
    vbul = df["Vbul_kms"].to_numpy(float)

    df["g_obs"] = (vobs ** 2 / R) * KMS2_PER_KPC_TO_SI
    df["g_gas"] = (vgas * np.abs(vgas) / R) * KMS2_PER_KPC_TO_SI
    df["g_disk"] = UPSILON_DISK_FID * (vdisk * np.abs(vdisk) / R) * KMS2_PER_KPC_TO_SI
    df["g_bul"] = UPSILON_BUL_FID * (vbul * np.abs(vbul) / R) * KMS2_PER_KPC_TO_SI
    df["g_star"] = df["g_disk"] + df["g_bul"]
    df["g_bar"] = df["g_star"] + df["g_gas"]

    # Require positive total baryonic acceleration
    n_before_gbar = len(df)
    df = df[(df["g_obs"] > 0.0) & (df["g_bar"] > 0.0)].copy()
    n_dropped_nonpos_gbar = n_before_gbar - len(df)

    # Allowed non-leaky features (pull_sparc.json)
    df["radius_norm"] = df["R_kpc"] / df["Reff_kpc"]
    df["surface_brightness"] = df["SBdisk"] + df["SBbul"]
    df["gas_fraction"] = np.clip(df["g_gas"], 0.0, None) / df["g_bar"]

    # Observational error propagation in dex (log10 g_obs vs RAR)
    ln10 = np.log(10.0)
    err_v_dex = (2.0 / ln10) * (df["e_Vobs_kms"] / df["Vobs_kms"])
    inc_rad = np.deg2rad(df["Inc_deg"])
    e_inc_rad = np.deg2rad(df["e_Inc_deg"])
    err_inc_dex = (2.0 / ln10) * (e_inc_rad / np.tan(inc_rad))
    err_d_dex = (1.0 / ln10) * (df["e_D_mpc"] / df["D_mpc"])

    # Kinematic-only observational error (no assumed M/L scatter)
    df["err_kin_dex"] = np.sqrt(err_v_dex ** 2 + err_inc_dex ** 2 + err_d_dex ** 2)

    # Full McGaugh+2016 error including 25% (0.11 dex) stellar M/L scatter propagated via d(log g_RAR)/d(log g_bar)
    x = np.sqrt(df["g_bar"] / G_DAGGER_FID)
    ex = np.exp(-x)
    # RAR: g_rar = g_bar / (1 - exp(-x)); local slope d(log g_rar)/d(log g_bar)
    rar_slope = 1.0 - (0.5 * x * ex) / (1.0 - ex)
    f_star = np.clip(df["g_star"] / df["g_bar"], 0.0, 1.0)
    err_ml_dex = rar_slope * f_star * ML_SCATTER_DEX
    df["err_tot_dex"] = np.sqrt(df["err_kin_dex"] ** 2 + err_ml_dex ** 2)

    # Deterministic galaxy-level train / test split
    df["split"] = df["galaxy"].map(assign_split)
    df = df.sort_values(["galaxy", "R_kpc"], ascending=[True, True]).reset_index(drop=True)

    os.makedirs(PROMOTED, exist_ok=True)
    out_csv = os.path.join(PROMOTED, "P2_SPARC_lake.csv")
    df.to_csv(out_csv, index=False)

    n_gal_final = int(df["galaxy"].nunique())
    n_train = int(df.loc[df["split"] == "train", "galaxy"].nunique())
    n_test = int(df.loc[df["split"] == "test", "galaxy"].nunique())
    prov = {
        "lake": "P2_SPARC",
        "source": "Lelli, McGaugh & Schombert (2016), AJ 152, 157 (SPARC)",
        "quality_cuts": [
            "Q in {1, 2}",
            "Inc_deg >= 30.0",
            "R_kpc > 0, Vobs_kms > 0, Reff_kpc > 0",
            "e_Vobs_kms / Vobs_kms <= 0.10",
            "g_bar > 0 (dropped non-positive baryonic rows)",
        ],
        "fiducial_mass_to_light": {
            "upsilon_disk": UPSILON_DISK_FID,
            "upsilon_bulge": UPSILON_BUL_FID,
            "g_dagger_m_s2": G_DAGGER_FID,
            "ml_scatter_dex": ML_SCATTER_DEX,
        },
        "counts": {
            "galaxies_raw": n_gal_raw,
            "rows_raw": n_rows_raw,
            "rows_after_merge": n_after_merge,
            "rows_dropped_nonpos_gbar": int(n_dropped_nonpos_gbar),
            "rows_final": int(len(df)),
            "galaxies_final": n_gal_final,
            "galaxies_train": n_train,
            "galaxies_test": n_test,
            "rows_train": int((df["split"] == "train").sum()),
            "rows_test": int((df["split"] == "test").sum()),
        },
        "split_rule": f"sha256('{SPLIT_SALT}:' + galaxy)[:8] % 100 < 67 -> train else test",
        "promoted_utc": datetime.now(timezone.utc).isoformat(),
        "unit_of_independence": "galaxy",
    }
    with open(os.path.join(PROMOTED, "PROVENANCE.json"), "w") as f:
        json.dump(prov, f, indent=2)

    print(
        f"PROMOTED: {len(df)} radial points across {n_gal_final} SPARC galaxies "
        f"(train={n_train} gal, test={n_test} gal) -> lake/promoted/P2_SPARC_lake.csv"
    )
    print("  NEXT: validate.py --on promoted, then seal.py.")


if __name__ == "__main__":
    main()