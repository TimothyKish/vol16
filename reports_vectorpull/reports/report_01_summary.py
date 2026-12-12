# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================
"""
report_01_summary.py  --  Vector Pull cross-target summary (plugin).

One markdown table over every pull target with a receipt. Disable by moving to disabled_reports/.
"""
import os
from datetime import datetime, timezone


def generate(context):
    out = os.path.join(context["output_dir"], "00_summary_pull.md")
    lines = [
        "# Vector Pull — Run Summary",
        f"*Generated {datetime.now(timezone.utc).date()} · run `{context['run_timestamp']}` · "
        f"{len(context['targets'])} target(s)*",
        "",
        "| lake | kind | n | B1 CV R² | self-test | Leavitt slope | R² | scramble p | recovery | verdict |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for t in context["targets"]:
        r = t["receipt"]
        kind = "synthetic" if "Synthetic" in t["lake"] else "real (Vol 16)"
        if not r:
            lines.append(f"| {t['lake']} | {kind} | — | — | — | — | — | — | — | *(no receipt yet)* |")
            continue
        rec = "MET" if r.get("recovery_met") else "not met"
        lines.append(
            f"| {r['lake']} | {kind} | {r['n']} | {r['B1_max_cv_r2']:.4f} | "
            f"{r.get('selftest_ingredients_cv_r2')} | {r['leavitt_slope']:.4f} | {r['leavitt_r2']:.4f} | "
            f"{r['scramble_p']:.4f} | {rec} | {r['verdict'][:40]} |")
    lines += [
        "",
        "*Vol 15 pull first light is the SYNTHETIC control (known injected law). The real-data pull — "
        "P1 Gaia and the P2/SPARC science lake — is pre-registered for Vol 16.*",
    ]
    open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    return [out]
