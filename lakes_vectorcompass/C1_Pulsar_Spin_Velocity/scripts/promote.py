#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""
STAGE 3 — promote.py  (lake layer, standalone)   [beast: needs lake/raw]

Raw -> promoted. The real transform, lifted verbatim in logic from the monolith's
build_and_seal_c1(): per-role extraction via the config column_map, inner merge-join on
normalized PSRJ, derive (ux_sky, uy_sky, dtheta_deg), then the present-AND-valid bouncer
(Mondy's hardening: reject None/NaN/inf, not just missing keys). Writes
lake/promoted/C1_lake.csv + PROVENANCE.json. It does NOT seal — that is stage 4.

    python promote.py
"""
import json
import os
from datetime import datetime, timezone

import numpy as np
import pandas as pd

PROBE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPO = os.path.abspath(os.path.join(PROBE_DIR, "..", ".."))
CONFIG = os.path.join(REPO, "configs_vectorcompass", "c1_pulsar.json")
RAW_DIR = os.path.join(PROBE_DIR, "lake", "raw")
PROMOTED = os.path.join(PROBE_DIR, "lake", "promoted")
REQUIRED = ["PSRJ", "PA_vel_deg", "PA_spin_deg"]


def _norm(s):
    return s.astype(str).str.strip().str.replace(" ", "", regex=False).str.replace("-", "", regex=False)


def _extract_role(cfg, role):
    spec = cfg["column_map"][role]
    raw_csv = os.path.join(RAW_DIR, spec["table"].replace("/", "_") + "_raw.csv")
    if not os.path.isfile(raw_csv):
        raise SystemExit(f"PROMOTE ABORT: raw table for role '{role}' not found: {raw_csv}\n"
                         "  -> run build_lake.py on the beast first.")
    df = pd.read_csv(raw_csv)
    out = pd.DataFrame({"PSRJ": df[spec["psr_col"]].astype(str).str.strip()})
    if role == "spin":
        out["PA_spin_deg"] = pd.to_numeric(df[spec["pa_col"]], errors="coerce") % 360.0
        valcol = "PA_spin_deg"
    else:
        if spec.get("pa_col"):
            out["PA_vel_deg"] = pd.to_numeric(df[spec["pa_col"]], errors="coerce") % 360.0
        else:  # derive PA from proper motion (pm_ra must be cos(dec)-corrected)
            pmra = pd.to_numeric(df[spec["pm_ra_col"]], errors="coerce")
            pmde = pd.to_numeric(df[spec["pm_de_col"]], errors="coerce")
            out["PA_vel_deg"] = np.rad2deg(np.arctan2(pmra, pmde)) % 360.0
        valcol = "PA_vel_deg"
    out["PSRJ_norm"] = _norm(out["PSRJ"])
    out = out[(out["PSRJ"].str.len() > 2) & out[valcol].notna()].drop_duplicates("PSRJ_norm", keep="first")
    if out.empty:
        raise SystemExit(f"PROMOTE ABORT: role '{role}' yielded zero usable rows.")
    return out


def main():
    cfg = json.load(open(CONFIG))
    if "column_map" not in cfg:
        raise SystemExit("PROMOTE ABORT: config has no column_map. Fill it from "
                         "`build_lake.py --discover` on the beast, then re-run. "
                         "(The restructured c1_pulsar.json ships without column_map because the "
                         "sealed lake already exists; Tier-1 re-pull needs it.)")
    spin = _extract_role(cfg, "spin")
    vel = _extract_role(cfg, "velocity")
    m = pd.merge(spin[["PSRJ", "PSRJ_norm", "PA_spin_deg"]],
                 vel[["PSRJ_norm", "PA_vel_deg"]], on="PSRJ_norm", how="inner")
    if len(m) == 0:
        raise SystemExit("PROMOTE ABORT: no pulsars matched (check J2000 vs B1950 naming).")

    vr = np.deg2rad(m["PA_vel_deg"].values)
    m["ux_sky"], m["uy_sky"] = np.sin(vr), np.cos(vr)
    m["dtheta_deg"] = (m["PA_vel_deg"] - m["PA_spin_deg"]) % 180.0

    # bouncer: present AND valid (None/NaN/inf), not merely present
    for c in REQUIRED + ["ux_sky", "uy_sky", "dtheta_deg"]:
        col = pd.to_numeric(m[c], errors="coerce") if c != "PSRJ" else m[c]
        if c != "PSRJ" and (~np.isfinite(col)).any():
            raise SystemExit(f"PROMOTE ABORT: non-finite value in '{c}' after merge.")
        if m[c].isna().any():
            raise SystemExit(f"PROMOTE ABORT: null in required field '{c}' after merge.")

    os.makedirs(PROMOTED, exist_ok=True)
    out_csv = os.path.join(PROMOTED, "C1_lake.csv")
    m.drop(columns=["PSRJ_norm"]).to_csv(out_csv, index=False)

    prov = {
        "lake": "C1_Pulsar_Spin_Velocity",
        "space": cfg["space"],
        "sources": cfg["sources"],
        "column_map": cfg["column_map"],
        "promoted_utc": datetime.now(timezone.utc).isoformat(),
        "rows_spin": int(len(spin)), "rows_velocity": int(len(vel)), "rows_merged_final": int(len(m)),
        "merge": "inner join on normalized PSRJ (spin-PA x velocity-PA)",
        "derived_columns": {"dtheta_deg": "(PA_vel - PA_spin) mod 180",
                            "ux_sky": "sin(PA_vel)", "uy_sky": "cos(PA_vel)"},
        "bouncer": "present-AND-valid: rejects None/NaN/inf in every required + derived field",
        "unit_of_independence": "per-pulsar",
    }
    with open(os.path.join(PROMOTED, "PROVENANCE.json"), "w") as f:
        json.dump(prov, f, indent=2)
    print(f"PROMOTED: {len(m)} pulsars -> {out_csv}")
    print(f"  (spin {len(spin)} x velocity {len(vel)} -> merged {len(m)}). PROVENANCE.json written.")
    print("  NEXT: validate.py --on promoted, then seal.py.")


if __name__ == "__main__":
    main()
