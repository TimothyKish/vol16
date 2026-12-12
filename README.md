# Holographic Resonance: The Geometry of a Quantized Universe

### KishLattice Geometric Harmonic Spectroscopy — Volume 16: *The Reach*

**KishLattice 16π Initiative LLC** · Timothy John Kish, Founder
Volume 16: https://doi.org/10.5281/zenodo.25135463
· Claim Ledger (bundled): https://doi.org/10.5281/zenodo.24655786 · Volume 15: https://doi.org/10.5281/zenodo.24657597 · Volume 14: https://doi.org/10.5281/zenodo.23489415 · Volume 13: https://doi.org/10.5281/zenodo.22851850 · [kishlattice.com](https://www.kishlattice.com)

> **This repository bundles Volume 16 with the sealed KishLattice Claim Ledger** — the double-entry audit of the entire corpus. Both are independently citable on Zenodo (DOIs above).

---

## What Volume 16 is

**Volume 15 built two vector instruments and proved four of their statistics in Lean. Volume 16 points them outward.** It stages the first *real-data* run of the Vector Pull behind a sealed pre-registration, opens two new reaches with their controls pre-registered, states for the first time the picture that has guided the programme since Volume 1, and begins a slow pass back over the corpus to formalize its past claims.

This is a *reach* volume, and it keeps the programme's discipline exactly where Volume 15 left it. **It claims no physical result about the lattice.** It arms a run and does not fire it; it pre-registers two tests and reports only their controls; it adds one new cryptographic guarantee to the pull engine and two new machine-checked rulers to the Lean layer.

> **The character of this volume, stated plainly:** every headline is either *staged* (frozen, awaiting its sealed run), *in calibration* (controls scoring, target untouched), or *pre-registered* (filed in advance of any data). Where a run has not returned, the volume says so — that is the honest state, not a placeholder. 16/π is not a target here; it is one entry in a neutral basket of constants, privileged by nothing.

Four parts:

- **Part I — The Vector Pull on Real Data.** The Volume 15 engine, now gated and armed for its real SPARC/RAR run, with its four sealed gate numbers fixed and a new **Weights Ledger** freeze-proof. The discriminating run is reserved behind the DOI.
- **Part II — Reach-01: Alpöge / Mirror A — Spectral Rigidity.** A new engine borrowing a number-theory statistic (the consecutive spacing ratio) to ask which random-matrix regime a physical spectrum matches. Lean rulers proved; GOE anchor passed; Poisson anchor re-posed.
- **Part III — Reach-02: The Compass Rescue — IBEX/IMAP Directional.** A pre-registration that demands the directional Compass recover a *known* real sky anisotropy (the IBEX ribbon) before any null it returns is trusted.
- **Part IV — The Ledger Docket.** A new standing leg: a Lean pass over the 126 claims in the Claim Ledger, formalizing the ruler-class receipts and marking the rest engine-only or firewalled.

And, up front, **The Frame** — the programme's organizing hypothesis stated as a hypothesis: reality is a bounded container whose boundary is harmonic, and the universe is *lazy* (one rule-set at every scale, no loading screen between them). The frame motivates the reaches; the engine decides what is true.

---

## Part I — The Vector Pull on Real Data

The pull engine models the **residual** against a deliberately *broken* baseline (the RAR/MOND interpolating law) on galaxy rotation curves (the **SPARC** database), and asks whether that residual carries structure a free symbolic search can recover and the null stack cannot kill. The engine and its five survival rules are carried from Volume 15 unchanged; Volume 16 fixes the numbers and arms the run.

**The four sealed gate numbers** (measured on the held-out split, re-derived and referee-checked):

| quantity | value | meaning |
|---|---|---|
| held-out SPARC test fold `n_test` | **47** | 102 train / 47 test, deterministic SHA-256 split of 149 quality-cut galaxies |
| variance ceiling `(σ_int/σ_total)²` | **0.1153** | the most any model can explain (Arm B, full M/L error budget) |
| BIC bar, k=1 | **0.0787** | `1 − n^(−k/n)` at n=47 — a 1-constant law must clear this |
| BIC bar, k=2 | **0.1511** | exceeds the ceiling — a 2-constant law is pre-declared unresolvable on this n |

**The gates, all armed:** the resolution criterion (ceiling > BIC bar, measured before any data is spent); the **B1 leakage audit** (galaxy-grouped CV of allowed features → `g_obs`, DEAD if R² > 0.99) with the **Check-B self-test** that proves the gate fires on a planted tautology; the **Υ\* / distance / inclination systematics sweep**; the **full-capacity scramble null** (the identical symbolic search on shuffled data); **PySR symbolic collapse** scored once on the held-out fold; and the **THINGS / LITTLE THINGS** out-of-sample transfer test.

