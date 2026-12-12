-- ==============================================================================
-- COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
-- Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
-- ==============================================================================
--
-- lean/KishLattice/Axial.lean
--
-- Tier-1 theorem #1: the S2 / S4 axial cancellation (OPM sense-blindness).
--
-- Formalizes, in machine-checked logic, the fact Mondy caught by simulation on the C1
-- pulsar control (AM-COMPASS-02 Rev 2): a 4-fold (90-degree) directional statistic CANNOT
-- distinguish spin-velocity ALIGNMENT from PERPENDICULARITY, nor from a 50/50 mixture of the
-- two. S4 firing while S2 nulls is exactly the signature of an OPM-ambiguous population.
--
-- ------------------------------------------------------------------------------------------
-- WHAT THIS PROVES:   properties of the measurement statistic (the "ruler").
-- WHAT THIS DOES NOT PROVE: anything about 16/pi, the lattice, or whether real pulsars are
--   aligned. If anything it LIMITS a claim: a positive S4 is consistent with alignment,
--   perpendicularity, or any OPM mixture, so S4 alone can never establish alignment.
-- CORRESPONDENCE:  the definitions below mirror engine_vectorcompass/axial_alignment.py
--   (S = |mean exp(k i dtheta)|) by PARALLEL DEFINITION + human audit, NOT verified code
--   extraction. Lean proves the math; the Python<->Lean bridge is asserted, not machine-checked.
-- ------------------------------------------------------------------------------------------
--
-- COMPILED GREEN on the beast 2026-11-22 (Lean 4.37.0-rc1 / mathlib master, 18299 jobs).
-- Build: `lake exe cache get && lake build`. This file IS the verification of Tier-1 theorem #1.
-- The core resultant theorems (p2/p4 identities, S4_aligned_eq_perp, mix_S2_zero, mix_S4_eq) are
-- the essential content; the magnitude corollaries are cosmetic normalisation to S_k in [0,1].

import Mathlib

open Complex

namespace KishLattice.Axial

noncomputable section

/-- The k-fold directional phasor for a single angle `θ` (radians): `exp(k · θ · i)`.
    `p2` is the 2-fold (alignment) phasor; `p4` is the 4-fold (OPM-invariant) phasor. -/
def p2 (θ : ℝ) : ℂ := Complex.exp (2 * (θ : ℂ) * Complex.I)
def p4 (θ : ℝ) : ℂ := Complex.exp (4 * (θ : ℂ) * Complex.I)

/-- Unnormalised Rayleigh resultants over a finite population of angles (the engine's
    `|mean exp(k i dtheta)|` without the `1/n`). -/
def S2sum (θs : List ℝ) : ℂ := (θs.map p2).sum
def S4sum (θs : List ℝ) : ℂ := (θs.map p4).sum

/-! ### Core per-element identities (the heart of the sense-blindness) -/

/-- **The 2-fold phasor FLIPS SIGN under a 90° rotation.** Alignment (`θ`) and
    perpendicularity (`θ + π/2`) contribute opposite phasors to `S2`. -/
theorem p2_add_half_pi (θ : ℝ) : p2 (θ + Real.pi / 2) = - p2 θ := by
  simp only [p2]
  have h : (2 : ℂ) * ((θ + Real.pi / 2 : ℝ) : ℂ) * Complex.I
         = 2 * (θ : ℂ) * Complex.I + (Real.pi : ℂ) * Complex.I := by
    push_cast; ring
  rw [h, Complex.exp_add, Complex.exp_pi_mul_I]; ring

/-- **The 4-fold phasor is INVARIANT under a 90° rotation.** This is the sense-blindness:
    `exp(4 i (θ + π/2)) = exp(4 i θ)`, so the 4-fold statistic cannot see a 90° flip. -/
theorem p4_add_half_pi (θ : ℝ) : p4 (θ + Real.pi / 2) = p4 θ := by
  simp only [p4]
  have h : (4 : ℂ) * ((θ + Real.pi / 2 : ℝ) : ℂ) * Complex.I
         = 4 * (θ : ℂ) * Complex.I + ((Real.pi : ℂ) * Complex.I + (Real.pi : ℂ) * Complex.I) := by
    push_cast; ring
  rw [h, Complex.exp_add, Complex.exp_add, Complex.exp_pi_mul_I]; ring

