# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================
"""
report_02_leavitt.py  --  per-target Leavitt figure (plugin).

Scatter of abs_mag_G vs log10_P with the OLS line, one per pull target with a receipt and a
readable sealed lake. Disable by moving to disabled_reports/.
"""
import os

import numpy as np
import pandas as pd


def generate(context):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return []
    made = []
    for t in context["targets"]:
        r, lake_csv = t["receipt"], t["sealed_lake"]
        if not r or not lake_csv or not os.path.isfile(lake_csv):
            continue
        df = pd.read_csv(lake_csv)
        if not {"log10_P", "abs_mag_G"}.issubset(df.columns):
            continue
        x, y = df["log10_P"].to_numpy(float), df["abs_mag_G"].to_numpy(float)
        slope = r["leavitt_slope"]
        intercept = float(np.mean(y) - slope * np.mean(x))
        fig, ax = plt.subplots(figsize=(6.2, 4.5), dpi=200)
        ax.scatter(x, y, s=11, c="#1565c0", alpha=0.6, zorder=2, label=f"n={r['n']}")
        xs = np.array([x.min(), x.max()])
        ax.plot(xs, slope * xs + intercept, c="#aa2d0a", lw=2, zorder=3,
                label=f"OLS slope {slope:.3f}")
        ax.invert_yaxis()
        ax.set_xlabel("log₁₀(Period / days)"); ax.set_ylabel("absolute G magnitude")
        kind = "SYNTHETIC" if "Synthetic" in t["lake"] else "real (Vol 16 target)"
        ax.set_title(f"{r['lake']} [{kind}] — R²={r['leavitt_r2']:.3f}, t={r['leavitt_t_slope']:.1f}",
                     fontsize=9.5)
        ax.legend(fontsize=8, loc="upper right")
        path = os.path.join(context["output_dir"], f"{r['lake']}_leavitt.png")
        fig.tight_layout(); fig.savefig(path); plt.close(fig)
        made.append(path)
    return made
