# KishLattice — MIT Lean 4 verification (`lean/`)

Machine-checked proofs of the **Tier-1 theorems**: properties of the measurement statistics (the
"ruler"). This is the Vol 15 Part 2 formal-verification layer.

## The firewall (read this first)

> **Lean proves the ruler, never the lattice.** A green `lake build` means the *statistics behave as
> claimed as mathematics*. It is **not** evidence for 16/π, for the lattice, or for any physical
> result. The most valuable theorem here (the degeneracy capstone, planned) *limits* what the theory
> can claim — proving our own blind spots is the point.

**Correspondence (asserted, not extracted).** The Lean definitions mirror the Python engine by
**parallel definition + human audit**, not verified code extraction. `p2`/`p4` in `Axial.lean`
correspond to `exp(2iΔθ)` / `exp(4iΔθ)` in `engine_vectorcompass/axial_alignment.py`. Lean proves the
math; the Python↔Lean bridge is maintained by inspection.

## Theorem #1 — S₂/S₄ axial cancellation (`KishLattice/Axial.lean`) ✅ compiles green

Formalizes the OPM sense-blindness Mondy caught on C1 (AM-COMPASS-02 Rev 2):
- `p4_add_half_pi` — the 4-fold phasor is **invariant** under a 90° flip (sense-blind).
- `p2_add_half_pi` — the 2-fold phasor **flips sign** under a 90° flip.
- `S4_aligned_eq_perp` — S₄ **cannot distinguish** a fully-aligned from a fully-perpendicular
  population (they are equal).
- `mix_S2_zero` + `mix_S4_eq` — on a 50/50 align/perp mixture, **S₂ = 0 while S₄ is maximal** — the
  exact fingerprint C1 showed, and proof that a positive S₄ never establishes alignment.

## Build (on the beast — Lean toolchain required)

```
cd lean
lake update          # fetch mathlib; writes the matching lean-toolchain
lake exe cache get   # download mathlib's prebuilt oleans (skip a multi-hour build)
lake build           # compiles the proofs — this IS the verification
# or:
./verify_lean.sh
```
> **One setup gotcha:** `lean-toolchain` must match the mathlib commit. `lake update` normally syncs
> it; if `lake build` reports a toolchain mismatch, copy the version from
> `.lake/packages/mathlib/lean-toolchain` into `lean/lean-toolchain` and rebuild.

## Status / roadmap

| # | theorem | file | status |
|---|---|---|---|
| 1 | S₂/S₄ axial cancellation (OPM sense-blindness) | `Axial.lean` | ✅ **compiles green** (beast, 2026-11-22) |
| 2 | permutation inertness of the resultants | `Permutation.lean` | ✅ **compiles green** (beast, 2026-11-22) |
| 3 | global-phase invariance (compass rotation / period scale) | `ScaleInvariance.lean` | ✅ **compiles green** (beast, 2026-11-22) |
| 4 | N·ln(k)/C reparameterisation degeneracy (capstone) | `Degeneracy.lean` | ✅ **compiles green** (beast, 2026-11-24; amended per 2 blind rulings) |

`Axial.lean` compiled green on the beast on 2026-11-22 (Lean 4.37.0-rc1 / mathlib master, 18299
jobs). First build needed three cosmetic fixes only — `ring` in place of a redundant `nsmul_eq_mul`
rewrite, and `Complex.abs` → `‖·‖` / `Complex.abs_natCast` → `Complex.norm_natCast` after mathlib
retired `Complex.abs` — none touching the core resultant theorems. `verify_lean.sh` is now a live
gate: a theorem that stops compiling is a FAILED gate, the Lean analogue of a red regression, run
before a seal alongside the first-light regression.
