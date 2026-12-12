#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""
STAGE 3 — promote.py  (P1 lake layer, standalone)   [beast: needs lake/raw Gaia pull]

Raw -> promoted. Derivation lifted verbatim in logic from the monolith run_pull_p1.py
build_and_seal_p1() (minus the gate/seal, which are stages 4/engine): strict completeness
(drop null ag_gspphot, counted, NEVER COALESCE), pf>0, dedup source_id, then the Lindegren
ZP (+0.017 mas), log10(P), abs_mag_G, and the full 3-term error budget. Column order matches
the sealed P1_lake.csv so Tier-1 reproduces byte-for-byte.

    python promote.py
"""
import glob
import json
import os
from datetime import datetime, timezone

import numpy as np
import pandas as pd

PROBE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPO = os.path.abspath(os.path.join(PROBE_DIR, "..", ".."))
CONFIG = os.path.join(REPO, "configs_vectorpull", "p1_cepheids.json")
RAW_DIR = os.path.join(PROBE_DIR, "lake", "raw")
PROMOTED = os.path.join(PROBE_DIR, "lake", "promoted")

REQ = ["source_id", "pf", "phot_g_mean_mag", "phot_g_mean_flux_over_error",
       "parallax", "parallax_error", "parallax_over_error", "ag_gspphot", "ruwe"]


def main():
    cfg = json.load(open(CONFIG))
    raws = sorted(glob.glob(os.path.join(RAW_DIR, "*.csv")))
    if not raws:
        raise SystemExit(f"PROMOTE ABORT: no raw Gaia CSV in {RAW_DIR}. Run build_lake.py on the beast.")
    raw = pd.read_csv(raws[0])
    rows_raw = len(raw)
    rows_null_ag = int(raw["ag_gspphot"].isna().sum())

    # strict completeness (NO COALESCE on ag_gspphot), pf>0, dedup source_id
    df = raw.dropna(subset=REQ).copy()
    df = df[df["pf"] > 0].drop_duplicates(subset=["source_id"], keep="first").reset_index(drop=True)
    if len(df) < 20:
        raise SystemExit(f"PROMOTE ABORT: too few rows ({len(df)}) after strict cuts.")

    # derivations (monolith-exact)
    df["parallax_zp_mas"] = df["parallax"].astype(float) + 0.017
    if (df["parallax_zp_mas"] <= 0).any():
        raise SystemExit("PROMOTE ABORT: non-positive parallax_zp_mas.")
    df["log10_P"] = np.log10(df["pf"].astype(float))
    df["abs_mag_G"] = (df["phot_g_mean_mag"].astype(float)
                       + 5.0 * np.log10(df["parallax_zp_mas"] / 1000.0) + 5.0
                       - df["ag_gspphot"].astype(float))
    flux_snr = df["phot_g_mean_flux_over_error"].astype(float).replace(0, np.nan)
    df["phot_g_mag_err"] = (2.5 / np.log(10.0)) / flux_snr
    df["plx_mag_err"] = (5.0 / np.log(10.0)) * (df["parallax_error"].astype(float) / df["parallax_zp_mas"])
    df["ag_err"] = ((df["ag_gspphot_upper"].astype(float) - df["ag_gspphot_lower"].astype(float)) / 2.0).fillna(0.0)
    df["abs_mag_G_err"] = np.sqrt(df["phot_g_mag_err"].fillna(0.0) ** 2
                                  + df["plx_mag_err"] ** 2 + df["ag_err"] ** 2)

    # bouncer: engine inputs present AND finite
    for c in ("log10_P", "abs_mag_G"):
        if not np.isfinite(df[c].to_numpy(float)).all():
            raise SystemExit(f"PROMOTE ABORT: non-finite value in derived '{c}'.")

    os.makedirs(PROMOTED, exist_ok=True)
    df.to_csv(os.path.join(PROMOTED, "P1_lake.csv"), index=False)
    prov = {
        "lake": "P1_Gaia_Cepheids", "source": cfg["source"],
        "sample_definition": {
            "sql_where_cuts": ["parallax_over_error>10", "pf IS NOT NULL",
                               "type_best_classification='DCEP'", "ruwe<1.4"],
            "post_pull_completeness_cuts": ["ag_gspphot IS NOT NULL (explicit drop, zero COALESCE)", "pf>0"],
        },
        "parallax_zero_point": "parallax_zp_mas = parallax + 0.017 (Lindegren 2021 global-mean simplification)",
        "rows_raw": rows_raw, "rows_dropped_null_ag_gspphot": rows_null_ag, "rows_final": int(len(df)),
        "derived_columns": cfg["derived_columns"],
        "promoted_utc": datetime.now(timezone.utc).isoformat(),
        "unit_of_independence": "per-star (unique Gaia DR3 source_id)",
    }
    json.dump(prov, open(os.path.join(PROMOTED, "PROVENANCE.json"), "w"), indent=2)
    print(f"PROMOTED: {len(df)} Cepheids -> lake/promoted/P1_lake.csv "
          f"(raw {rows_raw} -> dropped {rows_null_ag} null-A_G -> {len(df)}).")
    print("  NEXT: validate.py --on promoted, then seal.py.")


if __name__ == "__main__":
    main()
