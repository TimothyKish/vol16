# P1 Vector Pull — Run Report
**Run:** `P1_CEPHEID_POSITIVE_CONTROL`  ·  **Lake:** `P1_Gaia_Cepheids`  ·  **Generated:** 2026-11-22
**Sealed root digest (DOI value):** `6a96723c6553264bd7ae29e26e0c263ed166acb2148004f266108c4baf05f048`
**Config MD5:** `88f8b449de20`
> Reconciliation artifact (reproduces the Nov-15 pull); the real-data pull is a Vol 16 target.

![figure](P1_CEPHEID_POSITIVE_CONTROL_fig.png)

## Result
| gate | value | reading |
|---|---|---|
| n | 327 | |
| B1 leakage (max 4-arm CV R²) | 0.440500 | PASS — not a tautology (linear_native=0.4405  trees_native=0.3764) |
| Check-B self-test (ingredients) | 1.0 | abs_mag_G is definitional in [G, plx, A_G] → gate would fire if leaked |
| Leavitt slope | -2.4062 | t = -15.6 |
| Leavitt R² | 0.4266 | |
| scramble null p | 0.000000 | (null max 0.0286) → law dies under permutation |
| recovery bar R² ≥ 0.5 | NOT met | |

**Verdict:** INSTRUMENT VALIDATED; recovery bar R^2>=0.5 NOT met (observable-limited)

## Reproduce
```
# (Vol 16) python lakes_vectorpull/P1_Gaia_Cepheids/scripts/build_lake.py  → validate → promote → seal
python engine_vectorpull/run_pipeline_vectorpull.py \
  --probe lakes_vectorpull/P1_Gaia_Cepheids --config configs_vectorpull/p1_cepheids.json \
  --runs runs --regression configs_vectorpull/p1_regression.json
```

---
## — VISUAL SUITE (Vera) —
*This report is the template. Suggested richer visuals to add here:*
- Residuals vs log₁₀P (should be structureless scatter around 0 — the pull with no lattice law).
- B1 four-arm bar chart ({linear,trees} × {native,log}) with the 0.99 kill line.
- Scramble-null histogram with the observed R² marked (why p = 0.000).
- Extinction (A_G) diagnostic: residual vs ag_gspphot — the observable that limits the recovery bar.

*Honest framing to preserve:* instrument validated; the R²≥0.50 recovery bar is observable-limited on ag_gspphot (AM-LAKE-03), P1b (Wesenheit) is the clean path.
