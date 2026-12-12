# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""Pull-engine nulls. The scramble is the spine (per Mondy B4 it must run at FULL production
capacity -- the identical symbolic search used on the real data). Breaking the features<->residual
pairing destroys any genuine law while leaving the marginals intact; the best R^2 a full-capacity
search still reaches on scrambled data is the measured null bar."""
import numpy as np
from symbolic_collapse import collapse

def scramble_null(X, y, n_reps, search_kwargs, seed=0):
    """Permute y against X and run the SAME search. Returns the array of in-sample R^2 (the bar)."""
    X = np.asarray(X, float); y = np.asarray(y, float)
    rng = np.random.default_rng(seed)
    bars = []
    for i in range(n_reps):
        ys = rng.permutation(y)
        bars.append(collapse(X, ys, seed=1000 + i, **search_kwargs)["r2_insample"])
    return np.array(bars)

def synthetic_null(n, d, n_reps, search_kwargs, seed=0):
    """Pure-Gaussian features and target: a no-structure control for the search's capacity."""
    rng = np.random.default_rng(seed)
    bars = []
    for i in range(n_reps):
        X = rng.standard_normal((n, d)); y = rng.standard_normal(n)
        bars.append(collapse(X, y, seed=2000 + i, **search_kwargs)["r2_insample"])
    return np.array(bars)

def clears_null(signal_r2, null_bars, margin_sigma=3.0):
    """Signal clears the null only if it beats the measured bar by margin_sigma standard deviations."""
    mu, sd = float(null_bars.mean()), float(null_bars.std())
    z = (signal_r2 - mu) / sd if sd > 0 else float("inf")
    return {"signal_r2": round(signal_r2, 4), "null_mean": round(mu, 4),
            "null_max": round(float(null_bars.max()), 4), "z": round(z, 2),
            "clears": bool(z >= margin_sigma and signal_r2 > null_bars.max())}
