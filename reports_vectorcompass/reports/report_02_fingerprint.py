# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================
"""
report_02_fingerprint.py  --  per-target S2/S4 figure vs the 95% null bar (plugin).

One figure per compass target with a receipt. Disable by moving to disabled_reports/.
"""
import os


def generate(context):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return []
    made = []
    for t in context["targets"]:
        r = t["receipt"]
        if not r:
            continue
        S2, S4, bar = r["S2_rayleigh_doubled"], r["S4_opm_fourfold"], r["null_S_95"]
        fig, ax = plt.subplots(figsize=(7, 3.1), dpi=200)
        ax.barh(["S4 (4-fold, OPM)", "S2 (2-fold, align)"], [S4, S2],
                color=["#aa2d0a", "#1565c0"], height=0.5, zorder=3)
        ax.axvline(bar, ls="--", c="0.4", lw=1.2, zorder=4)
        ax.text(bar, 1.55, f" 95% null = {bar:.3f}", color="0.3", fontsize=8, va="center")
        ax.set_xlim(0, max(0.4, S4 * 1.25)); ax.set_xlabel("Rayleigh resultant")
        ax.set_title(f"{r['lake']} (n={r['n']}) — phase {r['mean_phase_deg']}° ({r['phase_config']})",
                     fontsize=9.5)
        for y, v in [(1, S2), (0, S4)]:
            ax.text(v + 0.005, y, f"{v:.3f}", va="center", fontsize=9)
        path = os.path.join(context["output_dir"], f"{r['lake']}_fingerprint.png")
        fig.tight_layout(); fig.savefig(path); plt.close(fig)
        made.append(path)
    return made
