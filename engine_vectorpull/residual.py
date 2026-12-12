# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""The pull = the residual against a known-broken baseline. r = g_obs - g_baseline.
Baseline is the RAR (McGaugh-Lelli-Schombert 2016), its one free parameter g_dagger from config.
Scatter is measured in dex (log10), the convention of the RAR literature."""
import numpy as np

def rar_baseline(g_bar, g_dagger):
    """The radial acceleration relation interpolation function. One parameter, g_dagger."""
    g_bar = np.asarray(g_bar, float)
    return g_bar / (1.0 - np.exp(-np.sqrt(g_bar / g_dagger)))

def residual_linear(g_obs, g_bar, g_dagger):
    return np.asarray(g_obs, float) - rar_baseline(g_bar, g_dagger)

def residual_dex(g_obs, g_bar, g_dagger):
    """log10(g_obs) - log10(RAR(g_bar)); the pull in dex. This is what we read a law out of."""
    return np.log10(np.asarray(g_obs, float)) - np.log10(rar_baseline(g_bar, g_dagger))
