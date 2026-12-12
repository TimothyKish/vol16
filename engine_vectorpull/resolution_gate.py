# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""Resolution-criterion gate (C1). Before spending the lake: is a win even on the table?

ceiling = max fraction of residual VARIANCE a model could ever explain, set by the intrinsic
          (error-deconvolved) scatter: (sigma_intrinsic / sigma_total)^2.
bar     = fractional RSS reduction a law must deliver to overcome its BIC parameter penalty:
          1 - n^(-extra_constants / n).
Winnable iff ceiling > bar. Parsimony (few constants) lowers the bar -> the 'lazy universe' bet
is literally the win condition."""
import numpy as np

def ceiling(sigma_intrinsic, sigma_total):
    return float((sigma_intrinsic / sigma_total) ** 2)

def bar(n_galaxies, extra_constants):
    return float(1.0 - n_galaxies ** (-extra_constants / n_galaxies))

def measure_intrinsic_scatter(resid_dex, err_dex):
    """Error-deconvolved intrinsic scatter: sqrt(var(residual) - mean(error^2)). In dex."""
    resid_dex = np.asarray(resid_dex, float); err_dex = np.asarray(err_dex, float)
    v = np.var(resid_dex) - np.mean(err_dex ** 2)
    return float(np.sqrt(max(v, 0.0)))

def gate(sigma_intrinsic, sigma_total, n_galaxies, constant_budgets):
    c = ceiling(sigma_intrinsic, sigma_total)
    bars = {int(k): bar(n_galaxies, k) for k in constant_budgets}
    return {
        "sigma_intrinsic": round(sigma_intrinsic, 4), "sigma_total": round(sigma_total, 4),
        "ceiling": round(c, 4),
        "bars": {k: round(v, 4) for k, v in bars.items()},
        "winnable": {k: bool(c > v) for k, v in bars.items()},
        "verdict": ("winnable with a <=%d-constant law" %
                    max([k for k, v in bars.items() if c > v], default=0))
                   if any(c > v for v in bars.values())
                   else "pre-emptively NULL at this budget (ceiling below bar)",
    }
