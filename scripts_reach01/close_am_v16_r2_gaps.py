#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================
"""
AM-V16-R2 Receipt Gap Closure Diagnostic (Read-Only on Lakes & Receipts).

Closes:
  - GAP 1: KS test vs Atas+2013 GUE surmise, Tekur+2018 second-order spacing
           ratio <r^(2)>, and empirical-CDF R^2 vs GOE on the frozen 166Er file.
  - GAP 2: Pulls sigma_int, sigma_total, deconvolution formula, and train-102
           fold provenance verbatim from runs/P2_SPARC_GATE1_RESOLUTION.receipt.json
           and engine_vectorpull/resolution_gate.py.
  - GAP 3: Inspects engine_reach01/spacing_ratio.py bootstrap unit and computes
           moving-block bootstrap SEs (L=5, L=10) + lag-1 autocorrelation rho_1
           on both frozen 166Er and CHIME sequences.
  - HOUSEKEEPING: Checks p2_sparc.json bic_bar_2_const and scans for local IBEX data.

    python scripts_reach01/close_am_v16_r2_gaps.py
"""
import csv
import hashlib
import inspect
import json
import math
import os
import sys

import numpy as np
from scipy import integrate, stats

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(REPO, "engine_reach01"))
sys.path.insert(0, os.path.join(REPO, "engine_vectorpull"))

import spacing_ratio as sr_mod  # noqa: E402
import resolution_gate as rg_mod  # noqa: E402


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _dotted_get(obj, dotted):
    cur = obj
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return None
        cur = cur[part]
    return cur


# --- Atas et al. (2013) folded GUE (beta=2) PDF & CDF on [0, 1] ---
# P_GUE(r) = (81 * sqrt(3) / (2 * pi)) * (r + r^2)^2 / (1 + r + r^2)^4, r in [0, 1]
_GUE_NORM = (81.0 * math.sqrt(3.0)) / (2.0 * math.pi)


def gue_pdf(r):
    r = np.asarray(r, dtype=float)
    return _GUE_NORM * ((r + r ** 2) ** 2) / ((1.0 + r + r ** 2) ** 4)


def gue_cdf(r):
    arr = np.atleast_1d(np.asarray(r, dtype=float))
    out = np.empty_like(arr, dtype=float)
    for i, val in enumerate(arr):
        if val <= 0.0:
            out[i] = 0.0
        elif val >= 1.0:
            out[i] = 1.0
        else:
            out[i], _ = integrate.quad(gue_pdf, 0.0, float(val), epsabs=1e-12, epsrel=1e-12)
    return float(out[0]) if np.ndim(r) == 0 else out


def second_order_ratios(x):
    """Tekur, Bhosale & Santhanam (2018), PRB 98, 104305:
    non-overlapping next-nearest-neighbor spacing ratios
      r^(2)_i = min(E_{i+2}-E_i, E_{i+4}-E_{i+2}) / max(E_{i+2}-E_i, E_{i+4}-E_{i+2}).
    Reference means (Table I): Poisson = 0.5000, GOE = 0.6744, GUE = 0.7400.
    """
    x = np.asarray(x, dtype=float)
    s_prev = x[2:-2] - x[:-4]
    s_next = x[4:] - x[2:-2]
    return np.minimum(s_prev, s_next) / np.maximum(s_prev, s_next)


def block_bootstrap_se(r, block_len=5, n_boot=2000, seed=42):
    """Moving-block bootstrap SE preserving within-sequence overlap correlation."""
    r = np.asarray(r, dtype=float)
    n = len(r)
    L = int(block_len)
    n_blocks = int(math.ceil(n / L))
    max_start = n - L + 1
    rng = np.random.default_rng(seed)
    means = np.empty(n_boot, dtype=float)
    for b in range(n_boot):
        starts = rng.integers(0, max_start, size=n_blocks)
        idx = np.concatenate([np.arange(s, s + L) for s in starts])[:n]
        means[b] = float(np.mean(r[idx]))
    return float(np.std(means, ddof=1))


