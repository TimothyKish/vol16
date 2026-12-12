# KishLattice Vector & Reach Pipeline — Architecture and Current Status (Vol 15 → Vol 16)

This document tracks the restructured multi-engine layout introduced in **Volume 15** and expanded in
**Volume 16**. Every track follows the same two-layer house dialect: an isolated, SHA-256-sealed
**lake layer** (`build → validate → promote → seal`) feeding a config-driven **engine layer**
(`verify seal → gates → run → receipt → report`), backed by kernel-checked **Lean 4 rulers**
(*Lean proves the ruler, never the universe*).

---

## Repository Layout (Current — Vol 16)

```text
vol16/
├── configs_vectorcompass/          # C1 pulsar config + regression pin + nulls.json
├── engine_vectorcompass/           # Directional Compass (axial_alignment, vector_engine, sidecar)
├── lakes_vectorcompass/            # C1_Pulsar_Spin_Velocity (sealed)
│
├── configs_vectorpull/             # Pull configs + per-lake gates/
│   ├── gates.json                  # Universal engine gate defaults (never overwritten per lake)
│   ├── gates/p2_sparc.json         # Per-lake measured gates for P2_SPARC (n=47, Arm B)
│   ├── p1_synthetic.json           # + p1_synthetic_regression.json
│   ├── p1_cepheids.json            # + p1_regression.json (reconciliation pin)
│   ├── p1b_cepheids_wesenheit.json # Gate 3 real-data control (PASSED)
│   └── pull_sparc.json             # P2_SPARC production config (4/5 gates true; doi_sealed: false)
├── engine_vectorpull/              # Pull Engine (run_pipeline, config_loader w/ SHA-256 & load_gates_for,
│                                   #   leakage_gate, resolution_gate, systematics_sweep,
│                                   #   symbolic_collapse, weights_ledger, pull_engine)
├── lakes_vectorpull/               # Staged sealed copies: P1_Synthetic_Leavitt, P1_Gaia_Cepheids,
│                                   #   P1b_Gaia_Cepheids_Wesenheit, P2_SPARC
├── scripts_vectorpull/             # Pre-seal gate runners + test_weights_ledger.py
├── P-Series/                       # Source lake builders for P1, P1b, P2_SPARC
│
├── configs_reach01/                # mirror_a_cal.json (+ gates/ for future Reach-01 targets)
├── engine_reach01/                 # spacing_ratio.py, calibrate_anchors.py
├── lakes_reach01/                  # controls/anchor1_nuclear_goe/ (166Er ENDF/B-VIII.1)
├── scripts_reach01/                # fetch_anchor1_endf.py, verify_reach01.ps1 (4-gate oracle)
├── tests_reach01/                  # test_reach01_correspondence.py (1,506 pytest trials)
├── receipts_reach01/               # mirror_a_calibration_receipt.json
│
├── lean/KishLattice/               # Kernel-verified Lean 4 rulers (zero sorry/admit/axiom)
│   ├── Axial.lean, Degeneracy.lean, Permutation.lean, ScaleInvariance.lean  (Vol 15)
│   ├── Reach01/SpacingRatio.lean, Reach01/PoissonExpectation.lean           (Vol 16)
│   ├── inkling_2_mini_opencode_step_by_step_guide.md
│   └── windows_11_keep_awake_no_reboot_lockdown.md
│
├── AGENTS.md, TASKS.md, opencode.json   # Local Inkling-2-Mini autonomous worker contract
├── checks/                              # Committed synthetic generators & control demos
└── runs/                                # Hash-stamped receipts, sidecars, & Weights Ledgers
```

---

## The Two Layers and Their Stages

**Lake layer** (per probe, in `scripts/`), order `build → validate → promote → seal`:
1. `build_lake.py` — raw ingest only → `lake/raw/` (untouched source payloads + `RAW_MANIFEST.json`).
2. `validate.py` — gates that can fail: `--on raw` checks pre-transform schema; `--on promoted` verifies required fields are finite/valid and derived columns recompute.
3. `promote.py` — `raw → promoted`: cuts, derivations, deterministic train/test splits, and `PROVENANCE.json`.
4. `seal.py` / `verify.py` — freezes `promoted → sealed` with `MANIFEST.sha256.json` + `SEAL.json` root digest.

