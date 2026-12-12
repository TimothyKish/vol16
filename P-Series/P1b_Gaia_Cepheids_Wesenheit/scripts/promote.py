#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================
"""
STAGE 3 — promote.py (P1b Wesenheit lake layer, standalone)

Raw -> promoted. Strict completeness on G, BP, RP, bp_rp, pf, parallax, ruwe
(zero COALESCE), FUNDAMENTAL mode verified, pf > 0, dedup source_id, Lindegren ZP (+0.017 mas),
reddening-free Wesenheit W_G = G - 1.90*(BP - RP), abs_W_G, and propagated error budget.
"""
import glob
import json
import os
from datetime import datetime, timezone

import numpy as np
import pandas as pd

PROBE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPO = os.path.abspath(os.path.join(PROBE_DIR, "..", ".."))
CONFIG = os.path.join(REPO, "configs_vectorpull", "p1b_cepheids_wesenheit.json")
RAW_DIR = os.path.join(PROBE_DIR, "lake", "raw")
PROMOTED = os.path.join(PROBE_DIR, "lake", "promoted")

R_G = 1.90
REQ = ["source_id", "pf", "phot_g_mean_mag", "phot_g_mean_flux_over_error",
       "phot_bp_mean_mag", "phot_bp_mean_flux_over_error",
       "phot_rp_mean_mag", "phot_rp_mean_flux_over_error",
       "bp_rp", "parallax", "parallax_error", "parallax_over_error", "ruwe"]


def main():
    cfg = json.load(open(CONFIG))
    raws = sorted(glob.glob(os.path.join(RAW_DIR, "*.csv")))
    if not raws:
        raise SystemExit(f"PROMOTE ABORT: no raw Gaia CSV in {RAW_DIR}. Run build_lake.py first.")
    raw = pd.read_csv(raws[0])
    rows_raw = len(raw)
    rows_null_color = int(raw[["phot_bp_mean_mag", "phot_rp_mean_mag", "bp_rp"]].isna().any(axis=1).sum())

    df = raw.dropna(subset=REQ).copy()
    df = df[(df["pf"] > 0) & (df["mode_best_classification"] == "FUNDAMENTAL")]
    df = df.drop_duplicates(subset=["source_id"], keep="first").reset_index(drop=True)
    if len(df) < 20:
        raise SystemExit(f"PROMOTE ABORT: too few rows ({len(df)}) after strict cuts.")

    df["parallax_zp_mas"] = df["parallax"].astype(float) + 0.017
    if (df["parallax_zp_mas"] <= 0).any():
        raise SystemExit("PROMOTE ABORT: non-positive parallax_zp_mas.")

    df["log10_P"] = np.log10(df["pf"].astype(float))
    df["W_G"] = df["phot_g_mean_mag"].astype(float) - R_G * df["bp_rp"].astype(float)
    df["abs_W_G"] = df["W_G"] + 5.0 * np.log10(df["parallax_zp_mas"] / 1000.0) + 5.0

    # Propagated error budget
    c_mag = 2.5 / np.log(10.0)
    df["phot_g_mag_err"] = c_mag / df["phot_g_mean_flux_over_error"].astype(float).replace(0, np.nan)
    df["phot_bp_mag_err"] = c_mag / df["phot_bp_mean_flux_over_error"].astype(float).replace(0, np.nan)
    df["phot_rp_mag_err"] = c_mag / df["phot_rp_mean_flux_over_error"].astype(float).replace(0, np.nan)
    df["plx_mag_err"] = (5.0 / np.log(10.0)) * (df["parallax_error"].astype(float) / df["parallax_zp_mas"])
    df["W_G_err"] = np.sqrt(
        df["phot_g_mag_err"].fillna(0.0) ** 2
        + (R_G * df["phot_bp_mag_err"].fillna(0.0)) ** 2
        + (R_G * df["phot_rp_mag_err"].fillna(0.0)) ** 2
    )
    df["abs_W_G_err"] = np.sqrt(df["W_G_err"] ** 2 + df["plx_mag_err"] ** 2)

    for c in ("log10_P", "W_G", "abs_W_G"):
        if not np.isfinite(df[c].to_numpy(float)).all():
            raise SystemExit(f"PROMOTE ABORT: non-finite value in derived '{c}'.")

    os.makedirs(PROMOTED, exist_ok=True)
    df.to_csv(os.path.join(PROMOTED, "P1b_lake.csv"), index=False)
    prov = {
        "lake": "P1b_Gaia_Cepheids_Wesenheit",
        "source": cfg["source"],
        "sample_definition": {
            "sql_where_cuts": cfg["cuts"],
            "post_pull_completeness_cuts": ["G/BP/RP/bp_rp/parallax/ruwe non-null (zero COALESCE)", "pf>0"],
        },
        "wesenheit": cfg["wesenheit"],
        "parallax_zero_point": "parallax_zp_mas = parallax + 0.017 (Lindegren 2021 global-mean simplification)",
        "rows_raw": rows_raw,
        "rows_dropped_null_color": rows_null_color,
        "rows_final": int(len(df)),
        "derived_columns": cfg["derived_columns"],
        "promoted_utc": datetime.now(timezone.utc).isoformat(),
        "unit_of_independence": "per-star (unique Gaia DR3 source_id)",
    }
    json.dump(prov, open(os.path.join(PROMOTED, "PROVENANCE.json"), "w"), indent=2)
    print(f"PROMOTED: {len(df)} Fundamental Cepheids -> lake/promoted/P1b_lake.csv "
          f"(raw {rows_raw} -> dropped {rows_null_color} null-color -> {len(df)}).")
    print("  NEXT: validate.py --on promoted, then seal.py.")


if __name__ == "__main__":
    main()