**New in Volume 16 — the Weights Ledger.** The engine now dumps the model's native serialized state twice, pre-freeze and post-freeze, and verifies `H_pre == H_post` (SHA-256). A mismatch raises `FreezeProofError` and voids the run — the cryptographic form of "no finger on the scale." It also writes shared-bin before/after residual histograms so the model is as legible as the data.

**Status: staged and gated.** `pull_engine.assert_sealed_or_refuse` blocks the real SPARC discriminating run until every `run_gate` flag passes, the last of which is `doi_sealed`. Volume 16 reports the pre-seal controls and gates only; the verdict is filed when the engine executes once behind the minted DOI. **Honest expectation: null or resolution-floor** — the baryonic baseline already absorbs most of the RAR, and the Gate-2 sweep already finds no law against the obvious predictors at the preferred Υ\*.

---

## Part II — Reach-01: Alpöge / Mirror A — Spectral Rigidity

Given an ordered physical spectrum, the consecutive spacing ratio `r_n = min(s_n,s_{n-1}) / max(s_n,s_{n-1})` is a scale-free statistic that needs no unfolding and discriminates the random-matrix ensembles cleanly: Poisson ⟨r⟩ = 2ln2−1 ≈ 0.3863, GOE ≈ 0.5307, GUE ≈ 0.5996. Cross-checked by a Kolmogorov–Smirnov test of the full P(r) and by the second-order ratio r⁽²⁾.

**Two anchors, both required:**

- **GOE anchor (real nuclear levels) — PASSED.** On 167 ¹⁶⁶Er pure Jπ=1/2⁺ s-wave resonances: ⟨r⟩ = 0.5426 ± 0.019 (KS consistent with GOE, p=0.11; Poisson rejected, p=10⁻¹³).
- **Poisson anchor — re-posed.** The first Poisson anchor (non-repeating CHIME/FRB arrival times) returned ⟨r⟩ = 0.3411 — a confirmed *clustering* signal, not Poisson, from a catalogue sub-burst schema plus transit-survey duty-cycle non-stationarity. Recorded `NOT_BLESSED`; no threshold relaxed. The control was replaced, not the criterion: a **synthetic homogeneous-Poisson** draw (the un-gameable hard gate) and a **superposed pure-Jπ nuclear** companion (Rosenzweig–Porter / Berry–Tabor). CHIME is retained as an exploratory clustering diagnostic.

**The Lean rulers — PROVED.** `SpacingRatio.lean` (scale-invariance of r_n) and `PoissonExpectation.lean` (the 2ln2−1 expectation) build clean — no `sorry` / `admit` / `axiom`; 1,506 correspondence tests green.

**4-gate verify (`verify_reach01.ps1`):** GATE A anti-cheat (no sorry/admit/axiom) ✅ · GATE B Lean kernel build ✅ · GATE C pytest correspondence (1,506) ✅ · GATE D two-anchor calibration ❌ `NOT_BLESSED` (1/2) — **expected and honest** until the re-posed Poisson controls are scored. Mirror A is blessed only when all four are green. Mirror B (Diophantine / KAM) deferred; Mirror C (Ruelle transfer operators) sequenced behind A.

---

## Part III — Reach-02: The Compass Rescue — IBEX/IMAP Directional

The directional Compass (built and calibrated on synthetic skies in Volume 15) is pre-registered here for a **rescue**: before any lattice-directional null it returns is trusted, it must recover a *known, real* sky anisotropy — the **IBEX ribbon**, ordered by the local interstellar magnetic field (B·r ≈ 0). The run is **scope-locked** to that instrument test; the 24-cell lattice-alignment question stays parked behind the control.

**Status: pre-registration only.** No Reach-02 run has executed; the IBEX DR18 / IMAP first-light ENA maps are promoted and scored when public data is in hand. The Compass engine itself carries forward from Volume 15 (`engine_vectorcompass/`); this volume adds only the ribbon-control pre-registration.

---

## The Machine-Checked Ruler — Formal Verification in Lean 4

A dedicated layer checks the *mathematics of the statistics* in **Lean 4** (with **mathlib**). Six theorems now compile green, each a property of a measuring instrument — never a statement about 16/π.

