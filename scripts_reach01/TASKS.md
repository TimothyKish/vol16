### Task 1 — Lean Ruler (a): `lean/KishLattice/Reach01/SpacingRatio.lean`
- Replace all 4 `sorry`s with complete Lean 4 proofs. Do not change signatures.
- Hint: `le_total s₁ s₂` splits `min`/`max`; `mul_min_of_nonneg` / `mul_max_of_nonneg` handle scale invariance.
- Verify: `cd lean && lake build KishLattice.Reach01.SpacingRatio` exits 0.

### Task 2 — Lean Ruler (b): `lean/KishLattice/Reach01/PoissonExpectation.lean`
- Replace both `sorry`s using `intervalIntegral.integral_eq_sub_of_hasDerivAt` with antiderivatives:
  - `F₀(r) = -2 / (1 + r)` for normalization (`= 1`)
  - `F₁(r) = 2 * Real.log (1 + r) + 2 / (1 + r)` for expectation (`= 2 * Real.log 2 - 1`)
- Verify: `cd lean && lake build KishLattice.Reach01.PoissonExpectation` exits 0.

### Task 3 — Python `r_n` Engine, Correspondence Tests, & Two-Anchor Calibration
- Build:
  1. `engine_reach01/spacing_ratio.py`:
     - `spacing_ratios(x)` (strictly increasing finite 1D numpy array; abort on unsorted / non-positive spacings / NaN).
     - `bootstrap_mean_r(x, n_boot=2000, seed=42)` returning `mean_r`, `se_boot`, `n_levels`, `n_ratios`.
     - `ks_test_ensembles(r)` comparing empirical `P(r)` CDF against Atas+2013 analytic Poisson CDF `F_P(r) = 2r / (1 + r)` and Wigner-surmise GOE CDF via `scipy.stats.kstest`.
  2. `tests_reach01/test_reach01_correspondence.py`:
     - `pytest` + `hypothesis` (or 500 seeded random trials if `hypothesis` is absent) verifying `spacing_ratios(c*x + b) == spacing_ratios(x)` within `1e-12`, all `r_n in (0, 1]`, and order-reversal symmetry.
  3. `engine_reach01/calibrate_anchors.py`:
     - Reads `configs_reach01/mirror_a_cal.json` (zero hard-coded thresholds).
     - Anchor 1: loads `lakes_reach01/controls/anchor1_nuclear_goe/Er166_swave_half_plus.csv`, asserts pure `J=0.5` & `parity=+` (aborts if mixed/missing), scores `<r>`, bootstrap SE, and KS tests; checks pass criteria against GOE (`0.5307`).
     - Anchor 2: loads `lakes/inputs_promoted/frb_chime_promoted.jsonl`, excludes non-empty `_raw_payload.repeater_name`, extracts & sorts `_raw_payload.mjd_400`, scores `<r>`, bootstrap SE, and KS tests; checks pass criteria against Poisson (`2*ln(2) - 1 = 0.3863`).
     - Writes `receipts_reach01/mirror_a_calibration_receipt.json` with SHA-256 hashes of both inputs + config and overall `status: "BLESSED"` iff both anchors PASS.
- Verify: `powershell -File scripts_reach01\verify_reach01.ps1` exits 0.