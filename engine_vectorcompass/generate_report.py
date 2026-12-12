#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""
engine_vectorcompass/generate_report.py  --  the REPORT stage (compass).

Reads a run receipt (runs/<run_id>.receipt.json) + the sealed lake and emits a human- and
Vera-facing report: a markdown summary + a figure, into the reports dir. Sovereign: every number
comes from the receipt (the report never recomputes a verdict); the lake is read only to draw.
This is the TEMPLATE for Vera's visual suite to emulate and extend.

    python generate_report.py --receipt ../runs/C1_PULSAR_POSITIVE_CONTROL.receipt.json \
        --probe ../lakes_vectorcompass/C1_Pulsar_Spin_Velocity --out ../reports_vectorcompass/output
"""
import argparse
import json
import os
from datetime import datetime, timezone

import numpy as np
import pandas as pd


def make_figure(df, r, path):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception as e:
        return f"(figure skipped: {type(e).__name__})"
    S2, S4, bar = r["S2_rayleigh_doubled"], r["S4_opm_fourfold"], r["null_S_95"]
    fig, ax = plt.subplots(figsize=(7, 3.2), dpi=200)
    ax.barh(["S4 (4-fold, OPM)", "S2 (2-fold, alignment)"], [S4, S2],
            color=["#aa2d0a", "#1565c0"], height=0.5, zorder=3)
    ax.axvline(bar, ls="--", c="0.4", lw=1.2, zorder=4)
    ax.text(bar, 1.55, f" 95% null bar = {bar:.3f}", color="0.3", fontsize=8, va="center")
    ax.set_xlim(0, max(0.4, S4 * 1.25)); ax.set_xlabel("Rayleigh resultant")
    ax.set_title(f"C1 compass — {r['lake']}  (n={r['n']})  phase {r['mean_phase_deg']}° ({r['phase_config']})",
                 fontsize=10)
    for y, v in [(1, S2), (0, S4)]:
        ax.text(v + 0.005, y, f"{v:.3f}", va="center", fontsize=9)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)
    return os.path.basename(path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--receipt", required=True)
    ap.add_argument("--probe", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    r = json.load(open(args.receipt))
    os.makedirs(args.out, exist_ok=True)
    rid = r["run_id"]

    lake = os.path.join(args.probe, "lake", "sealed", "C1_lake.csv")
    df = pd.read_csv(lake) if os.path.isfile(lake) else None
    fig_name = make_figure(df, r, os.path.join(args.out, f"{rid}_fig.png")) if df is not None else "(no lake)"

    below = r["S2_rayleigh_doubled"] <= r["null_S_95"]
    md = f"""# C1 Vector Compass — Run Report
**Run:** `{rid}`  ·  **Lake:** `{r['lake']}`  ·  **Generated:** {datetime.now(timezone.utc).date()}
**Sealed root digest (DOI value):** `{r.get('lake_sealed_root_digest')}`
**Config MD5:** `{r.get('config_md5','')[:12]}`

![figure]({fig_name})

## Result
| quantity | value | reading |
|---|---|---|
| n (pulsars) | {r['n']} | |
| S₂ (2-fold, the alignment test) | {r['S2_rayleigh_doubled']:.6f} | {'**below** 95% bar → NULL on alignment' if below else 'above bar'} |
| S₄ (4-fold, OPM-invariant) | {r['S4_opm_fourfold']:.6f} | sense-blind — 90°-periodic only, **not** alignment |
| 95% null bar | {r['null_S_95']:.6f} | (99%: {r['null_S_99']:.6f}) |
| mean phase | {r['mean_phase_deg']}° | → {r['phase_config']} |
| p (empirical) | {r['p_empirical']:.4f} | (analytic {r['p_analytic']:.4f}) |

**Verdict:** {r['verdict']}
**Control status:** {r.get('control_status','—')}

## Reproduce
```
python engine_vectorcompass/run_pipeline_vectorcompass.py \\
  --probe lakes_vectorcompass/{r['lake']} --config configs_vectorcompass/c1_pulsar.json \\
  --runs runs --regression configs_vectorcompass/c1_regression.json
```

---
## — VISUAL SUITE (Vera) —
*This report is the template. Suggested richer visuals to add here:*
- On-sky quiver: each pulsar's spin-axis PA vs proper-motion PA (the raw angles behind Δθ).
- The (S₂, S₄) fingerprint plane with the synthetic ALIGNED / PERP / MIX / ISOTROPIC fixtures
  (see `checks/c1_control_demo.py`) — shows C1 landing on the MIX, not clean alignment.
- The pre-registered power-table curve (detectable alignment fraction vs n) with C1's n marked.
- Per-table split (Noutsos Table 1 vs 2) and the OPM-unambiguous-subset path (AM-COMPASS-03).

*Honest framing to preserve in any visual:* S₄ firing is OPM-axis structure, never a demonstration
of alignment; the positive control remains OUTSTANDING (AM-COMPASS-02 Rev 2).
"""
    out_md = os.path.join(args.out, f"{rid}_report.md")
    open(out_md, "w", encoding="utf-8").write(md)
    print(f"REPORT written: {out_md}")
    print(f"  figure: {fig_name}")


if __name__ == "__main__":
    main()
