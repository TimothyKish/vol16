# C1 Vector Compass — Run Report
**Run:** `C1_PULSAR_POSITIVE_CONTROL`  ·  **Lake:** `C1_Pulsar_Spin_Velocity`  ·  **Generated:** 2026-11-22
**Sealed root digest (DOI value):** `dd2844945f01edfd35bcb0ec8ab63967f78213a56289730f5593cb4c9aac98ae`
**Config MD5:** `537ca95f4acd`

![figure](C1_PULSAR_POSITIVE_CONTROL_fig.png)

## Result
| quantity | value | reading |
|---|---|---|
| n (pulsars) | 54 | |
| S₂ (2-fold, the alignment test) | 0.169116 | **below** 95% bar → NULL on alignment |
| S₄ (4-fold, OPM-invariant) | 0.286795 | sense-blind — 90°-periodic only, **not** alignment |
| 95% null bar | 0.234944 | (99%: 0.289278) |
| mean phase | 68.4° | → perpendicular |
| p (empirical) | 0.2149 | (analytic 0.2134) |

**Verdict:** NULL on 2-fold alignment (resolution-limited; not falsified). S4 fired but is sense-blind.
**Control status:** OUTSTANDING — not blessed (AM-COMPASS-02 Rev 2)

## Reproduce
```
python engine_vectorcompass/run_pipeline_vectorcompass.py \
  --probe lakes_vectorcompass/C1_Pulsar_Spin_Velocity --config configs_vectorcompass/c1_pulsar.json \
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
