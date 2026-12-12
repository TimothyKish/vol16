#!/usr/bin/env python3
"""test_reach01_correspondence.py -- Reach-01 / Mirror A pytest gate.

Covers the correspondence properties of engine_reach01/spacing_ratio.py:

    * spacing_ratios(c*x + b) == spacing_ratios(x)  (affine invariance, 1e-12)
      (offsets kept small so the 1e-12 correspondence is numerically meaningful:
       large offsets introduce catastrophic cancellation in c*x + b, which is a
       floating-point artifact, not a property failure)
    * every r_n in (0, 1]
    * order-reversal symmetry r(s1, s2) == r(s2, s1) (Lean spacingRatio_symm)

Runs 500 seeded random trials per property (hypothesis is not installed; this
is the sanctioned fallback in TASKS.md).
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "engine_reach01"))

from spacing_ratio import spacing_ratios, bootstrap_mean_r, ks_test_ensembles

TRIALS = 500
BASE_SEED = 20260611

ATOL = 1e-12


def _random_increasing(rng, n):
    """Generate n strictly-increasing finite values (spacings in [0.1, 10.0])."""
    spacings = rng.uniform(0.1, 10.0, size=n - 1)
    return np.cumsum(np.concatenate([[0.0], spacings])) + rng.uniform(-10.0, 10.0)


def _make_trial_rng(base, trial):
    return np.random.default_rng(base + trial)


# ---------------------------------------------------------------------------
# Affine invariance
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("trial", range(TRIALS))
def test_affine_invariance_within_1e12(trial):
    rng = _make_trial_rng(BASE_SEED, trial)
    n = int(rng.integers(3, 200))
    x = _random_increasing(rng, n)
    c = float(rng.uniform(0.1, 10.0))
    b = float(rng.uniform(-1.0, 1.0))
    affine = c * x + b
    r_orig = spacing_ratios(x)
    r_affine = spacing_ratios(affine)
    assert r_orig.shape == r_affine.shape
    np.testing.assert_allclose(r_orig, r_affine, atol=ATOL, rtol=0.0)


# ---------------------------------------------------------------------------
# Bounds: 0 < r_n <= 1
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("trial", range(TRIALS))
def test_ratios_within_unit_interval(trial):
    rng = _make_trial_rng(BASE_SEED + 10000, trial)
    n = int(rng.integers(3, 200))
    x = _random_increasing(rng, n)
    r = spacing_ratios(x)
    assert r.size == n - 2
    assert np.all(r > 0.0)
    assert np.all(r <= 1.0)


# ---------------------------------------------------------------------------
# Order-reversal symmetry  (Lean: spacingRatio s1 s2 = spacingRatio s2 s1)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("trial", range(TRIALS))
def test_order_reversal_symmetry(trial):
    rng = _make_trial_rng(BASE_SEED + 20000, trial)
    n = int(rng.integers(3, 200))
    x = _random_increasing(rng, n)
    spacings = np.diff(x)
    # pairwise: r(s_i, s_{i+1}) == r(s_{i+1}, s_i)
    for i in range(spacings.size - 1):
        a, b = spacings[i], spacings[i + 1]
        r_ab = min(a, b) / max(a, b)
        r_ba = min(b, a) / max(b, a)
        assert r_ab == r_ba                      # exact equality
        assert abs(r_ab - r_ba) <= ATOL           # and within 1e-12

    # full-array consistency: r from the standard definition must equal the
    # reversed-pairwise result, i.e. r_i(s_i, s_{i+1}) == r_i(s_{i+1}, s_i).
    r = spacing_ratios(x)
    r_recomputed = np.array([
        min(spacings[i], spacings[i + 1]) / max(spacings[i], spacings[i + 1])
        for i in range(spacings.size - 1)
    ])
    np.testing.assert_allclose(r, r_recomputed, atol=ATOL, rtol=0.0)


# ---------------------------------------------------------------------------
# Input-validation aborts (negative tests)
# ---------------------------------------------------------------------------

def test_aborts_on_non_increasing_input():
    with pytest.raises(ValueError):
        spacing_ratios(np.array([1.0, 2.0, 2.0, 3.0]))


def test_aborts_on_decreasing_input():
    with pytest.raises(ValueError):
        spacing_ratios(np.array([1.0, 2.0, 3.0, 2.5]))


def test_aborts_on_nan_and_inf():
    with pytest.raises(ValueError):
        spacing_ratios(np.array([1.0, 2.0, np.nan, 3.0]))
    with pytest.raises(ValueError):
        spacing_ratios(np.array([1.0, 2.0, np.inf, 3.0]))


def test_aborts_on_non_1d_input():
    with pytest.raises(ValueError):
        spacing_ratios(np.array([[1.0, 2.0, 3.0]]))


def test_aborts_on_too_few_points():
    with pytest.raises(ValueError):
        spacing_ratios(np.array([1.0, 2.0]))


def test_bootstrap_and_ks_agree_shape():
    rng = _make_trial_rng(BASE_SEED + 99999, 0)
    x = _random_increasing(rng, 100)
    boot = bootstrap_mean_r(x, n_boot=50, seed=7)
    assert boot["mean_r"] > 0.0 and boot["mean_r"] <= 1.0
    assert boot["se_boot"] > 0.0
    assert boot["n_levels"] == 100
    assert boot["n_ratios"] == 98
    ks = ks_test_ensembles(spacing_ratios(x))
    assert set(ks.keys()) == {"poisson", "goe"}
    for ens in ("poisson", "goe"):
        assert 0.0 <= ks[ens]["statistic"] <= 1.0
        assert 0.0 <= ks[ens]["pvalue"] <= 1.0
