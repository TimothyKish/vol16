#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================
"""
Pre-seal Gate 1 (Resolution Criterion C1) + B1 Leakage Audit on P2_SPARC.

HARD WALL: Filters strictly to split == 'train'. Never reads or scores 'test'
galaxies. Uses engine_vectorpull/{config_loader, residual, resolution_gate, leakage_gate}.

    python scripts_vectorpull/run_sparc_resolution_gate.py
"""
import json
import os
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(REPO, "engine_vectorpull"))

from config_loader import Config, load_gates_for             # noqa: E402
from run_pipeline_vectorpull import verify_sealed            # noqa: E402
from residual import rar_baseline                            # noqa: E402
from resolution_gate import measure_intrinsic_scatter, gate  # noqa: E402
from leakage_gate import measure_leakage_r2                  # noqa: E402

PROBE = os.path.join(REPO, "lakes_vectorpull", "P2_SPARC")
SEALED_DIR = os.path.join(PROBE, "lake", "sealed")
PULL_CFG_PATH = os.path.join(REPO, "configs_vectorpull", "pull_sparc.json")
RUNS_DIR = os.path.join(REPO, "runs")


def main():
    ok, root, problems = verify_sealed(SEALED_DIR)
    if not ok:
        raise SystemExit(f"ABORT_UNSEALED: {problems}")

    pull_cfg = Config.load(PULL_CFG_PATH)
    gates_cfg = load_gates_for(PULL_CFG_PATH)

    lake_name = pull_cfg.require("lake")
    g_dagger = float(pull_cfg.require("baseline.g_dagger"))
    allowed_feats = list(pull_cfg.require("features.allowed"))
    leak_thr = float(gates_cfg.require("leakage_audit.R2_kill_threshold"))
    n_test_budget = int(gates_cfg.require("resolution_gate.n_galaxies"))

    df_all = pd.read_csv(os.path.join(SEALED_DIR, f"{lake_name}_lake.csv"))
    n_gal_test_heldout = int(df_all.loc[df_all["split"] == "test", "galaxy"].nunique())

    # HARD ZERO-PEEK WALL: discard test galaxies immediately
    df = df_all[df_all["split"] == "train"].copy().reset_index(drop=True)
    del df_all

    n_rows_train = len(df)
    n_gal_train = int(df["galaxy"].nunique())
    groups = df["galaxy"].to_numpy()

    # RAR residual in dex on training galaxies ONLY
    g_obs = df["g_obs"].to_numpy(float)
    g_bar = df["g_bar"].to_numpy(float)
    g_rar = rar_baseline(g_bar, g_dagger)
    resid_dex = np.log10(g_obs) - np.log10(g_rar)

    sigma_total = float(np.std(resid_dex))
    sigma_int_kin = measure_intrinsic_scatter(resid_dex, df["err_kin_dex"].to_numpy(float))
    sigma_int_tot = measure_intrinsic_scatter(resid_dex, df["err_tot_dex"].to_numpy(float))

    budgets = [1, 2, 3, 4]
    gate_kin_testN = gate(sigma_int_kin, sigma_total, n_test_budget, budgets)
    gate_tot_testN = gate(sigma_int_tot, sigma_total, n_test_budget, budgets)
    gate_tot_trainN = gate(sigma_int_tot, sigma_total, n_gal_train, budgets)

    # B1 Leakage Audit (galaxy-grouped CV) on allowed features -> g_obs
    X_allowed = df[allowed_feats].to_numpy(float)
    b1_r2, b1_arms = measure_leakage_r2(X_allowed, g_obs, groups=groups)

    # Check-B Self-Test: kinematic ingredients [Vobs, R] -> g_obs must fire (>0.99)
    X_taut = df[["Vobs_kms", "R_kpc"]].to_numpy(float)
    taut_r2, taut_arms = measure_leakage_r2(X_taut, g_obs, groups=groups)

    receipt = {
        "run_id": f"{lake_name}_GATE1_RESOLUTION",
        "executed_utc": datetime.now(timezone.utc).isoformat(),
        "lake": lake_name,
        "lake_sealed_root_digest": root,
        "pull_config_sha256": pull_cfg.hash(),
        "gates_config_sha256": gates_cfg.hash(),
        "split_enforced": "train_only (test galaxies untouched)",
        "counts": {
            "train_rows": n_rows_train,
            "train_galaxies": n_gal_train,
            "test_galaxies_heldout_untouched": n_gal_test_heldout,
            "bic_n_galaxies_budget": n_test_budget,
        },
        "rar_baseline_train": {
            "g_dagger_m_s2": g_dagger,
            "mean_resid_dex": round(float(np.mean(resid_dex)), 5),
            "rms_resid_dex": round(float(np.sqrt(np.mean(resid_dex ** 2))), 5),
            "sigma_total_dex": round(sigma_total, 5),
            "mean_err_kin_dex": round(float(np.sqrt(np.mean(df["err_kin_dex"] ** 2))), 5),
            "mean_err_tot_dex": round(float(np.sqrt(np.mean(df["err_tot_dex"] ** 2))), 5),
        },
        "resolution_gate": {
            f"kinematic_error_only_at_n{n_test_budget}": gate_kin_testN,
            f"full_mcgaugh_error_at_n{n_test_budget}": gate_tot_testN,
            f"full_mcgaugh_error_at_n{n_gal_train}": gate_tot_trainN,
        },
        "leakage_audit_B1": {
            "features_allowed": allowed_feats,
            "threshold": leak_thr,
            "max_cv_r2": round(float(b1_r2), 6),
            "arms": {k: round(float(v), 6) for k, v in b1_arms.items()},
            "verdict": "PASS" if b1_r2 <= leak_thr else "DEAD",
        },
        "selftest_CheckB_kinematic_tautology": {
            "features_leaked": ["Vobs_kms", "R_kpc"],
            "max_cv_r2": round(float(taut_r2), 6),
            "arms": {k: round(float(v), 6) for k, v in taut_arms.items()},
            "verdict": "CAUGHT (>0.99)" if taut_r2 > leak_thr else "MISSED",
        },
    }

    os.makedirs(RUNS_DIR, exist_ok=True)
    out_path = os.path.join(RUNS_DIR, f"{lake_name}_GATE1_RESOLUTION.receipt.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(receipt, f, indent=2)

    print("\n" + "=" * 74)
    print(f"{lake_name} — GATE 1 (RESOLUTION CRITERION C1) & B1 LEAKAGE RECEIPT")
    print("=" * 74)
    print(f"  Train fold ONLY : {n_rows_train} rows across {n_gal_train} galaxies  (held-out test: {n_gal_test_heldout} gal UNTOUCHED)")
    print(f"  Configs (sha256): pull={pull_cfg.hash()[:12]}  gates={gates_cfg.hash()[:12]}")
    print(f"  RAR total scatter (train): {sigma_total:.4f} dex  (RMS = {np.sqrt(np.mean(resid_dex**2)):.4f} dex)")
    print(f"  [Arm A: kin err only]  sigma_int = {sigma_int_kin:.4f} dex | ceiling = {gate_kin_testN['ceiling']:.4f} | {gate_kin_testN['verdict']}")
    print(f"  [Arm B: full w/ M/L ]  sigma_int = {sigma_int_tot:.4f} dex | ceiling = {gate_tot_testN['ceiling']:.4f} | {gate_tot_testN['verdict']}")
    print(f"  BIC bars (n={n_test_budget})     : {gate_tot_testN['bars']}")
    print(f"  B1 Leakage (allowed)     : max CV R2 = {b1_r2:.4f}  (<= {leak_thr} -> {'PASS' if b1_r2 <= leak_thr else 'DEAD'})")
    print(f"  Check-B Self-Test [V,R]  : max CV R2 = {taut_r2:.6f}  (> {leak_thr} -> {'CAUGHT' if taut_r2 > leak_thr else 'MISSED'})")
    print(f"  Receipt written          : runs/{lake_name}_GATE1_RESOLUTION.receipt.json")
    print("=" * 74)


if __name__ == "__main__":
    main()