**Engine layer** (`engine_<track>/`): refuses to run unless the sealed lake is byte-identical to its
SHA-256 root digest, loads hashed configs with zero silent defaults (SHA-256 everywhere via
`Config.hash()`), runs the pre-registered gates and nulls, and writes audited receipts + sidecars.

---

## Track 1 — Vector Compass (`*_vectorcompass`) & Reach-02

* **C1 (`C1_Pulsar_Spin_Velocity`) — Tier-2 GREEN:**
  `run_pipeline_vectorcompass.py --regression configs_vectorcompass/c1_regression.json` reproduces
  first light from the sealed lake:

  | Metric | Engine | First-light pin | Tol | Status |
  | :--- | :--- | :--- | :--- | :--- |
  | $n$ | 54 | 54 | 0 | PASS |
  | $S_2$ | 0.169116 | 0.169100 | $10^{-4}$ | PASS |
  | $S_4$ | 0.286795 | 0.286800 | $10^{-4}$ | PASS |

  Verdict reproduced: 2-fold NULL, phase $68.4^\circ$ (perpendicular), $p = 0.21$ — *alignment not
  recovered, resolution-limited, not falsified* (`AM-COMPASS-02 Rev 2`).
* **Reach-02 (Compass Rescue — Pre-Registered, Parked):** Real-data positive control using 14-year
  stacked **IBEX DR18** (and future **IMAP**) ENA sky maps to recover the known interstellar
  magnetic-field ribbon ($\mathbf{B} \cdot \mathbf{r} \approx 0$). Scope-locked as an instrument
  rescue; `C2`/`C3` 24-cell lattice-alignment tests remain parked until the ribbon control passes.

---

## Track 2 — Vector Pull (`*_vectorpull`): Ready for Vol 16 DOI Seal

All pre-seal engineering upgrades and empirical gates (`AM-VLM-01-R3`) are **GREEN** across a 7/7
end-to-end regression sweep. The 47 held-out SPARC test galaxies remain untouched behind
`doi_sealed: false` in `configs_vectorpull/pull_sparc.json`.

### Key Architecture Upgrades (Vol 16 Pre-Seal Polish)
* **Per-lake `gates/` override (`load_gates_for()`):** Splits universal defaults
  (`configs_vectorpull/gates.json`) from per-lake measured gates (`configs_vectorpull/gates/p2_sparc.json`)
  so adding new lakes never overwrites shared gate files.
* **SHA-256 Everywhere:** `Config.hash()` upgraded from MD5 to SHA-256; all Gate 1/2 receipts stamp
  `pull_config_sha256` and `gates_config_sha256`.
* **Weights Ledger (`engine_vectorpull/weights_ledger.py`):** Serializes model state pre-freeze and
  post-freeze, enforces cryptographic `H_pre == H_post` (`FreezeProofError` verified on tamper
  fixture via `scripts_vectorpull/test_weights_ledger.py`), and dumps shared-bin before/after
  residual histograms.
* **`gplearn` vs. `PySR` Separation:** `symbolic_collapse.py` actively enforces `length_ <= maxsize`
  on local `gplearn` shake-outs (`backend: gplearn_local_shakeout`), kept distinct from the scored
  `PySR` production run (`maxsize <= 12`, nonlinear constant optimization).

### Verified Pull Controls & Pre-Seal Gates

