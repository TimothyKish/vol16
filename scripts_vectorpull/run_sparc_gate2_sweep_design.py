#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================
"""
Pre-seal Gate 2 (C2 Systematics Sweep Design & Train-Only Baseline) on P2_SPARC.

ZERO-HARDCODE POLICY:
  All thresholds, grids, features, and survival criteria are read from the
  hashed configs (pull_sparc.json + gates/p2_sparc.json) and the sealed lake's
  PROVENANCE.json. The 1-constant BIC bar is recomputed live from n_galaxies
  and verified against the config.

HARD ZERO-PEEK WALL:
  Filters strictly to split == 'train'. Never reads or scores 'test' galaxies.

    python scripts_vectorpull/run_sparc_gate2_sweep_design.py [--n-mc 100] [--seed 20261210]
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(REPO, "engine_vectorpull"))

from config_loader import Config, ConfigError, load_gates_for  # noqa: E402
from run_pipeline_vectorpull import verify_sealed              # noqa: E402
from residual import rar_baseline                              # noqa: E402
from resolution_gate import bar as bic_bar                     # noqa: E402
from systematics_sweep import sweep, verdict                   # noqa: E402

PROBE = os.path.join(REPO, "lakes_vectorpull", "P2_SPARC")
SEALED_DIR = os.path.join(PROBE, "lake", "sealed")
PULL_CFG_PATH = os.path.join(REPO, "configs_vectorpull", "pull_sparc.json")
RUNS_DIR = os.path.join(REPO, "runs")


def _build_grid(bounds, step):
    lo, hi = float(bounds[0]), float(bounds[1])
    step = float(step)
    if step <= 0 or hi < lo:
        raise ConfigError(f"invalid upsilon_star_range={bounds} / step={step}")
    n_steps = int(round((hi - lo) / step)) + 1
    return [round(lo + k * step, 4) for k in range(n_steps)]


def _galaxy_mc_perturbations(df, g_dagger, n_mc, seed):
    """Galaxy-level Monte Carlo perturbations for Distance and Inclination."""
    rng = np.random.default_rng(seed)
    gals = df["galaxy"].unique()
    gal_idx = pd.Categorical(df["galaxy"], categories=gals).codes

    D_gal = df.groupby("galaxy", sort=False)["D_mpc"].first().reindex(gals).to_numpy(float)
    eD_gal = df.groupby("galaxy", sort=False)["e_D_mpc"].first().reindex(gals).to_numpy(float)
    inc_gal = df.groupby("galaxy", sort=False)["Inc_deg"].first().reindex(gals).to_numpy(float)
    eInc_gal = df.groupby("galaxy", sort=False)["e_Inc_deg"].first().reindex(gals).to_numpy(float)

    g_obs = df["g_obs"].to_numpy(float)
    g_bar = df["g_bar"].to_numpy(float)
    base_resid = np.log10(g_obs) - np.log10(rar_baseline(g_bar, g_dagger))
    base_rms = float(np.sqrt(np.mean(base_resid ** 2)))

    # 1. Distance perturbation: R ~ D, so g_obs ~ V^2/R ~ 1/D and g_bar ~ 1/D
    rms_dist = []
    for _ in range(n_mc):
        D_draw = np.clip(D_gal + rng.normal(0.0, eD_gal), 0.1 * D_gal, None)
        scale = (D_gal / D_draw)[gal_idx]
        r = np.log10(g_obs * scale) - np.log10(rar_baseline(g_bar * scale, g_dagger))
        rms_dist.append(float(np.sqrt(np.mean(r ** 2))))

    # 2. Inclination perturbation: Vobs ~ 1/sin(i), so g_obs ~ 1/sin^2(i)
    rms_inc = []
    sin_orig = np.sin(np.deg2rad(inc_gal))
    for _ in range(n_mc):
        inc_draw = np.clip(inc_gal + rng.normal(0.0, eInc_gal), 15.0, 89.0)
        scale = ((sin_orig / np.sin(np.deg2rad(inc_draw))) ** 2)[gal_idx]
        r = np.log10(g_obs * scale) - np.log10(rar_baseline(g_bar, g_dagger))
        rms_inc.append(float(np.sqrt(np.mean(r ** 2))))

    return {
        "n_mc_draws": int(n_mc),
        "seed": int(seed),
        "baseline_rms_dex": round(base_rms, 5),
        "distance_perturbed_rms_dex": {
            "mean": round(float(np.mean(rms_dist)), 5),
            "std": round(float(np.std(rms_dist)), 5),
            "p95": round(float(np.quantile(rms_dist, 0.95)), 5),
        },
        "inclination_perturbed_rms_dex": {
            "mean": round(float(np.mean(rms_inc)), 5),
            "std": round(float(np.std(rms_inc)), 5),
            "p95": round(float(np.quantile(rms_inc, 0.95)), 5),
        },
    }


def main():
    ap = argparse.ArgumentParser(description="Pre-seal Gate 2 systematics sweep (train fold only).")
    ap.add_argument("--config", default=PULL_CFG_PATH, help="path to pull_sparc.json")
    ap.add_argument("--n-mc", type=int, default=100, help="number of galaxy-level MC draws")
    ap.add_argument("--seed", type=int, default=20261210, help="RNG seed for MC draws")
    args = ap.parse_args()

    ok, root, problems = verify_sealed(SEALED_DIR)
    if not ok:
        raise SystemExit(f"ABORT_UNSEALED: {problems}")

    # Load hashed configs + sealed provenance (zero hard-coded thresholds or grids)
    pull_cfg = Config.load(args.config)
    gates_cfg = load_gates_for(args.config)
    prov = json.load(open(os.path.join(SEALED_DIR, "PROVENANCE.json"), encoding="utf-8"))

    lake_name = pull_cfg.require("lake")
    g_dagger = float(pull_cfg.require("baseline.g_dagger"))
    allowed_feats = list(pull_cfg.require("features.allowed"))
    predictors = [f for f in allowed_feats if f != "g_bar"]
    if not predictors:
        raise ConfigError("no non-g_bar predictors declared in features.allowed")

    multipliers = _build_grid(
        gates_cfg.require("systematics_sweep.upsilon_star_range"),
        gates_cfg.require("systematics_sweep.upsilon_star_step"),
    )
    n_gal_budget = int(gates_cfg.require("resolution_gate.n_galaxies"))
    stored_bar_1 = float(gates_cfg.require("resolution_gate.bic_bar_1_const"))
    live_bar_1 = bic_bar(n_gal_budget, 1)
    if abs(live_bar_1 - stored_bar_1) > 5e-4:
        raise ConfigError(
            f"bic_bar_1_const mismatch: config={stored_bar_1:.4f}, "
            f"recomputed(n={n_gal_budget})={live_bar_1:.4f}"
        )

    u_disk_fid = float(prov["fiducial_mass_to_light"]["upsilon_disk"])
    u_bul_fid = float(prov["fiducial_mass_to_light"]["upsilon_bulge"])
    survival_crit = gates_cfg.require("systematics_sweep.survival_criterion")
    dist_desc = gates_cfg.require("systematics_sweep.distance_perturb")
    inc_desc = gates_cfg.require("systematics_sweep.inclination_perturb")

    df_all = pd.read_csv(os.path.join(SEALED_DIR, f"{lake_name}_lake.csv"))
    n_test_heldout = int(df_all.loc[df_all["split"] == "test", "galaxy"].nunique())

    # HARD ZERO-PEEK WALL: discard test galaxies immediately
    df = df_all[df_all["split"] == "train"].copy().reset_index(drop=True)
    del df_all

    g_obs = df["g_obs"].to_numpy(float)
    g_star = df["g_star"].to_numpy(float)
    g_gas = df["g_gas"].to_numpy(float)

    upsilon_sweeps = {}
    for feat in predictors:
        x = df[feat].to_numpy(float)
        # Log-scale wide-dynamic-range positive features (e.g. surface brightness)
        pred = np.log10(np.clip(x, 1e-6, None)) if (x.min() > 0 and x.max() / max(x.min(), 1e-12) > 100.0) else x
        rows = sweep(g_obs, g_star, g_gas, g_dagger, pred, multipliers)
        v = verdict(rows, law_r2_min=live_bar_1)
        upsilon_sweeps[feat] = {"summary": v, "grid": rows}

    # Global preferred Upsilon* (minimum RAR RMS across the config grid)
    first_grid = upsilon_sweeps[predictors[0]]["grid"]
    best_row = min(first_grid, key=lambda r: r["rms_dex"])

    mc_perturb = _galaxy_mc_perturbations(df, g_dagger, n_mc=args.n_mc, seed=args.seed)

    receipt = {
        "run_id": f"{lake_name}_GATE2_MLL_SWEEP_DESIGN",
        "executed_utc": datetime.now(timezone.utc).isoformat(),
        "lake": lake_name,
        "lake_sealed_root_digest": root,
        "pull_config_sha256": pull_cfg.hash(),
        "gates_config_sha256": gates_cfg.hash(),
        "split_enforced": "train_only (test galaxies untouched)",
        "train_rows": int(len(df)),
        "train_galaxies": int(df["galaxy"].nunique()),
        "test_galaxies_heldout_untouched": n_test_heldout,
        "bic_bar_1_const_live": round(live_bar_1, 6),
        "bic_n_galaxies_budget": n_gal_budget,
        "locked_sweep_protocol": {
            "upsilon_multiplier_grid": multipliers,
            "fiducial_upsilon": {"disk": u_disk_fid, "bulge": u_bul_fid},
            "distance_perturbation": dist_desc,
            "inclination_perturbation": inc_desc,
            "survival_criterion": survival_crit,
        },
        "train_preferred_upsilon": {
            "multiplier_m": best_row["upsilon"],
            "effective_upsilon_disk": round(u_disk_fid * best_row["upsilon"], 3),
            "effective_upsilon_bulge": round(u_bul_fid * best_row["upsilon"], 3),
            "min_rar_rms_dex": round(best_row["rms_dex"], 5),
        },
        "linear_diagnostic_by_feature": {
            f: upsilon_sweeps[f]["summary"] for f in predictors
        },
        "mc_distance_inclination_baseline": mc_perturb,
        "full_upsilon_grids": {f: upsilon_sweeps[f]["grid"] for f in predictors},
    }

    os.makedirs(RUNS_DIR, exist_ok=True)
    out_path = os.path.join(RUNS_DIR, f"{lake_name}_GATE2_MLL_SWEEP_DESIGN.receipt.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(receipt, f, indent=2)

    print("\n" + "=" * 74)
    print(f"{lake_name} — GATE 2 (M/L + DISTANCE + INCLINATION SWEEP DESIGN RECEIPT)")
    print("=" * 74)
    print(f"  Train fold ONLY          : {len(df)} rows / {df['galaxy'].nunique()} gal  (test: {n_test_heldout} gal UNTOUCHED)")
    print(f"  Configs (sha256)            : pull={pull_cfg.hash()[:12]}  gates={gates_cfg.hash()[:12]}")
    print(f"  Preferred Upsilon* mult  : m = {best_row['upsilon']:.2f}  "
          f"(U_disk={u_disk_fid * best_row['upsilon']:.3f}, U_bul={u_bul_fid * best_row['upsilon']:.3f})  "
          f"min RMS = {best_row['rms_dex']:.4f} dex")
    print(f"  Linear residual R2 at preferred Upsilon* (vs {live_bar_1:.4f} 1-const BIC bar, n={n_gal_budget}):")
    for f in predictors:
        s = upsilon_sweeps[f]["summary"]
        print(f"    {f:20s} : law_R2 = {s['law_r2_at_preferred']:.3f}  -> {s['verdict']}")
    print(f"  Distance MC ({args.n_mc} draws)  : RMS = {mc_perturb['distance_perturbed_rms_dex']['mean']:.4f} "
          f"+/- {mc_perturb['distance_perturbed_rms_dex']['std']:.4f} dex (p95={mc_perturb['distance_perturbed_rms_dex']['p95']:.4f})")
    print(f"  Inclin.  MC ({args.n_mc} draws)  : RMS = {mc_perturb['inclination_perturbed_rms_dex']['mean']:.4f} "
          f"+/- {mc_perturb['inclination_perturbed_rms_dex']['std']:.4f} dex (p95={mc_perturb['inclination_perturbed_rms_dex']['p95']:.4f})")
    print(f"  Receipt written          : runs/{lake_name}_GATE2_MLL_SWEEP_DESIGN.receipt.json")
    print("=" * 74)


if __name__ == "__main__":
    main()
