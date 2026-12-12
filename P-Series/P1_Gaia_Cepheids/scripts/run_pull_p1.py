#!/usr/bin/env python3
"""
vol15/scripts_vectorpull/run_pull_p1.py
CLEARED BY ARCHITECT (AM-LAKE-02 PART B) FOR EXECUTION.

Sovereign Pull, B1 Leakage Gate, SHA-256 Seal, Verification, and Positive Control
Evaluation for P1 (Gaia DR3 Classical Cepheids — Leavitt's Law).

Fixes integrated per AM-LAKE-02:
  1. Classical Cepheids only: c.type_best_classification = 'DCEP' (excludes T2CEP/ACEP).
  2. Astrometric quality cut: s.ruwe < 1.4 (excludes unresolved binaries/bad astrometry).
  3. Extinction error propagation: pulls ag_gspphot_lower & ag_gspphot_upper and folds
     ag_err = (upper - lower)/2 into abs_mag_G_err for accurate intrinsic scatter.
  4. Sealed sample definition block + Malmquist selection note in PROVENANCE.json.
"""
import os
import sys
import io
import json
from datetime import datetime, timezone
import requests
import numpy as np
import pandas as pd

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT_DIR, "tools"))

from seal import seal_lake                              # noqa: E402
from verify import verify                                # noqa: E402
from leakage_gate import gate, measure_leakage_r2        # noqa: E402

LAKE_NAME = "P1_Gaia_Cepheids"
RAW_DIR = os.path.join(ROOT_DIR, "lakes", "raw", LAKE_NAME)
SEALED_DIR = os.path.join(ROOT_DIR, "lakes", "sealed", LAKE_NAME)
CONFIG_PATH = os.path.join(ROOT_DIR, "configs", "pull", "p1_cepheids.json")
RECEIPT_PATH = os.path.join(ROOT_DIR, "runs", "p1_cepheids_control_receipt.json")

ESA_GAIA_TAP_URL = "https://gea.esac.esa.int/tap-server/tap/sync"

ADQL_QUERY = """
SELECT
    c.source_id,
    c.type_best_classification,
    c.mode_best_classification,
    c.pf,
    c.pf_error,
    s.ra,
    s.dec,
    s.phot_g_mean_mag,
    s.phot_g_mean_flux_over_error,
    s.parallax,
    s.parallax_error,
    s.parallax_over_error,
    s.ag_gspphot,
    s.ag_gspphot_lower,
    s.ag_gspphot_upper,
    s.mh_gspphot,
    s.ruwe
FROM gaiadr3.vari_cepheid AS c
INNER JOIN gaiadr3.gaia_source AS s
    ON c.source_id = s.source_id
WHERE s.parallax_over_error > 10
  AND c.pf IS NOT NULL
  AND c.type_best_classification = 'DCEP'
  AND s.ruwe < 1.4
ORDER BY c.source_id ASC
""".strip()