| Target / Gate | Sample & Seal (SHA-256 prefix) | Key Verified Metrics | Status |
| :--- | :--- | :--- | :--- |
| **P1 Synthetic Leavitt** *(Vol 15 Tier-2 pin)* | $n = 400$ (seed 42) | Slope $-2.3838$ (inj. $-2.43$), $R^2 = 0.9338$, B1 $= 0.9329$, self-test $= 1.0$, scramble $p = 0.0$ | **GREEN** |
| **P1 Gaia Cepheids** *(reconciliation pin)* | $n = 327$ (`ag_gspphot`-limited) | Slope $-2.4062$, $R^2 = 0.4266$, B1 $= 0.4405$, self-test $= 1.0$, scramble $p = 0.0$ (exact 6 dp match) | **GREEN** |
| **P1b Gaia Wesenheit** *(Gate 3 — real control)* | $n = 577$ `DCEP` `FUNDAMENTAL`, seal `5aa9c0e9...` | Slope $-3.3533$ ($t = -37.22$), **$R^2 = 0.7067 \ge 0.50$**, B1 $= 0.7238$, self-test $= 1.0$, scramble $p = 0.0$ | **PASS (Signed Off)** |
| **P2_SPARC Gate 1** *(Resolution C1 + B1, train only)* | $102$ train gal ($1{,}718$ rows); **$47$ test gal UNTOUCHED**; seal `2528767e...` | Arm B $\sigma_{\text{total}} = 0.1347$, $\sigma_{\text{int}} = 0.0457$ dex, **ceiling $= 0.1153$** vs. $n=47$ BIC bar (`1-const: 0.0787`, `2-const: 0.1512`) $\Rightarrow$ **$\le 1$-const cap**; B1 $= 0.8511$ (PASS); Check-B $= 1.0$ (CAUGHT) | **PASS (Signed Off)** |
| **P2_SPARC Gate 2** *($\Upsilon_*$ + $D/i$ sweep, train only)* | Same $102$-gal train fold | Preferred $m = 1.00$ (RMS $= 0.1348$ dex); linear $R^2$ (`0.001 / 0.003 / 0.038`) $< 0.0787$; 100-draw MC $D/i$ RMS $= 0.1399 / 0.1482$ dex | **PASS (Signed Off)** |
| **P2_SPARC Gate 5** *(Four numbers + transfer)* | `AM-VLM-01-R3` | $\Delta\mathrm{BIC} \ge 6$ & $\ge 7.87\%$ RSS reduction at $n=47$; $\le 1$ const & `maxsize <= 12`; scramble/paired $p < 0.01$; unbiased descriptive constant basket; freeze+score-once; THINGS/LITTLE THINGS deduped | **LOCKED (Signed Off)** |
| **P2_SPARC Gate 6** *(DOI Seal)* | `pull_sparc.json` | `assert_sealed_or_refuse()` blocks ONLY on `doi_sealed` | **PENDING DOI MINT** |

---

## Track 3 — Reach-01 / Mirror A (`*_reach01`) & Local Verification Factory

Built as an isolated track for the unfolding-free consecutive spacing ratio
$r_n = \min(s_n, s_{n+1}) / \max(s_n, s_{n+1})$ (`AM-HANDOFF-ALPOGE-01-R1`), and used as the
first-light proving ground for our **local overnight agentic pipeline**: `Inkling-2-Mini` (26B,
`UD-Q4_K_M`) served via single-slot `llama-server` (`127.0.0.1:9931`, 64K context) and driven by
`opencode` under the immutable contract in `AGENTS.md` + `TASKS.md` (total unattended compute:
$\approx 10.5\text{ hours}$ at $\$0.00$ API cost).

### Four-Gate Verification Results (`scripts_reach01/verify_reach01.ps1`)

