# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""Mass-to-light (Upsilon*) sensitivity sweep (gate C2). Leave-galaxies-out is blind to a shared
systematic; the sweep is the defense. g_bar = Upsilon* * g_star + g_gas, so scaling Upsilon*
shifts the stellar part coherently and a wrong Upsilon* manufactures a residual on its own.

Honest discriminator: find the Upsilon* the DATA prefers (min residual RMS), and ask whether a
real law still survives THERE.
  law survives at the preferred Upsilon* (high law-R^2, stable around it) -> candidate real.
  residual at the preferred Upsilon* is just noise (law-R^2 ~ 0) -> the apparent structure away
  from it was a mass-model artifact.
"""
import numpy as np
from residual import rar_baseline

def _law_r2(resid, predictor):
    a, b = np.polyfit(predictor, resid, 1)
    pred = a * predictor + b
    v = np.var(resid)
    return (0.0 if v == 0 else float(1.0 - np.var(resid - pred) / v)), float(a)

def sweep(g_obs, g_star, g_gas, g_dagger, predictor, multipliers):
    g_obs = np.asarray(g_obs, float); g_star = np.asarray(g_star, float)
    g_gas = np.asarray(g_gas, float); predictor = np.asarray(predictor, float)
    rows = []
    for m in multipliers:
        g_bar = m * g_star + g_gas
        r = np.log10(g_obs) - np.log10(rar_baseline(g_bar, g_dagger))
        r2, a = _law_r2(r, predictor)
        rows.append({"upsilon": float(m), "rms_dex": float(np.sqrt(np.mean(r**2))),
                     "law_r2": round(r2, 3), "coeff": round(a, 4)})
    return rows

def verdict(rows, law_r2_min=0.20):
    mstar = min(rows, key=lambda r: r["rms_dex"])      # Upsilon* the data prefers
    survives = mstar["law_r2"] >= law_r2_min
    return {"preferred_upsilon": mstar["upsilon"],
            "law_r2_at_preferred": mstar["law_r2"],
            "rms_at_preferred": round(mstar["rms_dex"], 4),
            "artifact": bool(not survives),
            "verdict": "law SURVIVES at preferred Upsilon* (candidate real)" if survives
                       else "mass-model ARTIFACT (no law at preferred Upsilon*)"}