def write_locked_p1_config():
    cfg = {
        "lake": LAKE_NAME,
        "role": "Positive Control P1 (1-D Scalar Pull Engine calibration — Leavitt's Law)",
        "sample_definition": {
            "catalogue": "gaiadr3.vari_cepheid INNER JOIN gaiadr3.gaia_source",
            "version": "ESA Gaia DR3",
            "tap_endpoint": ESA_GAIA_TAP_URL,
            "sql_where_cuts": [
                "s.parallax_over_error > 10",
                "c.pf IS NOT NULL",
                "c.type_best_classification = 'DCEP'",
                "s.ruwe < 1.4"
            ],
            "post_pull_completeness_cuts": [
                "ag_gspphot IS NOT NULL (explicit drop, zero COALESCE)",
                "pf > 0"
            ],
            "expected_n_band": "200 to 600 Galactic classical Cepheids"
        },
        "adql_query": ADQL_QUERY,
        "schema_fields": [
            "source_id", "type_best_classification", "mode_best_classification",
            "pf", "pf_error", "phot_g_mean_mag", "phot_g_mean_flux_over_error",
            "parallax", "parallax_error", "parallax_over_error",
            "ag_gspphot", "ag_gspphot_lower", "ag_gspphot_upper", "ruwe"
        ],
        "completeness_policy": {
            "strict_non_null": [
                "source_id", "pf", "phot_g_mean_mag", "phot_g_mean_flux_over_error",
                "parallax", "parallax_error", "parallax_over_error", "ag_gspphot", "ruwe"
            ],
            "optional_interval_bounds": ["ag_gspphot_lower", "ag_gspphot_upper"],
            "optional_diagnostic": ["pf_error", "mh_gspphot"],
            "null_extinction_policy": "DROP_EXPLICITLY_AND_RECORD_COUNT (COALESCE to 0 forbidden)"
        },
        "systematics_and_selection_declarations": {
            "parallax_zero_point": (
                "Global constant offset -0.017 mas (parallax_zp_mas = parallax + 0.017) applied as a "
                "declared simplification of the Lindegren et al. (2021) 5-parameter ZP function."
            ),
            "lutz_kelker_bias": "Mitigated via parallax_over_error > 10 (residual bias <= +0.16 mag).",
            "malmquist_selection": (
                "Cutting on parallax_over_error > 10 in a flux-limited catalog imposes a mild "
                "Malmquist selection bias that nudges the recovered P-L zero-point."
            )
        },
        "derived_columns": {
            "parallax_zp_mas": "parallax + 0.017",
            "log10_P": "log10(pf)",
            "abs_mag_G": "phot_g_mean_mag + 5 * log10(parallax_zp_mas / 1000.0) + 5.0 - ag_gspphot",
            "phot_g_mag_err": "(2.5 / ln(10)) / phot_g_mean_flux_over_error",
            "plx_mag_err": "(5.0 / ln(10)) * (parallax_error / parallax_zp_mas)",
            "ag_err": "(ag_gspphot_upper - ag_gspphot_lower) / 2.0 (0.0 if bounds missing)",
            "abs_mag_G_err": "sqrt(phot_g_mag_err^2 + plx_mag_err^2 + ag_err^2)"
        },
        "feature_matrix_X": ["log10_P"],
        "target_vector_y": "abs_mag_G",
        "forbidden_in_X": ["phot_g_mean_mag", "parallax", "parallax_zp_mas", "ag_gspphot"],
        "unit_of_independence": "per-star (unique Gaia DR3 source_id)",
        "control_gates": {
            "b1_leakage_kill_threshold": 0.99,
            "leavitt_recovery_min_r2": 0.50,
            "scramble_null_p_max": 0.01
        }
    }
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    print(f"[CONFIG] Locked P1 specification at {CONFIG_PATH}")
    return cfg


def fetch_esa_gaia_cepheids():
    os.makedirs(RAW_DIR, exist_ok=True)
    print(f"[PULL] Querying ESA Gaia DR3 TAP server ({ESA_GAIA_TAP_URL}) ...")
    params = {
        "REQUEST": "doQuery",
        "LANG": "ADQL",
        "FORMAT": "csv",
        "QUERY": ADQL_QUERY,
    }
    resp = requests.post(ESA_GAIA_TAP_URL, data=params, timeout=120)
    resp.raise_for_status()

    raw_csv_path = os.path.join(RAW_DIR, "esa_gaia_dr3_dcep_raw.csv")
    with open(raw_csv_path, "wb") as f:
        f.write(resp.content)
    print(f"       -> Saved untouched ESA payload ({len(resp.content)} bytes) to {raw_csv_path}")

    df = pd.read_csv(io.BytesIO(resp.content))
    if df.empty:
        raise SystemExit("STRICT I/O ABORT: ESA Gaia TAP query returned 0 rows.")
    return df


