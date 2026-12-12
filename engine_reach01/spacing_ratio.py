#!/usr/bin/env python3
"""spacing_ratio.py -- Reach-01 / Mirror A spacing-ratio engine.

Pure Python + numpy + scipy implementation of the statistical ruler behind the
Anchor 1 (Nuclear GOE) and Anchor 2 (CHIME Poisson) calibrations.

Definitions (mirroring lean/KishLattice/Reach01/SpacingRatio.lean):
    r_n = min(s_n, s_{n+1}) / max(s_n, s_{n+1}),  s_n = x[n+1] - x[n]

Everything in this module is pure (no config files, no I/O). Callers supply the
data and the thresholds; this module aborts loudly on bad data.

Contract:
    * spacing_ratios(x)   -- validate x; abort unless strictly increasing finite 1-D;
                             return the array of spacing ratios (length len(x) - 2).
    * bootstrap_mean_r(...) -- mean_r + bootstrap SE over the ratios; 2000 resamples
                             by default (seed 42 by default; both are caller-tunable).
    * ks_test_ensembles(r) -- KS test of the empirical CDF of the ratios against
                             the Atas+2013 analytic Poisson CDF F_P(r) = 2r/(1+r)
                             and the Wigner-surmise GOE CDF F_GOE(r) = 2r^2/(1+r^2).
"""

from __future__ import annotations

import numpy as np
from scipy.stats import kstest

__all__ = ["spacing_ratios", "bootstrap_mean_r", "ks_test_ensembles",
           "poisson_cdf", "goe_cdf"]


def spacing_ratios(x) -> np.ndarray:
    """Return the r_n array for a strictly increasing 1-D finite input.

    Args:
        x: 1-D array-like of strictly increasing finite values (len >= 3).

    Returns:
        numpy.ndarray of float, shape (len(x) - 2,), with 0 < r_n <= 1.

    Raises:
        ValueError: if x is not finite/1-D/strictly increasing/too short, or if
                    any spacing, ratio or output is non-finite.
    """
    arr = np.asarray(x, dtype=float)
    if arr.ndim != 1:
        raise ValueError(
            f"spacing_ratios: input must be 1-D, got ndim={arr.ndim}")
    if arr.size < 3:
        raise ValueError(
            "spacing_ratios: need at least 3 points (>=2 spacings), "
            f"got {arr.size}")
    if not np.all(np.isfinite(arr)):
        raise ValueError(
            "spacing_ratios: input must be finite (NaN or inf detected)")
    spacings = np.diff(arr)
    if not np.all(np.isfinite(spacings)):
        raise ValueError("spacing_ratios: non-finite spacing detected")
    if np.any(spacings <= 0.0):
        raise ValueError(
            "spacing_ratios: input must be strictly increasing "
            "(some consecutive spacing <= 0)")
    numerator = np.minimum(spacings[:-1], spacings[1:])
    denominator = np.maximum(spacings[:-1], spacings[1:])
    ratios = numerator / denominator
    if not np.all(np.isfinite(ratios)):
        raise ValueError(
            "spacing_ratios: non-finite spacing ratio detected")
    if np.any(ratios < 0.0) or np.any(ratios > 1.0):
        raise ValueError(
            "spacing_ratios: produced ratios outside [0, 1] "
            "(this is a bug in the implementation)")
    return ratios


def bootstrap_mean_r(x, n_boot: int = 2000, seed: int = 42) -> dict:
    """Bootstrap mean and SE of the spacing ratios.

    Args:
        x: strictly increasing 1-D finite array (see spacing_ratios).
        n_boot: number of bootstrap resamples (>= 2 for a meaningful SE).
        seed: seed for the RNG (int); callers must pass the config-supplied seed.

    Returns:
        dict with mean_r, se_boot, n_levels, n_ratios.

    Raises:
        ValueError: if n_boot < 2, or on the same input-validation failures as
                    spacing_ratios.
    """
    if not isinstance(n_boot, int) or isinstance(n_boot, bool) or n_boot < 2:
        raise ValueError(f"bootstrap_mean_r: n_boot must be an int >= 2, got {n_boot!r}")
    arr = np.asarray(x, dtype=float)
    n_levels = int(arr.size)
    ratios = spacing_ratios(arr)
    mean_r = float(np.mean(ratios))
    if n_boot >= 2:
        rng = np.random.default_rng(seed)
        bootstrap_means = np.empty(n_boot, dtype=float)
        for i in range(n_boot):
            draw = rng.choice(ratios, size=ratios.size, replace=True)
            bootstrap_means[i] = np.mean(draw)
        se_boot = float(np.std(bootstrap_means, ddof=1))
    else:  # unreachable given the guard above, kept for clarity
        se_boot = float("nan")
    return {
        "mean_r": mean_r,
        "se_boot": se_boot,
        "n_levels": n_levels,
        "n_ratios": int(ratios.size),
    }


def poisson_cdf(r):
    """Analytic Atas+2013 Poisson folded-spacing-ratio CDF: F_P(r) = 2r/(1+r)."""
    r = np.asarray(r, dtype=float)
    return np.clip(2.0 * r / (1.0 + r), 0.0, 1.0)


def goe_cdf(r):
    """Wigner-surmise GOE folded-spacing-ratio CDF: F_GOE(r) = 2r^2/(1+r^2).

    Derived numerically from p(r) = 2r E[r stuff]; verified against direct
    Rayleigh-distributed spacing sampling with the KS test (see engine docs).
    """
    r = np.asarray(r, dtype=float)
    sq = np.square(r)
    return np.clip(2.0 * sq / (1.0 + sq), 0.0, 1.0)


def ks_test_ensembles(r) -> dict:
    """KS test of the empirical CDF of r against the analytic ensembles.

    Args:
        r: 1-D finite array of spacing ratios with 0 < r <= 1 (the output of
           spacing_ratios).

    Returns:
        dict with per-ensemble kstest statistics:
            {"poisson": {...}, "goe": {...}}  (statistic, pvalue, statistic_location,
            statistic_sign, cdf_description)

    Raises:
        ValueError: on non-finite or out-of-range input.
    """
    arr = np.asarray(r, dtype=float)
    if arr.ndim != 1:
        raise ValueError(f"ks_test_ensembles: input must be 1-D, got ndim={arr.ndim}")
    if arr.size < 2:
        raise ValueError("ks_test_ensembles: need at least 2 ratios")
    if not np.all(np.isfinite(arr)):
        raise ValueError("ks_test_ensembles: input must be finite (NaN or inf detected)")
    if np.any(arr <= 0.0):
        raise ValueError("ks_test_ensembles: ratios must be strictly positive")
    if np.any(arr > 1.0):
        raise ValueError("ks_test_ensembles: ratios must be <= 1")

    results = {}
    for name, cdf, desc in (
        ("poisson", poisson_cdf, "F_P(r) = 2r/(1+r)  (Atas+2013)"),
        ("goe", goe_cdf, "F_GOE(r) = 2r^2/(1+r^2)  (Wigner surmise)"),
    ):
        test = kstest(arr, cdf)
        results[name] = {
            "statistic": float(test.statistic),
            "pvalue": float(test.pvalue),
            "statistic_location": float(test.statistic_location),
            "statistic_sign": int(test.statistic_sign),
            "cdf": desc,
        }
    return results
