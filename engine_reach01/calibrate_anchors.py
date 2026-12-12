#!/usr/bin/env python3
"""calibrate_anchors.py -- Reach-01 / Mirror A two-anchor calibration.

Reads configs_reach01/mirror_a_cal.json (zero hard-coded thresholds) and:

    Anchor 1 (Nuclear GOE positive control):
        load the CSV input, assert pure J=0.5 & parity=+ (abort if mixed/missing),
        compute <r>, bootstrap SE, and both KS tests against Poisson/GOE;
        PASS iff mean_r >= min_mean_r_floor AND |mean_r - expected| <= max_se_sigma * se_boot.

    Anchor 2 (CHIME Poisson reference):
        exclude rows with non-empty _raw_payload.repeater_name,
        extract & sort _raw_payload.mjd_400,
        compute <r>, bootstrap SE, and both KS tests;
        PASS iff |mean_r - expected| <= max_abs_diff AND
                   |mean_r - expected| <= max_se_sigma * se_boot.

Writes receipts_reach01/mirror_a_calibration_receipt.json with SHA-256 hashes
of both inputs + the config file and overall status "BLESSED" iff both anchors PASS.

Exits non-zero on any abort so GATE D fails loudly on missing/corrupt data.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "engine_reach01"))

from spacing_ratio import spacing_ratios, bootstrap_mean_r, ks_test_ensembles

CONFIG_REL = "configs_reach01/mirror_a_cal.json"

REQUIRED_CONFIG_KEYS = [
    "reference_values",
    "bootstrap",
    "anchor1_nuclear_goe",
    "anchor2_chime_poisson",
    "receipt_path",
]


def abort(msg):
    print(f"ABORT: {msg}", file=sys.stderr)
    sys.exit(2)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_config(path):
    if not path.is_file():
        abort(f"config file not found: {path}")
    try:
        with open(path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
    except Exception as e:
        abort(f"config file is not valid JSON: {e}")
    for key in REQUIRED_CONFIG_KEYS:
        if key not in cfg:
            abort(f"config missing required top-level key: {key}")
    for key in ("n_boot", "seed"):
        if key not in cfg["bootstrap"]:
            abort(f"config missing bootstrap.{key}")
    for anchor_key in ("anchor1_nuclear_goe", "anchor2_chime_poisson"):
        anchor = cfg[anchor_key]
        for key in ("path", "expected_mean_r"):
            if key not in anchor:
                abort(f"config missing {anchor_key}.{key}")
    return cfg


def dotted_get(d, dotted):
    cur = d
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


# --------------------------------------------------------------------------
# Anchor 1
# --------------------------------------------------------------------------

def score_anchor1(cfg, anchor, config_path_rel):
    path = REPO_ROOT / anchor["path"]
    if not path.is_file():
        abort(f"Anchor 1 input not found: {path}")
    required_j = str(anchor.get("required_j", "")).strip()
    required_parity = str(anchor.get("required_parity", "")).strip()
    energy_col = anchor.get("energy_col")
    j_col = anchor.get("j_col")
    parity_col = anchor.get("parity_col")
    if not energy_col or not j_col or not parity_col:
        abort("Anchor 1 config missing energy_col / j_col / parity_col")
    if not required_j or not required_parity:
        abort("Anchor 1 config missing required_j / required_parity")
    min_levels = int(anchor.get("min_levels", 0))
    if min_levels < 3:
        abort(f"Anchor 1 min_levels must be >= 3, got {min_levels}")

    rows = []
    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        for col in (energy_col, j_col, parity_col):
            if col not in fieldnames:
                abort(f"Anchor 1 CSV missing required column: {col} (have: {fieldnames})")
        for lineno, row in enumerate(reader, start=2):
            if row is None:
                continue
            energy_raw = row.get(energy_col)
            j_raw = (row.get(j_col) or "").strip()
            parity_raw = (row.get(parity_col) or "").strip()
            if energy_raw is None:
                abort(f"Anchor 1 CSV row {lineno}: missing {energy_col}")
            if j_raw == "" or parity_raw == "":
                abort(f"Anchor 1 CSV row {lineno}: empty {j_col} or {parity_col}")
            try:
                energy = float(energy_raw)
            except Exception as e:
                abort(f"Anchor 1 CSV row {lineno}: non-numeric {energy_col}: {energy_raw!r} ({e})")
            if not math.isfinite(energy):
                abort(f"Anchor 1 CSV row {lineno}: non-finite {energy_col}={energy!r}")
            if j_raw != required_j or parity_raw != required_parity:
                abort(
                    f"Anchor 1 CSV row {lineno}: expected pure J={required_j} parity={required_parity}, "
                    f"got J={j_raw!r} parity={parity_raw!r} (mixed or wrong-J/parity rows are forbidden)"
                )
            rows.append((energy, j_raw, parity_raw, lineno))

    if len(rows) < min_levels:
        abort(f"Anchor 1: only {len(rows)} rows after filtering, below min_levels={min_levels}")

    energies = np.array([r[0] for r in rows], dtype=float)
    order = np.argsort(energies)
    energies_sorted = energies[order]
    # verify strictly increasing AFTER sorting; if the input was already sorted,
    # require it strictly (spec: abort on unsorted).
    if not np.all(np.diff(energies) > 0.0):
        abort(
            "Anchor 1 CSV energy column is unsorted/non-strictly-increasing "
            "(deterministic order expected by the calibrator; aborting)"
        )
    if not np.all(np.diff(energies_sorted) > 0.0):
        abort("Anchor 1: energies not strictly increasing after sort")

    x = energies_sorted
    ratios = spacing_ratios(x)
    boot = bootstrap_mean_r(x, n_boot=int(cfg["bootstrap"]["n_boot"]), seed=int(cfg["bootstrap"]["seed"]))
    ks = ks_test_ensembles(ratios)

    expected = float(anchor["expected_mean_r"])
    floor = float(anchor.get("min_mean_r_floor", 0.0))
    max_se_sigma = float(anchor.get("max_se_sigma", 3.0))

    abs_diff = abs(boot["mean_r"] - expected)
    se_criterion = abs_diff <= max_se_sigma * boot["se_boot"]
    floor_criterion = boot["mean_r"] >= floor
    passed = se_criterion and floor_criterion

    return {
        "id": "anchor1_nuclear_goe",
        "input_path": anchor["path"],
        "input_sha256": sha256_file(path),
        "n_levels_input": len(rows),
        "n_levels_used": int(x.size),
        "n_ratios": int(ratios.size),
        "ascending_input_verified": True,
        "required_j": required_j,
        "required_parity": required_parity,
        "pure_j_parity_verified": True,
        "mean_r": boot["mean_r"],
        "se_boot": boot["se_boot"],
        "expected_mean_r": expected,
        "abs_diff": abs_diff,
        "min_mean_r_floor": floor,
        "max_se_sigma": max_se_sigma,
        "floor_criterion_pass": floor_criterion,
        "se_sigma_criterion_pass": se_criterion,
        "ks": ks,
        "status": "PASS" if passed else "FAIL",
        "pass": passed,
    }


# --------------------------------------------------------------------------
# Anchor 2
# --------------------------------------------------------------------------

def score_anchor2(cfg, anchor, config_path_rel):
    path = REPO_ROOT / anchor["path"]
    if not path.is_file():
        abort(f"Anchor 2 input not found: {path}")
    time_field = anchor.get("time_field")
    repeater_field = anchor.get("repeater_field")
    exclude_repeaters = bool(anchor.get("exclude_repeaters", True))
    min_events = int(anchor.get("min_events", 0))
    if min_events < 3:
        abort(f"Anchor 2 min_events must be >= 3, got {min_events}")
    if not time_field:
        abort("Anchor 2 config missing time_field")

    events = []  # (mjd_400, repeater_name)
    n_lines = 0
    with open(path, "r", encoding="utf-8") as f:
        for lineno, raw in enumerate(f, start=1):
            raw = raw.strip()
            if not raw:
                continue
            n_lines += 1
            try:
                d = json.loads(raw)
            except Exception as e:
                abort(f"Anchor 2 jsonl line {lineno}: not valid JSON: {e}")
            repeater = dotted_get(d, repeater_field) if repeater_field else None
            if exclude_repeaters and repeater not in (None, ""):
                continue
            mjd_raw = dotted_get(d, time_field)
            if mjd_raw is None:
                abort(f"Anchor 2 line {lineno}: missing {time_field}")
            try:
                mjd = float(mjd_raw)
            except Exception as e:
                abort(f"Anchor 2 line {lineno}: non-numeric {time_field}={mjd_raw!r} ({e})")
            if not math.isfinite(mjd):
                abort(f"Anchor 2 line {lineno}: non-finite {time_field}={mjd!r}")
            events.append(mjd)

    if not events:
        abort("Anchor 2: no events survived repeater-name exclusion")
    if len(events) < min_events:
        abort(f"Anchor 2: only {len(events)} events after exclusion, below min_events={min_events}")

    x = np.array(events, dtype=float)
    order = np.argsort(x)
    x_sorted = x[order]
    if not np.all(np.diff(x_sorted) > 0.0):
        abort(
            "Anchor 2 has zero or negative spacings after sort "
            "(at least one duplicate _raw_payload.mjd_400 survived exclusion)"
        )

    ratios = spacing_ratios(x_sorted)
    boot = bootstrap_mean_r(x_sorted, n_boot=int(cfg["bootstrap"]["n_boot"]), seed=int(cfg["bootstrap"]["seed"]))
    ks = ks_test_ensembles(ratios)

    expected = float(anchor["expected_mean_r"])
    max_abs_diff = float(anchor.get("max_abs_diff", 0.03))
    max_se_sigma = float(anchor.get("max_se_sigma", 3.0))

    abs_diff = abs(boot["mean_r"] - expected)
    abs_diff_criterion = abs_diff <= max_abs_diff
    se_sigma_criterion = abs_diff <= max_se_sigma * boot["se_boot"]
    passed = abs_diff_criterion and se_sigma_criterion

    return {
        "id": "anchor2_chime_poisson",
        "input_path": anchor["path"],
        "input_sha256": sha256_file(path),
        "time_field": time_field,
        "repeater_field": repeater_field,
        "exclude_repeaters": exclude_repeaters,
        "n_lines_input": n_lines,
        "n_events_total_after_exclusion": int(x_sorted.size),
        "n_ratios": int(ratios.size),
        "ascending_input_verified": False,  # spec: extract & sort; sort is explicit
        "ascending_after_sort_verified": True,
        "mean_r": boot["mean_r"],
        "se_boot": boot["se_boot"],
        "expected_mean_r": expected,
        "abs_diff": abs_diff,
        "max_abs_diff": max_abs_diff,
        "max_se_sigma": max_se_sigma,
        "abs_diff_criterion_pass": abs_diff_criterion,
        "se_sigma_criterion_pass": se_sigma_criterion,
        "ks": ks,
        "status": "PASS" if passed else "FAIL",
        "pass": passed,
    }


# --------------------------------------------------------------------------
# Receipt
# --------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Reach-01 / Mirror A anchor calibrator")
    parser.add_argument("--config", required=True,
                        help="Path to mirror_a_cal.json (relative to repo root or absolute)")
    args = parser.parse_args()

    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = REPO_ROOT / config_path
    config_path = config_path.resolve()

    cfg = load_config(config_path)

    anchor1 = cfg["anchor1_nuclear_goe"]
    anchor2 = cfg["anchor2_chime_poisson"]

    result_a1 = score_anchor1(cfg, anchor1, str(config_path))
    result_a2 = score_anchor2(cfg, anchor2, str(config_path))

    both_pass = bool(result_a1["pass"]) and bool(result_a2["pass"])

    receipt = {
        "status": "BLESSED" if both_pass else "NOT_BLESSED",
        "reference_values": cfg["reference_values"],
        "bootstrap": {
            "n_boot": int(cfg["bootstrap"]["n_boot"]),
            "seed": int(cfg["bootstrap"]["seed"]),
        },
        "config_path": str(config_path.relative_to(REPO_ROOT)) if config_path.is_relative_to(REPO_ROOT) else str(config_path),
        "config_sha256": sha256_file(config_path),
        "anchors": [result_a1, result_a2],
        "overall": {
            "anchor1_status": result_a1["status"],
            "anchor2_status": result_a2["status"],
            "both_passed": both_pass,
            "n_anchors_passed": int(result_a1["pass"]) + int(result_a2["pass"]),
            "n_anchors_total": 2,
        },
    }

    receipt_path = Path(cfg["receipt_path"])
    if not receipt_path.is_absolute():
        receipt_path = REPO_ROOT / receipt_path
    receipt_path.parent.mkdir(parents=True, exist_ok=True)

    with open(receipt_path, "w", encoding="utf-8") as f:
        json.dump(receipt, f, indent=2, sort_keys=False)

    print("=== Reach-01 / Mirror A Calibration Receipt ===")
    print(f"Config:           {receipt['config_path']} (sha256 {receipt['config_sha256'][:16]}...)")
    print(f"Anchor 1:         {result_a1['status']}  mean_r={result_a1['mean_r']:.6f}  se={result_a1['se_boot']:.6f}  n={result_a1['n_levels_used']}")
    print(f"  floor>=0.49?:    {result_a1['floor_criterion_pass']}  se_sigma?: {result_a1['se_sigma_criterion_pass']}  abs_diff={result_a1['abs_diff']:.6f}")
    print(f"Anchor 2:         {result_a2['status']}  mean_r={result_a2['mean_r']:.6f}  se={result_a2['se_boot']:.6f}  n={result_a2['n_events_total_after_exclusion']}")
    print(f"  abs_diff<=0.03?: {result_a2['abs_diff_criterion_pass']}  se_sigma?: {result_a2['se_sigma_criterion_pass']}  abs_diff={result_a2['abs_diff']:.6f}")
    print(f"Overall:          {receipt['status']}  ({receipt['overall']['n_anchors_passed']}/2 anchors pass)")
    print(f"Receipt written:  {receipt_path}")

    return 0 if both_pass else 3


if __name__ == "__main__":
    sys.exit(main())