def build_and_seal_p1():
    cfg = write_locked_p1_config()
    raw_df = fetch_esa_gaia_cepheids()
    rows_raw = len(raw_df)

    missing_cols = [c for c in cfg["schema_fields"] if c not in raw_df.columns]
    if missing_cols:
        raise SystemExit(f"SCHEMA ABORT: Missing expected columns from ESA Gaia TAP: {missing_cols}")

    null_counts_raw = {c: int(raw_df[c].isna().sum()) for c in cfg["schema_fields"]}
    rows_null_ag = int(raw_df["ag_gspphot"].isna().sum())

    # Apply strict completeness policy (NO COALESCE on ag_gspphot)
    req_cols = cfg["completeness_policy"]["strict_non_null"]
    clean_df = raw_df.dropna(subset=req_cols).copy()
    clean_df = clean_df[clean_df["pf"] > 0].drop_duplicates(subset=["source_id"], keep="first").reset_index(drop=True)
    rows_final = len(clean_df)

    if rows_final < 20:
        raise SystemExit(f"STRICT I/O ABORT: Too few rows ({rows_final}) survived strict non-null cuts.")

    # Derivations: Lindegren ZP (+0.017 mas), log10(P), abs_mag_G, and full 3-term error budget
    clean_df["parallax_zp_mas"] = clean_df["parallax"].astype(float) + 0.017
    if (clean_df["parallax_zp_mas"] <= 0).any():
        raise SystemExit("PHYSICS ABORT: Non-positive parallax_zp_mas encountered.")

    clean_df["log10_P"] = np.log10(clean_df["pf"].astype(float))
    clean_df["abs_mag_G"] = (
        clean_df["phot_g_mean_mag"].astype(float)
        + 5.0 * np.log10(clean_df["parallax_zp_mas"] / 1000.0)
        + 5.0
        - clean_df["ag_gspphot"].astype(float)
    )

    flux_snr = clean_df["phot_g_mean_flux_over_error"].astype(float).replace(0, np.nan)
    clean_df["phot_g_mag_err"] = (2.5 / np.log(10.0)) / flux_snr
    clean_df["plx_mag_err"] = (5.0 / np.log(10.0)) * (
        clean_df["parallax_error"].astype(float) / clean_df["parallax_zp_mas"]
    )
    ag_err = ((clean_df["ag_gspphot_upper"].astype(float) - clean_df["ag_gspphot_lower"].astype(float)) / 2.0).fillna(0.0)
    clean_df["ag_err"] = ag_err
    clean_df["abs_mag_G_err"] = np.sqrt(
        clean_df["phot_g_mag_err"].fillna(0.0) ** 2
        + clean_df["plx_mag_err"] ** 2
        + clean_df["ag_err"] ** 2
    )

    # 1. Run B1 Leakage Gate on declared feature matrix X = [log10_P], y = abs_mag_G
    print("\n[B1 GATE] Running 4-arm CV Leakage Gate on X=['log10_P'], y='abs_mag_G' ...")
    X = clean_df[["log10_P"]].values
    y = clean_df["abs_mag_G"].values
    max_cv_r2, arm_detail = measure_leakage_r2(X, y, groups=None, n_splits=5, random_state=0)
    # gate() raises RuntimeError if max_cv_r2 >= threshold
    _ = gate(X, y, groups=None, threshold=cfg["control_gates"]["b1_leakage_kill_threshold"], lake=LAKE_NAME)

    # 2. Check-B Self-Test: confirm linear/tree arms fire > 0.99 when definitional inputs are supplied
    X_leaked = pd.DataFrame({
        "mag": clean_df["phot_g_mean_mag"].astype(float),
        "log_plx": np.log10(clean_df["parallax_zp_mas"].astype(float)),
        "ag": clean_df["ag_gspphot"].astype(float),
    }).values
    leaked_r2, leaked_arms = measure_leakage_r2(X_leaked, y, groups=None, n_splits=5, random_state=0)
    print(f"[B1 SELF-TEST] Definitional-input R^2 = {leaked_r2:.6f} (arms: {leaked_arms})")
    if leaked_r2 <= 0.99:
        raise SystemExit("B1 SELF-TEST ABORT: Leakage gate failed to reach >0.99 on definitional inputs!")

    # 3. Compute Leavitt OLS slope/intercept, intrinsic scatter (with A_G error), and 1,000-draw Scramble Null
    slope, intercept = np.polyfit(clean_df["log10_P"].values, y, 1)
    y_pred_lin = slope * clean_df["log10_P"].values + intercept
    ss_res = float(np.sum((y - y_pred_lin) ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r2_ols = 1.0 - (ss_res / ss_tot)
    residual_rms_mag = float(np.sqrt(np.mean((y - y_pred_lin) ** 2)))
    mean_err_sq = float(np.mean(clean_df["abs_mag_G_err"].values ** 2))
    intrinsic_scatter_mag = float(np.sqrt(max(0.0, (ss_res / len(y)) - mean_err_sq)))

    rng = np.random.default_rng(0)
    n_scramble = 1000
    scramble_r2s = np.empty(n_scramble, dtype=float)
    x_centered = clean_df["log10_P"].values - np.mean(clean_df["log10_P"].values)
    denom_x = float(np.sum(x_centered ** 2))
    y_centered = y - np.mean(y)
    for i in range(n_scramble):
        y_perm = rng.permutation(y_centered)
        r_corr = float(np.sum(x_centered * y_perm)) / np.sqrt(denom_x * ss_tot)
        scramble_r2s[i] = r_corr ** 2

    p_scramble = float(np.mean(scramble_r2s >= r2_ols))
    scramble_95 = float(np.quantile(scramble_r2s, 0.95))

    os.makedirs(SEALED_DIR, exist_ok=True)
    clean_df.to_csv(os.path.join(SEALED_DIR, "P1_lake.csv"), index=False)

    prov = {
        "lake": LAKE_NAME,
        "sample_definition": cfg["sample_definition"],
        "query_or_fetch": ADQL_QUERY,
        "pulled_utc": datetime.now(timezone.utc).isoformat(),
        "rows_raw_dcep_ruwe_plx10": int(rows_raw),
        "rows_dropped_null_ag_gspphot": int(rows_null_ag),
        "rows_after_cuts": int(rows_final),
        "null_counts_in_raw_pull": null_counts_raw,
        "systematics_and_selection_declarations": cfg["systematics_and_selection_declarations"],
        "unit_of_independence": cfg["unit_of_independence"],
        "required_fields": req_cols,
        "derived_columns": cfg["derived_columns"],
        "feature_matrix_X": cfg["feature_matrix_X"],
        "target_vector_y": cfg["target_vector_y"],
        "gate_measurements": {
            "leakage_cv_r2": round(float(max_cv_r2), 6),
            "leakage_cv_arms": {k: round(float(v), 6) for k, v in arm_detail.items()},
            "definitional_leaked_self_test_r2": round(float(leaked_r2), 6),
            "leavitt_ols_r2": round(float(r2_ols), 6),
            "leavitt_ols_slope": round(float(slope), 6),
            "leavitt_ols_intercept": round(float(intercept), 6),
            "residual_rms_mag": round(residual_rms_mag, 6),
            "rms_measurement_err_mag": round(float(np.sqrt(mean_err_sq)), 6),
            "intrinsic_scatter_mag": round(intrinsic_scatter_mag, 6),
            "scramble_null_1000_r2_95pct": round(scramble_95, 6),
            "scramble_null_p_value": round(p_scramble, 6),
        },
        "sha256_manifest": "MANIFEST.sha256.json",
    }
    with open(os.path.join(SEALED_DIR, "PROVENANCE.json"), "w", encoding="utf-8") as f:
        json.dump(prov, f, indent=2)

    print("\n[SEAL] Sealing P1 lake with SHA-256 ...")
    root = seal_lake(LAKE_NAME, root=ROOT_DIR)
    print("\n[VERIFY] Running verify.py prior to writing control receipt ...")
    if verify(LAKE_NAME, root=ROOT_DIR, expect=root) != 0:
        raise SystemExit("VERIFY ABORT: P1 lake failed cryptographic verification.")

    receipt = {
        "run_id": "P1_GAIA_CEPHEIDS_POSITIVE_CONTROL",
        "executed_utc": datetime.now(timezone.utc).isoformat(),
        "lake": LAKE_NAME,
        "lake_root_digest_sha256": root,
        "n_cepheids": int(rows_final),
        "rows_dropped_null_extinction": int(rows_null_ag),
        "gate_measurements": prov["gate_measurements"],
        "verdict": (
            "PASS (Leavitt Law Recovered & Scramble Null Destroyed)"
            if (max_cv_r2 < 0.99 and r2_ols >= 0.50 and p_scramble < 0.01)
            else "FAIL"
        ),
    }
    os.makedirs(os.path.dirname(RECEIPT_PATH), exist_ok=True)
    with open(RECEIPT_PATH, "w", encoding="utf-8") as f:
        json.dump(receipt, f, indent=2)

    print("=" * 74)
    print(f"P1 POSITIVE CONTROL RECEIPT ({LAKE_NAME})")
    print("=" * 74)
    print(f"  Raw DCEP (S/N>10, RUWE<1.4)    : {rows_raw}")
    print(f"  Dropped for NULL ag_gspphot    : {rows_null_ag}")
    print(f"  Final Sealed DCEP (n)          : {rows_final}")
    print(f"  B1 Leakage Gate Max CV R^2     : {max_cv_r2:.4f} (threshold < 0.99)")
    print(f"  Leavitt OLS Fit                : M_G = {slope:.3f} * log10(P) + ({intercept:.3f})")
    print(f"  Leavitt OLS R^2                : {r2_ols:.4f} (Scramble 95% bar: {scramble_95:.4f}, p={p_scramble:.5f})")
    print(f"  Residual RMS / Meas Err RMS    : {residual_rms_mag:.3f} mag / {np.sqrt(mean_err_sq):.3f} mag")
    print(f"  Estimated Intrinsic Scatter    : {intrinsic_scatter_mag:.3f} mag")
    print(f"  Verdict                        : {receipt['verdict']}")
    print(f"  Root Digest (SHA-256)          : {root}")
    print("=" * 74)


if __name__ == "__main__":
    build_and_seal_p1()