| # | theorem | what it does |
|---|---|---|
| 1 | `S₂/S₄` axial cancellation | proves `S₄` is OPM sense-blind — *limits* the compass |
| 2 | permutation inertness | the reported statistic is order-blind; backs the scramble |
| 3 | global-phase invariance | rotation (compass) / scale `x→c·x` (pull), one proof, both engines |
| 4 | `N·ln(k)/C` degeneracy (capstone) | the data cannot, by itself, derive the central constant |
| 5 | `SpacingRatio` scale-invariance | r_n is invariant under monotone rescaling — the Reach-01 ruler |
| 6 | `PoissonExpectation` | the Poisson spacing-ratio mean is 2ln2−1 |

> **The firewall, explicit:** *Lean proves the ruler, never the universe.* A green build certifies the statistics behave as claimed **as mathematics**; it is not evidence for the lattice or for 16/π. The Python↔Lean correspondence is asserted by **human audit**, not machine-extracted — a separate, longer test still ahead. `verify_lean.sh` is a gate: a theorem that stops compiling is a failed gate, run before any seal.

---

## Part IV — The Ledger Docket (bundled)

This repository ships the sealed **KishLattice Claim Ledger** — the double-entry audit of the corpus, 126 claims across Volumes 1–14 and the sister papers, one per row, each typed (definition / derivation / analogy / coincidence / empirical / method / …) and given a lifecycle status, reviewed blind across model families. Volume 16 opens a standing leg over it: the **Ledger Docket**, a Lean pass that formalizes the *ruler-class* receipts (definition / derivation / method) and marks the rest engine-only (coincidence / empirical) or firewalled (analogy / narrative). It is seeded by Volume 14's Appendix-B pre-registration (targets VL-1..VL-7). The concept DOI above always resolves to the latest sealed edition.

---

## Repository Contents

```
engine_vectorpull/           Vector Pull Engine (residual vs a broken RAR baseline)
  run_pipeline_vectorpull.py      verify-seal -> vectorize -> leakage gate -> engine -> nulls -> receipt (P1 Leavitt control path)
  pull_engine.py                  real SPARC/RAR pull is GATED (run_gate flags; blocks until doi_sealed)
  residual.py , resolution_gate.py , leakage_gate.py , leakage_audit.py
  nulls.py                        full-capacity scramble + synthetic nulls
  symbolic_collapse.py            gplearn (local shake-out) / PySR (scored); maxsize-enforced; Weights-Ledger wired in
  systematics_sweep.py            Υ* / distance / inclination sweep
  weights_ledger.py               pre/post-freeze state dump + H_pre==H_post freeze proof + residual histograms
  config_loader.py , strict_io.py , receipts.py , checksum.py , sidecar_vectorpull.py , generate_figures.py , generate_report.py

scripts_vectorpull/
  run_sparc_resolution_gate.py    Gate 1: resolution criterion C1 + B1 leakage (train-only, n=47)
  run_sparc_gate2_sweep_design.py Gate 2: Υ* + distance + inclination sweep design (train-only)
  test_weights_ledger.py          clean pass + tamper-fail fixture for the freeze proof

configs_vectorpull/             gates.json (universal) + gates/p2_sparc.json (per-lake, n=47) + pull_sparc.json + p1_*.json + regression pins
lakes_vectorpull/               P1_Synthetic_Leavitt, P1_Gaia_Cepheids, P1b_Gaia_Cepheids_Wesenheit, P2_SPARC — lake/{raw,promoted,sealed}
runs/ , reports_vectorpull/      run receipts + sidecars; plugin report stages

engine_reach01/              Reach-01 / Mirror A (spectral rigidity)
  spacing_ratio.py                r_n, bootstrap_mean_r, ks_test_ensembles, poisson_cdf, goe_cdf
  calibrate_anchors.py            config-driven two-anchor calibrator + receipt writer
scripts_reach01/verify_reach01.ps1   GATE A anti-cheat · B lake build · C pytest · D calibration
tests_reach01/test_reach01_correspondence.py   500-trial seeded correspondence + negative tests
configs_reach01/mirror_a_cal.json    reference values, bootstrap, anchor thresholds, receipt path
lakes_reach01/controls/         anchor1_nuclear_goe/ (+PROVENANCE) and the re-posed Poisson controls
receipts_reach01/               mirror_a_calibration_receipt.json

lean/                        Formal-verification module — Lean 4 + mathlib
  KishLattice/Axial.lean , Permutation.lean , ScaleInvariance.lean , Degeneracy.lean   Tier-1 #1–#4
  KishLattice/Reach01/SpacingRatio.lean , PoissonExpectation.lean                      Reach-01 rulers #5–#6
  lakefile.toml , lean-toolchain , verify_lean.sh

engine_vectorcompass/        Directional Compass — carried forward from Vol 15 (Reach-02 ribbon control pre-registered)

KishLattice_Claim_Ledger_2026-10-30_sealed.pdf    the bundled sealed Claim Ledger
```