@[simp] theorem p2_zero : p2 0 = 1 := by simp [p2]
@[simp] theorem p4_zero : p4 0 = 1 := by simp [p4]

/-- Perpendicular datum: `p2 (π/2) = -1` (opposes the aligned `p2 0 = 1`). -/
@[simp] theorem p2_perp : p2 (Real.pi / 2) = -1 := by
  have := p2_add_half_pi 0; simpa using this

/-- Perpendicular datum: `p4 (π/2) = 1` (IDENTICAL to the aligned `p4 0 = 1`). -/
@[simp] theorem p4_perp : p4 (Real.pi / 2) = 1 := by
  have := p4_add_half_pi 0; simpa using this

/-! ### Population-level theorems -/

/-- Fully aligned (`n` copies of 0) and fully perpendicular (`n` copies of π/2) populations. -/
def aligned (n : ℕ) : List ℝ := List.replicate n 0
def perp    (n : ℕ) : List ℝ := List.replicate n (Real.pi / 2)
/-- The 50/50 OPM mixture: `n` aligned + `n` perpendicular. -/
def mix     (n : ℕ) : List ℝ := aligned n ++ perp n

/-- **SENSE-BLINDNESS.** The 4-fold resultant cannot tell a fully-aligned population from a
    fully-perpendicular one — they are literally equal. This is why S4 can never establish
    alignment on its own. -/
theorem S4_aligned_eq_perp (n : ℕ) : S4sum (aligned n) = S4sum (perp n) := by
  simp [S4sum, aligned, perp, List.map_replicate, List.sum_replicate]

/-- **S2 CANCELS on the 50/50 mixture.** The aligned half (+1 each) and the perpendicular half
    (−1 each) exactly cancel: the 2-fold alignment statistic is a hard zero. -/
theorem mix_S2_zero (n : ℕ) : S2sum (mix n) = 0 := by
  simp only [S2sum, mix, aligned, perp, List.map_append, List.sum_append,
             List.map_replicate, List.sum_replicate, p2_zero, p2_perp]
  rw [nsmul_eq_mul, nsmul_eq_mul]; ring

/-- **S4 is MAXIMAL on the same mixture.** Every element contributes +1, so the 4-fold
    resultant is `2n` (its maximum for `2n` points). S2 = 0 while S4 = max is precisely the
    OPM-mixture fingerprint — indistinguishable from clean alignment OR clean perpendicularity. -/
theorem mix_S4_eq (n : ℕ) : S4sum (mix n) = (2 * n : ℂ) := by
  simp only [S4sum, mix, aligned, perp, List.map_append, List.sum_append,
             List.map_replicate, List.sum_replicate, p4_zero, p4_perp]
  ring

/-! ### Normalised magnitudes (cosmetic; `S_k = |resultant| / (#points)`) -/

/-- The measured 2-fold statistic on the mixture is exactly 0. -/
theorem mix_S2_norm_zero (n : ℕ) : ‖S2sum (mix n)‖ = 0 := by
  rw [mix_S2_zero]; simp

/-- The measured 4-fold resultant magnitude on the mixture equals the point count `2n`,
    i.e. the normalised `S4 = ‖resultant‖ / (2n) = 1` (for `n > 0`). -/
theorem mix_S4_norm (n : ℕ) : ‖S4sum (mix n)‖ = (2 * n : ℝ) := by
  rw [mix_S4_eq, show (2 * (n : ℂ)) = ((2 * n : ℕ) : ℂ) from by push_cast; ring,
     Complex.norm_natCast]
  push_cast; ring

theorem mix_S4_normalised (n : ℕ) (hn : 0 < n) :
    ‖S4sum (mix n)‖ / (2 * (n : ℝ)) = 1 := by
  have hpos : (0 : ℝ) < 2 * n := by
    have : (0 : ℝ) < (n : ℝ) := by exact_mod_cast hn
    linarith
  rw [mix_S4_norm]; exact div_self (ne_of_gt hpos)

end

end KishLattice.Axial
