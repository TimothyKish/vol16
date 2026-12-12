#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""
vol15/engines/compass/axial_alignment.py  --  the C1 statistic, named and implemented.
Canonical version authored by Mondy (referee) on the AM-LAKE-01 pass; it supersedes Atlas's
earlier parallel draft. One implementation only, to avoid divergence.

The config says "2-D on-sky axial (mean of angles strictly forbidden)". That is the right
prohibition but it is not a statistic. This is the statistic.

Spin position angle from RVM carries a 180-degree ambiguity: the spin AXIS is known, its sign is
not. Axial data has period pi, so circular statistics apply only after DOUBLING the angles
(period 2pi). The test is then Rayleigh:

    S = | (1/n) * sum_j exp(2i * dtheta_j) |      dtheta = angle(v_sky, spin_axis)
    under isotropy,  2*n*S^2 ~ chi2_2,  so  p = exp(-n * S^2)

S near 1 => aligned OR anti-aligned (indistinguishable, and that is correct: alignment of an axis
with a direction is itself an axial question). The mean doubled-angle PHASE (added below) separates
the two for the control: ~0 deg = aligned (the known pulsar signal), ~90 deg = perpendicular.
"""
import numpy as np

def axial_alignment(pa_spin_deg, pmra, pmdec):
    """Rayleigh-on-doubled-angles between on-sky velocity and spin axis.
    Returns (S, p_value, n). Inputs are per-pulsar arrays."""
    pa_spin = np.deg2rad(np.asarray(pa_spin_deg, float))
    pa_vel = np.arctan2(np.asarray(pmra, float), np.asarray(pmdec, float))  # PA East of North
    dtheta = pa_vel - pa_spin
    n = len(dtheta)
    S = np.abs(np.mean(np.exp(2j * dtheta)))
    p = float(np.exp(-n * S**2))          # Rayleigh, large-n; use MC null below for small n
    return float(S), p, n

def isotropic_null(n, n_draws=200_000, seed=0):
    """Measured null, not assumed. Returns the S distribution under isotropy."""
    rng = np.random.default_rng(seed)
    ang = rng.uniform(0, np.pi, size=(n_draws, n))      # axial => period pi
    return np.abs(np.mean(np.exp(2j * ang), axis=1))

def test_with_measured_null(pa_spin_deg, pmra, pmdec, n_draws=200_000, seed=0):
    pa_spin = np.deg2rad(np.asarray(pa_spin_deg, float))
    pa_vel = np.arctan2(np.asarray(pmra, float), np.asarray(pmdec, float))
    dtheta = pa_vel - pa_spin
    S = float(np.abs(np.mean(np.exp(2j * dtheta))))
    n = len(dtheta)
    # ATLAS refinement: mean doubled-angle phase, folded to [0,90] deg, distinguishes the
    # control's ALIGNED case (~0) from PERPENDICULAR (~90); S alone cannot tell them apart.
    phase_deg = abs(float(np.rad2deg(np.angle(np.mean(np.exp(2j * dtheta)))) / 2.0))  # [0,90]
    null = isotropic_null(n, n_draws, seed)
    return {"S": S, "n": n,
            "p_analytic": float(np.exp(-n * S**2)),
            "p_empirical": float((null >= S).mean()),
            "mean_phase_deg": round(phase_deg, 1),
            "config": "aligned" if phase_deg < 22.5 else ("perpendicular" if phase_deg > 67.5 else "oblique"),
            "null_S_95": float(np.quantile(null, 0.95)),
            "null_S_99": float(np.quantile(null, 0.99))}

def power_table(fractions=(0.2, 0.3, 0.4, 0.5, 0.65, 0.8), ns=(20, 30, 50, 100),
                n_draws=20_000, seed=1):
    """Declare BEFORE the pull what alignment fraction each n can detect."""
    rng = np.random.default_rng(seed)
    print(f"{'n':>5} {'S_crit(5%)':>11} " + " ".join(f"f={f:<5.2f}" for f in fractions))
    rows = {}
    for n in ns:
        crit = float(np.quantile(isotropic_null(n, 50_000, seed), 0.95))
        row = f"{n:5d} {crit:11.3f} "
        rows[n] = {"S_crit": round(crit, 3)}
        for f in fractions:
            k = rng.random((n_draws, n)) < f
            ang = np.where(k, rng.normal(0, 0.25, (n_draws, n)), rng.uniform(0, np.pi, (n_draws, n)))
            S = np.abs(np.mean(np.exp(2j * ang), axis=1))
            pw = float((S > crit).mean())
            rows[n][f"f={f}"] = round(pw, 2)
            row += f" {pw:7.2f}"
        print(row)
    return rows

if __name__ == "__main__":
    print("SELF-TEST\n")
    rng = np.random.default_rng(3)
    n = 40
    print(" isotropic input (must NOT detect):")
    pa = rng.uniform(0, 180, n); th = rng.uniform(0, 2*np.pi, n)
    r = test_with_measured_null(pa, np.sin(th), np.cos(th))
    print(f"   S={r['S']:.3f}  p_emp={r['p_empirical']:.3f}  null S_95={r['null_S_95']:.3f}")
    print("\n aligned input (must detect, phase ~0):")
    pa = rng.uniform(0, 180, n); pa_v = pa + rng.normal(0, 8, n)
    r = test_with_measured_null(pa, np.sin(np.deg2rad(pa_v)), np.cos(np.deg2rad(pa_v)))
    print(f"   S={r['S']:.3f}  p_emp={r['p_empirical']:.5f}  phase={r['mean_phase_deg']} ({r['config']})")
    print("\n ANTI/PERP input (axial test must ALSO detect; phase ~90):")
    pa_v = pa + 90 + rng.normal(0, 8, n)
    r = test_with_measured_null(pa, np.sin(np.deg2rad(pa_v)), np.cos(np.deg2rad(pa_v)))
    print(f"   S={r['S']:.3f}  p_emp={r['p_empirical']:.5f}  phase={r['mean_phase_deg']} ({r['config']})")
    print("\nPOWER - declare this in the pre-registration before the pull:")
    power_table()