| Gate | Target / Check | Verified Result | Status |
| :--- | :--- | :--- | :--- |
| **Gate A** | Anti-cheat scan (`sorry` / `admit` / `axiom`) | 0 matches in `SpacingRatio.lean` and `PoissonExpectation.lean` | **PASS** |
| **Gate B** | Lean 4 kernel build (`lake build`) | `SpacingRatio.lean` (4 theorems, 6,608 jobs) + `PoissonExpectation.lean` (2 theorems: PDF norm $= 1$, $\langle r \rangle = 2\ln 2 - 1$; 7,174 jobs); `#print axioms` standard only | **PASS** |
| **Gate C** | Python correspondence tests (`pytest`) | **1,506 passed** in 1.70 s (500 seeded trials each: affine invariance $\le 10^{-12}$, $(0,1]$ bounds, reversal symmetry + negative guards) | **PASS** |
| **Gate D — Anchor 1** | $^{166}\text{Er}$ pure $J^\pi = 1/2^+$ $s$-wave resonances (ENDF/B-VIII.1, $N = 167$, `a0ed9696...`) | $\langle r \rangle = 0.5426 \pm 0.0187$ vs. GOE $0.5307$; KS vs. GOE $p = 0.108$; KS vs. Poisson $p = 1.2 \times 10^{-13}$ | **PASS** |
| **Gate D — Anchor 2** | CHIME FRB arrival times (spec-literal, $N = 3{,}463$ non-repeaters, `9a90ed2a...`) | $\langle r \rangle = 0.3411 \pm 0.0049$ vs. Poisson $0.3863$ ($|\Delta| = 0.0452 > 0.03$); KS vs. Poisson $p = 2.4 \times 10^{-34}$ | **FAIL $\Rightarrow$ `NOT_BLESSED` (exit 3)** |

* **Honesty Proof & Control Re-Posing:** Anchor 2's failure exposed real multi-component sub-burst
  clustering ($325$ rows across $139$ duplicate `tns_name` entries; deduplicating shifts
  $\langle r \rangle \to 0.3662$) plus transit-window non-stationarity. `Inkling-2-Mini` refused to
  silently deduplicate or relax thresholds, emitted `status: "NOT_BLESSED"` truthfully, and stayed
  100% inside the `*_reach01` sandbox. Per Vol 16 Ch. 6, CHIME is retained as an exploratory
  diagnostic and the Poisson blessing gate is re-posed as a **synthetic homogeneous Poisson draw**
  (hard gate) plus a **superposed pure-$J^\pi$ nuclear companion**.

---

## Report / Figures Stage (Plugin-Based, Auto-Run)

Unchanged from Vol 15's design: `engine_<engine>/generate_figures.py` auto-discovers `report_*.py`
plugins in `reports_<engine>/reports/`, logs sidecar heartbeats, and writes summaries + figures +
`figures_index.json` into `reports_<engine>/output/run_<timestamp>/` (`--no-report` to skip).
Move any plugin to `reports_<engine>/disabled_reports/` to disable without code edits.

---

## Lean 4 Status (`lean/KishLattice/`)

No longer a reserved scaffold—six kernel-verified files are built with zero `sorry`/`admit`/`axiom`:
* **Vol 15 Rulers:** `Axial.lean`, `Degeneracy.lean`, `Permutation.lean`, `ScaleInvariance.lean`.
* **Vol 16 Reach-01 Rulers:** `Reach01/SpacingRatio.lean`, `Reach01/PoissonExpectation.lean`.
* **Next in Queue (Part IV Ledger Docket & Reach-02):** Resolution-criterion algebra, factor-of-2
  unit blindness, near-node probability bound, and Compass rotation-equivariance / orientation-tensor
  lemmas.

---

## Immediate Next Steps

1. **Vol 16 Pre-Registration DOI:** Mint DOI on Zenodo, record `doi_record` and flip `doi_sealed: true` in `configs_vectorpull/pull_sparc.json`, then execute the 1-shot frozen `PySR` SPARC run.
2. **Reach-01 Blessing:** Lock the re-posed Poisson controls (synthetic + superposed pure-$J^\pi$ nuclear) in `configs_reach01/mirror_a_cal.json`, re-run `scripts_reach01/verify_reach01.ps1` to `BLESSED`, and clear Mirror A for pre-registered target spectra.
3. **Reach-02 & Part IV Docket:** Stage IBEX DR18 for the Compass rescue and queue Ledger Docket ruler formalizations on the overnight `Inkling-2-Mini` worker.