The 1D and 2D engines from Volumes 12–14 are carried forward unchanged.

---

## Reproducing a Run

Every run is reproducible on standard hardware using open public data. Every engine **aborts rather than substituting a value** when a required field is absent; the **scramble null cannot be switched off**; and a sealed lake is **verified byte-for-byte** before the engine will compute.

```bash
# --- Vector Pull (Part I) ---

# Synthetic Leavitt first light (Tier-2 pin)
python engine_vectorpull/run_pipeline_vectorpull.py \
  --probe lakes_vectorpull/P1_Synthetic_Leavitt \
  --config configs_vectorpull/p1_synthetic.json \
  --runs runs --regression configs_vectorpull/p1_synthetic_regression.json --no-report

# Real-Cepheid control — Gate 3 (Wesenheit); recovers Leavitt's Law from real Gaia DR3
python engine_vectorpull/run_pipeline_vectorpull.py \
  --probe lakes_vectorpull/P1b_Gaia_Cepheids_Wesenheit \
  --config configs_vectorpull/p1b_cepheids_wesenheit.json --runs runs --no-report

# P2_SPARC Gate 1 (resolution criterion C1 + B1 leakage, train-only, n=47)
python scripts_vectorpull/run_sparc_resolution_gate.py

# P2_SPARC Gate 2 (Υ* + distance + inclination sweep design, train-only)
python scripts_vectorpull/run_sparc_gate2_sweep_design.py

# Weights Ledger — clean pass (H_pre==H_post) + tamper-fail fixture
python scripts_vectorpull/test_weights_ledger.py

# DOI seal wall — the real SPARC run MUST stay blocked until doi_sealed
python -c "import sys; sys.path.insert(0,'engine_vectorpull'); \
from config_loader import Config; from pull_engine import assert_sealed_or_refuse; \
assert_sealed_or_refuse(Config.load('configs_vectorpull/pull_sparc.json'))"

# --- Reach-01 / Mirror A (Part II) — the 4-gate verify (A/B/C green; D NOT_BLESSED until Poisson re-pose) ---
powershell -ExecutionPolicy Bypass -File scripts_reach01/verify_reach01.ps1

# --- Formal verification — compile the Lean rulers (the ruler's gate) ---
cd lean && lake exe cache get && lake build        # or: ./verify_lean.sh
```

---

## Standing Pre-Registrations

A theory is only as robust as its capacity to be falsified. Volume 16 carries, each filed before the work it governs:

- **The Vector Pull (the Sheet Music Protocol).** SPARC arena; residual against the RAR baseline; leave-galaxies-out; the informational leakage-audit gate; full-capacity nulls; the resolution criterion (ceiling 0.1153 > 1-constant BIC bar 0.0787 at n=47); PySR scored once; one frozen law, one lake, one shot — real pull reserved behind the minted DOI. Falsification: a free fit that fails the BIC bar, dies under the scramble, or fails to transfer is a clean null, pre-accepted.
- **Reach-01 (Mirror A).** Scale-free r_n with P(r) KS and r⁽²⁾ cross-checks; fixed ensemble reference values; two required Poisson controls (synthetic hard gate + superposed-nuclear companion) and the GOE nuclear anchor, all scored before any target; Lean rulers under the "ruler not universe" firewall. Falsification: fail either anchor, or targets land at Poisson within the MC band, and the reach returns a null regime verdict.
- **Reach-02 (the Compass Rescue).** IBEX ribbon as a required real-anisotropy positive control, scope-locked; isotropic / rotation / scramble nulls with the exposure map modelled before scoring. Falsification: if the Compass cannot recover the ribbon, the directional engine is declared not-yet-trustworthy and the lattice question stays parked.
- **The Ledger Docket.** Ruler-class receipts (definition / derivation / method) formalized in Lean given their postulates; coincidence / empirical receipts left to the engine; narrative / analogy firewalled. Seeded by the Vol 14 Appendix-B targets VL-1..VL-7.

---

> *We make engines here, and we eat lakes of data. Volume 15 built the rulers and proved them straight; Volume 16 points them outward, with the real lakes still sealed until each test is fully armed.*
