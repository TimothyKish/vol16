#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""
engine_vectorpull/generate_report.py  --  the REPORT stage (pull).

Reads a run receipt (runs/<run_id>.receipt.json) + the sealed lake and emits a markdown report +
a Leavitt figure into the reports dir. Sovereign: numbers come from the receipt; the lake is read
only to draw. Template for Vera's visual suite.

    python generate_report.py --receipt ../runs/P1_SYNTHETIC_LEAVITT_CONTROL.receipt.json \
        --probe ../lakes_vectorpull/P1_Synthetic_Leavitt --out ../reports_vectorpull/output
"""
import argparse
import glob
import json
import os
from datetime import datetime, timezone

import numpy as np
import pandas as pd


def _sealed_csv(probe):
    for p in glob.glob(os.path.join(probe, "lake", "sealed", "*.csv")):
        return p
    return None


def make_figure(df, r, path):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception as e:
        return f"(figure skipped: {type(e).__name__})"
    x, y = df["log10_P"].to_numpy(float), df["abs_mag_G"].to_numpy(float)
    slope, intercept = r["leavitt_slope"], r.get("leavitt_intercept")
    if intercept is None:  # receipt may omit intercept; recover for the line only
        intercept = float(np.mean(y) - slope * np.mean(x))
    fig, ax = plt.subplots(figsize=(6.4, 4.6), dpi=200)
    ax.scatter(x, y, s=12, c="#1565c0", alpha=0.6, zorder=2, label=f"n={r['n']}")
    xs = np.array([x.min(), x.max()])
    ax.plot(xs, slope * xs + intercept, c="#aa2d0a", lw=2, zorder=3,
            label=f"OLS: M = {slope:.3f}·log₁₀P + {intercept:.2f}")
    ax.invert_yaxis()  # brighter (more negative) up — Leavitt convention
    ax.set_xlabel("log₁₀(Period / days)"); ax.set_ylabel("absolute G magnitude")
    ax.set_title(f"Leavitt relation — {r['lake']}  (R²={r['leavitt_r2']:.3f}, t={r['leavitt_t_slope']:.1f})",
                 fontsize=10)
    ax.legend(fontsize=8, loc="upper right"); fig.tight_layout(); fig.savefig(path); plt.close(fig)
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
    csv = _sealed_csv(args.probe)
    df = pd.read_csv(csv) if csv else None
    fig_name = make_figure(df, r, os.path.join(args.out, f"{rid}_fig.png")) if df is not None else "(no lake)"

    arms = "  ".join(f"{k}={v}" for k, v in r.get("B1_arms", {}).items())
    synthetic = "Synthetic" in r["lake"]
    md = f"""# P1 Vector Pull — Run Report{' (SYNTHETIC)' if synthetic else ''}
**Run:** `{rid}`  ·  **Lake:** `{r['lake']}`  ·  **Generated:** {datetime.now(timezone.utc).date()}
**Sealed root digest (DOI value):** `{r.get('lake_sealed_root_digest')}`
**Config MD5:** `{r.get('config_md5','')[:12]}`
{'> SYNTHETIC instrument control — Vol 15 pull first light. The real-data pull is pre-registered for Vol 16.' if synthetic else '> Reconciliation artifact (reproduces the Nov-15 pull); the real-data pull is a Vol 16 target.'}

![figure]({fig_name})

## Result
| gate | value | reading |
|---|---|---|
| n | {r['n']} | |
| B1 leakage (max 4-arm CV R²) | {r['B1_max_cv_r2']:.6f} | {'PASS — not a tautology' if r['B1_max_cv_r2'] < 0.99 else 'DEAD'} ({arms}) |
| Check-B self-test (ingredients) | {r.get('selftest_ingredients_cv_r2')} | abs_mag_G is definitional in [G, plx, A_G] → gate would fire if leaked |
| Leavitt slope | {r['leavitt_slope']:.4f} | t = {r['leavitt_t_slope']:.1f} |
| Leavitt R² | {r['leavitt_r2']:.4f} | |
| scramble null p | {r['scramble_p']:.6f} | (null max {r.get('scramble_null_max')}) → law dies under permutation |
| recovery bar R² ≥ {r['recovery_r2_min']} | {'MET' if r['recovery_met'] else 'NOT met'} | |

**Verdict:** {r['verdict']}

## Reproduce
```
{'python checks/make_synthetic_leavitt.py' if synthetic else '# (Vol 16) python lakes_vectorpull/'+r['lake']+'/scripts/build_lake.py  → validate → promote → seal'}
python engine_vectorpull/run_pipeline_vectorpull.py \\
  --probe lakes_vectorpull/{r['lake']} --config configs_vectorpull/{'p1_synthetic.json' if synthetic else 'p1_cepheids.json'} \\
  --runs runs --regression configs_vectorpull/{'p1_synthetic_regression.json' if synthetic else 'p1_regression.json'}
```

---
## — VISUAL SUITE (Vera) —
*This report is the template. Suggested richer visuals to add here:*
- Residuals vs log₁₀P (should be structureless scatter around 0 — the pull with no lattice law).
- B1 four-arm bar chart ({{linear,trees}} × {{native,log}}) with the 0.99 kill line.
- Scramble-null histogram with the observed R² marked (why p = {r['scramble_p']:.3f}).
{'- Injected-vs-recovered slope callout (injected −2.43 → recovered %.4f).' % r['leavitt_slope'] if synthetic else '- Extinction (A_G) diagnostic: residual vs ag_gspphot — the observable that limits the recovery bar.'}

*Honest framing to preserve:* {'the instrument recovers a KNOWN law on synthetic data; no real-data claim is made in Vol 15.' if synthetic else 'instrument validated; the R²≥0.50 recovery bar is observable-limited on ag_gspphot (AM-LAKE-03), P1b (Wesenheit) is the clean path.'}
"""
    out_md = os.path.join(args.out, f"{rid}_report.md")
    open(out_md, "w", encoding="utf-8").write(md)
    print(f"REPORT written: {out_md}")
    print(f"  figure: {fig_name}")


if __name__ == "__main__":
    main()
