# P1 Vector Pull — Run Report (SYNTHETIC)
**Run:** `P1_SYNTHETIC_LEAVITT_CONTROL`  ·  **Lake:** `P1_Synthetic_Leavitt`  ·  **Generated:** 2026-11-22
**Sealed root digest (DOI value):** `b74f22b2afb51c1abe796230209fe98a1ad30f29af26c375b08ad084d00cba8a`
**Config MD5:** `48e01f613694`
> SYNTHETIC instrument control — Vol 15 pull first light. The real-data pull is pre-registered for Vol 16.

![figure](P1_SYNTHETIC_LEAVITT_CONTROL_fig.png)

## Result
| gate | value | reading |
|---|---|---|
| n | 400 | |
| B1 leakage (max 4-arm CV R²) | 0.932900 | PASS — not a tautology (linear_native=0.9329  trees_native=0.9227) |
| Check-B self-test (ingredients) | 1.0 | abs_mag_G is definitional in [G, plx, A_G] → gate would fire if leaked |
| Leavitt slope | -2.3838 | t = -74.9 |
| Leavitt R² | 0.9338 | |
| scramble null p | 0.000000 | (null max 0.0307) → law dies under permutation |
| recovery bar R² ≥ 0.5 | MET | |

**Verdict:** INSTRUMENT VALIDATED; recovery bar R^2>=0.5 MET

## Reproduce
```
python checks/make_synthetic_leavitt.py
python engine_vectorpull/run_pipeline_vectorpull.py \
  --probe lakes_vectorpull/P1_Synthetic_Leavitt --config configs_vectorpull/p1_synthetic.json \
  --runs runs --regression configs_vectorpull/p1_synthetic_regression.json
```

---
## — VISUAL SUITE (Vera) —
*This report is the template. Suggested richer visuals to add here:*
- Residuals vs log₁₀P (should be structureless scatter around 0 — the pull with no lattice law).
- B1 four-arm bar chart ({linear,trees} × {native,log}) with the 0.99 kill line.
- Scramble-null histogram with the observed R² marked (why p = 0.000).
- Injected-vs-recovered slope callout (injected −2.43 → recovered -2.3838).

*Honest framing to preserve:* the instrument recovers a KNOWN law on synthetic data; no real-data claim is made in Vol 15.
