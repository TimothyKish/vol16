# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================
"""
report_01_summary.py  --  Vector Compass cross-target summary (plugin).

Writes one markdown table covering EVERY compass target that has a receipt. Drop this file into
reports_vectorcompass/disabled_reports/ to turn it off.
"""
import os
from datetime import datetime, timezone


def generate(context):
    out = os.path.join(context["output_dir"], "00_summary_compass.md")
    lines = [
        "# Vector Compass — Run Summary",
        f"*Generated {datetime.now(timezone.utc).date()} · run `{context['run_timestamp']}` · "
        f"{len(context['targets'])} target(s)*",
        "",
        "| lake | n | S₂ (align) | S₄ (OPM) | 95% bar | phase | verdict |",
        "|---|---|---|---|---|---|---|",
    ]
    for t in context["targets"]:
        r = t["receipt"]
        if not r:
            lines.append(f"| {t['lake']} | — | — | — | — | — | *(no receipt yet — run the pipeline)* |")
            continue
        below = r["S2_rayleigh_doubled"] <= r["null_S_95"]
        s2 = f"{r['S2_rayleigh_doubled']:.4f}" + (" ↓null" if below else " ↑")
        lines.append(
            f"| {r['lake']} | {r['n']} | {s2} | {r['S4_opm_fourfold']:.4f} | "
            f"{r['null_S_95']:.4f} | {r['mean_phase_deg']}° ({r['phase_config']}) | {r['verdict'][:52]} |")
    lines += [
        "",
        "*S₄ firing is OPM-axis structure, never a demonstration of alignment (AM-COMPASS-02 Rev 2). "
        "A positive control is recovered only when S₂ clears the bar with phase ≈ 0.*",
    ]
    open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return [out]