def load_anchor1_er166(cfg):
    a1 = cfg["anchor1_nuclear_goe"]
    path = os.path.join(REPO, a1["path"])
    energies = []
    with open(path, "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            energies.append(float(row[a1["energy_col"]]))
    return np.asarray(energies, dtype=float), _sha256(path), path


def load_anchor2_chime(cfg):
    a2 = cfg["anchor2_chime_poisson"]
    path = os.path.join(REPO, a2["path"])
    times = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            rep = _dotted_get(obj, a2["repeater_field"])
            if a2.get("exclude_repeaters", True) and rep is not None and str(rep).strip() != "":
                continue
            t = _dotted_get(obj, a2["time_field"])
            if t is not None and math.isfinite(float(t)):
                times.append(float(t))
    times.sort()
    return np.asarray(times, dtype=float), _sha256(path), path


def main():
    cfg_path = os.path.join(REPO, "configs_reach01", "mirror_a_cal.json")
    cfg = json.load(open(cfg_path, encoding="utf-8"))
    cfg_sha = _sha256(cfg_path)
    n_boot = int(cfg["bootstrap"]["n_boot"])
    seed = int(cfg["bootstrap"]["seed"])

    # =========================================================================
    # GAP 1: GOE Anchor — KS vs GUE, r^(2) (Tekur+2018), and ECDF R^2 vs GOE
    # =========================================================================
    er_x, er_sha, _ = load_anchor1_er166(cfg)
    er_r = sr_mod.spacing_ratios(er_x)
    gue_norm_check, _ = integrate.quad(gue_pdf, 0.0, 1.0, epsabs=1e-12, epsrel=1e-12)
    ks_gue = stats.kstest(er_r, gue_cdf)

    # Empirical CDF R^2 vs Atas+2013 GOE CDF (in case R^2 goodness-of-fit is also wanted)
    r_sorted = np.sort(er_r)
    ecdf_y = (np.arange(1, len(r_sorted) + 1) - 0.5) / len(r_sorted)
    goe_y = sr_mod.goe_cdf(r_sorted)
    ss_res = float(np.sum((ecdf_y - goe_y) ** 2))
    ss_tot = float(np.sum((ecdf_y - np.mean(ecdf_y)) ** 2))
    ecdf_r2_goe = 1.0 - ss_res / ss_tot

    # True pre-registered 4th criterion: Tekur+2018 second-order spacing ratio r^(2)
    er_r2 = second_order_ratios(er_x)
    r2_mean = float(np.mean(er_r2))
    r2_se_block5 = block_bootstrap_se(er_r2, block_len=5, n_boot=n_boot, seed=seed)
    r2_se_block10 = block_bootstrap_se(er_r2, block_len=10, n_boot=n_boot, seed=seed)

    # =========================================================================
    # GAP 2: SPARC Variance Ceiling Provenance (pulled verbatim from receipt)
    # =========================================================================
    g1_path = os.path.join(REPO, "runs", "P2_SPARC_GATE1_RESOLUTION.receipt.json")
    g1 = json.load(open(g1_path, encoding="utf-8"))
    sigma_total = g1["rar_baseline_train"]["sigma_total_dex"]
    # Find the full_mcgaugh_error_at_n* key dynamically
    arm_b_key = [k for k in g1["resolution_gate"] if k.startswith("full_mcgaugh_error_at_n") and k != "full_mcgaugh_error_at_n102"][0]
    arm_b = g1["resolution_gate"][arm_b_key]
    ceiling_stored = arm_b["ceiling"]
    # Also pull sigma_int from the resolution_gate dict or compute check
    sigma_int = arm_b.get("sigma_int", math.sqrt(ceiling_stored) * sigma_total)
    deconv_src = inspect.getsource(rg_mod.measure_intrinsic_scatter).strip()

    # =========================================================================
    # GAP 3: Bootstrap Resampling Unit + Block-Bootstrap SE Check
    # =========================================================================
    boot_lines, boot_start = inspect.getsourcelines(sr_mod.bootstrap_mean_r)
    boot_end = boot_start + len(boot_lines) - 1

    ch_x, ch_sha, _ = load_anchor2_chime(cfg)
    ch_r = sr_mod.spacing_ratios(ch_x)

    er_iid_se = sr_mod.bootstrap_mean_r(er_x, n_boot=n_boot, seed=seed)["se_boot"]
    er_blk5_se = block_bootstrap_se(er_r, block_len=5, n_boot=n_boot, seed=seed)
    er_blk10_se = block_bootstrap_se(er_r, block_len=10, n_boot=n_boot, seed=seed)
    er_rho1 = float(np.corrcoef(er_r[:-1], er_r[1:])[0, 1])

    ch_iid_se = sr_mod.bootstrap_mean_r(ch_x, n_boot=n_boot, seed=seed)["se_boot"]
    ch_blk5_se = block_bootstrap_se(ch_r, block_len=5, n_boot=n_boot, seed=seed)
    ch_blk10_se = block_bootstrap_se(ch_r, block_len=10, n_boot=n_boot, seed=seed)
    ch_rho1 = float(np.corrcoef(ch_r[:-1], ch_r[1:])[0, 1])

    # =========================================================================
    # HOUSEKEEPING: p2_sparc.json bic_bar_2_const + local IBEX scan
    # =========================================================================
    p2_gates_path = os.path.join(REPO, "configs_vectorpull", "gates", "p2_sparc.json")
    p2_gates = json.load(open(p2_gates_path, encoding="utf-8"))
    bic2_stored = p2_gates["resolution_gate"]["bic_bar_2_const"]
    bic2_live = 1.0 - (47.0 ** (-2.0 / 47.0))

    ibex_hits = []
    for dp, _, files in os.walk(REPO):
        if ".lake" in dp or ".git" in dp:
            continue
        for fn in files:
            if "ibex" in fn.lower():
                ibex_hits.append(os.path.relpath(os.path.join(dp, fn), REPO))

    # =========================================================================
    # PRINT VERBATIM REPORT FOR ATLAS
    # =========================================================================
    print("=" * 78)
    print("AM-V16-R2 ENGINE-VERIFIED CLOSURE REPORT")
    print("=" * 78)
    print(f"Config SHA-256 : {cfg_sha[:16]}...  (166Er SHA-256: {er_sha[:16]}..., CHIME: {ch_sha[:16]}...)")

    print("\n--- GAP 1: GOE ANCHOR (166Er, N=167 levels, 165 ratios) ---")
    print(f"  GUE PDF norm check (integral 0..1) : {gue_norm_check:.12f}")
    print(f"  KS vs GUE (Atas+2013)              : D = {ks_gue.statistic:.6f}, p = {ks_gue.pvalue:.6g}")
    print(f"  Tekur+2018 <r^(2)> (N={len(er_r2)} ratios) : {r2_mean:.6f} +/- {r2_se_block5:.6f} (block L=5) / +/- {r2_se_block10:.6f} (L=10)")
    print(f"    Ref <r^(2)>: Poisson=0.5000, GOE=0.6744, GUE=0.7400")
    print(f"    |obs - GOE| = {abs(r2_mean - 0.6744):.4f} ({abs(r2_mean - 0.6744)/r2_se_block5:.2f} sigma) | "
          f"|obs - Poisson| = {abs(r2_mean - 0.5000):.4f} ({abs(r2_mean - 0.5000)/r2_se_block5:.2f} sigma) | "
          f"|obs - GUE| = {abs(r2_mean - 0.7400):.4f} ({abs(r2_mean - 0.7400)/r2_se_block5:.2f} sigma)")
    print(f"  ECDF R^2 vs GOE CDF (extra check)  : R^2 = {ecdf_r2_goe:.6f}")

    print("\n--- GAP 2: SPARC CEILING PROVENANCE (from runs/P2_SPARC_GATE1_RESOLUTION.receipt.json) ---")
    print(f"  split_enforced                     : {g1['split_enforced']}")
    print(f"  train_galaxies / train_rows        : {g1['counts']['train_galaxies']} / {g1['counts']['train_rows']}")
    print(f"  test_galaxies_heldout_untouched    : {g1['counts']['test_galaxies_heldout_untouched']}")
    print(f"  sigma_total (dex)                  : {sigma_total}")
    print(f"  sigma_int Arm B (dex)              : {sigma_int:.5f}")
    print(f"  ceiling stored ({arm_b_key}) : {ceiling_stored}")
    print(f"  (sigma_int / sigma_total)^2 check  : {(sigma_int / sigma_total)**2:.6f}")
    print(f"  deconvolution code (resolution_gate.py):\n    " + deconv_src.replace("\n", "\n    "))

    print("\n--- GAP 3: BOOTSTRAP UNIT & BLOCK-BOOTSTRAP SE CHECK ---")
    print(f"  code path/lines : engine_reach01/spacing_ratio.py:{boot_start}-{boot_end}")
    print("  source:")
    for ln in boot_lines:
        print("    " + ln.rstrip())
    print(f"  166Er (GOE)  mean={np.mean(er_r):.6f} | rho_1={er_rho1:+.4f} | "
          f"i.i.d. SE={er_iid_se:.6f} | block(L=5) SE={er_blk5_se:.6f} | block(L=10) SE={er_blk10_se:.6f}")
    print(f"    |mean - 0.5307| = {abs(np.mean(er_r)-0.5307):.6f} vs 3*SE(L=5)={3*er_blk5_se:.6f} -> "
          f"{'PASS' if abs(np.mean(er_r)-0.5307) <= 3*er_blk5_se else 'FAIL'}")
    print(f"  CHIME (spec) mean={np.mean(ch_r):.6f} | rho_1={ch_rho1:+.4f} | "
          f"i.i.d. SE={ch_iid_se:.6f} | block(L=5) SE={ch_blk5_se:.6f} | block(L=10) SE={ch_blk10_se:.6f}")
    print(f"    |mean - 0.3863| = {abs(np.mean(ch_r)-0.38629436):.6f} vs 3*SE(L=5)={3*ch_blk5_se:.6f} "
          f"({abs(np.mean(ch_r)-0.38629436)/ch_blk5_se:.2f} sigma) -> "
          f"{'STILL REJECTED' if abs(np.mean(ch_r)-0.38629436) > 3*ch_blk5_se else 'NOW WITHIN 3 SIGMA'}")

    print("\n--- HOUSEKEEPING ---")
    print(f"  p2_sparc.json bic_bar_2_const      : stored={bic2_stored} vs live(n=47)={bic2_live:.6f}")
    print(f"  Local IBEX files found in vol16    : {ibex_hits if ibex_hits else 'NONE (0 files)'}")
    print("=" * 78)


if __name__ == "__main__":
    main()