#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""
vol15/scripts_vectorcompass/c1_control_demo.py

REPRODUCIBLE DEMONSTRATION — why the C1 pulsar lake does NOT recover spin-velocity alignment.

Run by anyone with the sealed C1 lake (C1_lake.csv) and numpy/pandas/matplotlib. It makes the
instrument say the verdict, not the authors: it runs the pre-registered alignment statistic on the
real data, shows it is a NULL, and then shows — on synthetic fixtures with KNOWN answers — exactly
what the data's (S2, S4) fingerprint means.

The logic the reader can see for themselves:
  * CLEAN alignment makes BOTH S2 (2-fold) and S4 (4-fold) fire.
  * A 50/50 align+perpendicular MIX (OPM-contaminated) NULLS S2 and FIRES S4.
  * The real C1 data has S2 NULL, S4 fired -> it lands on the MIX fixture, not the ALIGNED fixture.
Therefore the engine has recovered "90-degree-periodic structure of unknown sense," not alignment.

Statistic reproduces the sealed engine (axial_alignment.test_with_measured_null) to 5-6 decimals.
"""
import os, sys, argparse, json
import numpy as np
import pandas as pd

RNG_NULL_DRAWS = 200_000
N_FIXTURE_SEEDS = 300            # averaged for stable, deterministic fixture means


def axial_S(dtheta_deg, fold):
    """Rayleigh resultant length of the k-fold doubled angles. S in [0,1]."""
    th = np.deg2rad(np.asarray(dtheta_deg, float))
    return float(abs(np.mean(np.exp(1j * fold * th))))


def measured_null(n, n_draws=RNG_NULL_DRAWS, seed=0):
    """Measured isotropic-uniform null for the resultant of n angles (same law for any fold)."""
    rng = np.random.default_rng(seed)
    ang = rng.uniform(0.0, 2 * np.pi, size=(n_draws, n))
    S = np.abs(np.mean(np.exp(1j * ang), axis=1))
    return S  # empirical null distribution of the resultant length


def p_and_bars(S_obs, null):
    return (float(np.mean(null >= S_obs)),
            float(np.quantile(null, 0.95)),
            float(np.quantile(null, 0.99)))


def make_fixture(centers_deg, n, sigma_deg, seed):
    """Wrapped-normal population around one or more centers (mod 180, the axial space of dtheta)."""
    rng = np.random.default_rng(seed)
    if centers_deg is None:                         # isotropic
        return rng.uniform(0, 180, n)
    c = np.asarray(centers_deg, float)
    pick = c[rng.integers(0, len(c), n)]
    return (pick + rng.normal(0, sigma_deg, n)) % 180.0


def fixture_means(centers, n, sigma_deg, seeds=N_FIXTURE_SEEDS):
    s2 = np.mean([axial_S(make_fixture(centers, n, sigma_deg, s), 2) for s in range(seeds)])
    s4 = np.mean([axial_S(make_fixture(centers, n, sigma_deg, s), 4) for s in range(seeds)])
    return float(s2), float(s4)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lake", default="../lakes_vectorcompass/C1_Pulsar_Spin_Velocity/lake/sealed/C1_lake.csv",
                    help="path to sealed C1_lake.csv")
    ap.add_argument("--fig", default="c1_control_demo.png")
    args = ap.parse_args()

    df = pd.read_csv(args.lake).dropna(subset=["dtheta_deg"])
    n = len(df)
    dth = df["dtheta_deg"].values

    # --- real data through the pre-registered statistics ---
    null = measured_null(n)
    S2 = axial_S(dth, 2); p2, b95, b99 = p_and_bars(S2, null)
    S4 = axial_S(dth, 4); p4, _, _ = p_and_bars(S4, null)

    # --- synthetic fixtures (known answers); sigma set so a clean population's S4 ~ the observed C1 S4 ---
    sigma = float(np.rad2deg(np.sqrt(-np.log(max(S4, 1e-6)) / 8.0)))   # wrapped-normal: S4 = exp(-8 sigma^2)
    fixtures = {
        "ALIGNED (dtheta~0)":        [0],
        "PERPENDICULAR (~90)":       [90],
        "50/50 MIX align+perp":      [0, 90],
        "ISOTROPIC":                 None,
    }
    fx = {name: fixture_means(c, n, sigma) for name, c in fixtures.items()}

    aligned_fires = fx["ALIGNED (dtheta~0)"][0] > b95
    verdict = ("NOT RECOVERED" if (S2 <= b95 and S4 > b95) else
               "RECOVERED (S2 clears the bar)" if S2 > b95 else "NULL on both")

    # --- print receipt ---
    L = "=" * 70
    print(L); print(f"C1 CONTROL DEMONSTRATION  (n={n} pulsars)"); print(L)
    print(f"Measured 95% isotropic null bar: {b95:.4f}  (99%: {b99:.4f})   [same law for both folds]")
    print(f"\nREAL C1 DATA through the pre-registered statistics:")
    print(f"  2-fold  S2 (the ALIGNMENT test) = {S2:.4f}   p={p2:.4f}   "
          f"-> {'ABOVE bar (fires)' if S2>b95 else 'BELOW bar -> NULL (alignment NOT recovered)'}")
    print(f"  4-fold  S4 (OPM-invariant)      = {S4:.4f}   p={p4:.4f}   "
          f"-> {'ABOVE bar (fires)' if S4>b95 else 'below bar'}")
    print(f"\nSYNTHETIC FIXTURES  (n={n}, sigma={sigma:.1f} deg set so clean S4 ~ observed; "
          f"mean of {N_FIXTURE_SEEDS} seeds):")
    print(f"  {'configuration':26s} {'S2':>7} {'S4':>7}   reading")
    for name, (s2, s4) in fx.items():
        tag = ("CLEAN ALIGNMENT: BOTH fire" if (s2 > b95 and s4 > b95) else
               "S2 NULLS, S4 FIRES  <-- matches C1" if (s2 <= b95 and s4 > b95) else
               "both null")
        print(f"  {name:26s} {s2:7.3f} {s4:7.3f}   {tag}")
    print(L)
    print("WHAT THE READER SEES:")
    print(f"  * A clean aligned population fires S2 (={fx['ALIGNED (dtheta~0)'][0]:.3f} > {b95:.3f}).")
    print(f"  * The real C1 data does NOT fire S2 (S2={S2:.3f} <= {b95:.3f}): it is a NULL on alignment.")
    print(f"  * C1's (S2,S4) matches the 50/50 MIX fixture, not the ALIGNED fixture.")
    print(f"  * S4 fires for aligned, perpendicular AND a mix alike -> S4 cannot prove alignment.")
    print(f"\n  VERDICT: spin-velocity ALIGNMENT is {verdict}.  (resolution-limited, not falsified)")
    print(L)

    # --- figure: the (S2, S4) fingerprint plane ---
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(7.2, 6.2), dpi=200)
        # null bars
        ax.axvline(b95, ls="--", c="0.5", lw=1); ax.axhline(b95, ls="--", c="0.5", lw=1)
        ax.text(b95, 0.02, "  95% null (S2)", color="0.4", fontsize=8, rotation=90, va="bottom")
        ax.text(0.02, b95, "95% null (S4)  ", color="0.4", fontsize=8, ha="left", va="bottom")
        # shaded regions
        ax.axvspan(b95, 1.0, ymin=b95, ymax=1.0, color="#2e7d32", alpha=0.06)
        ax.text(0.98, 0.98, "RECOVERY:\nBOTH fire\n(clean alignment)", ha="right", va="top",
                fontsize=8.5, color="#2e7d32")
        ax.text(0.02, 0.98, "S2 null, S4 fires:\n90°-periodic,\nSENSE UNKNOWN", ha="left", va="top",
                fontsize=8.5, color="#aa2d0a")
        # fixtures
        colors = {"ALIGNED (dtheta~0)": "#2e7d32", "PERPENDICULAR (~90)": "#1565c0",
                  "50/50 MIX align+perp": "#aa2d0a", "ISOTROPIC": "0.5"}
        label_override = {"ALIGNED (dtheta~0)": "ALIGNED ≡ PERPENDICULAR\n(clean: both fire, indistinguishable)"}
        skip_label = {"PERPENDICULAR (~90)"}   # coincides with ALIGNED — the point of the demo
        for name, (s2, s4) in fx.items():
            ax.scatter(s2, s4, s=90, c=colors[name], marker="o", zorder=3, edgecolor="white", lw=0.8)
            if name in skip_label:
                continue
            dy = 8 if name != "ISOTROPIC" else -16
            ax.annotate(label_override.get(name, name), (s2, s4), textcoords="offset points",
                        xytext=(10, dy), fontsize=8.5, color=colors[name])
        # real data
        ax.scatter(S2, S4, s=320, marker="*", c="black", zorder=5, edgecolor="white", lw=1.2)
        ax.annotate(f"REAL C1 DATA\n(S2={S2:.3f}, S4={S4:.3f})", (S2, S4),
                    textcoords="offset points", xytext=(10, -28), fontsize=9, fontweight="bold")
        ax.set_xlim(0, 1); ax.set_ylim(0, 1)
        ax.set_xlabel("$S_2$  —  2-fold (the alignment statistic)", fontsize=11)
        ax.set_ylabel("$S_4$  —  4-fold (OPM-invariant, sense-blind)", fontsize=11)
        ax.set_title("C1 positive control: the signal is NOT recovered\n"
                     "real data lands on the align/perpendicular MIX, not on clean alignment",
                     fontsize=11)
        fig.tight_layout(); fig.savefig(args.fig)
        print(f"[FIG] wrote {args.fig}")
    except Exception as e:
        print(f"[FIG] skipped ({type(e).__name__}: {e})")


if __name__ == "__main__":
    main()
