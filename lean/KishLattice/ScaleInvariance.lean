-- ==============================================================================
-- COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
-- Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
-- ==============================================================================
--
-- lean/KishLattice/ScaleInvariance.lean
--
-- Tier-1 theorem #3: GLOBAL-PHASE INVARIANCE of the resultant magnitude.
--
-- Adding a constant phase to every angle multiplies the resultant by a single unit-modulus
-- factor, so the MAGNITUDE ‖resultant‖ -- the thing we actually report -- is unchanged.
--
--   compass reading:  rotate every on-sky angle by phi  =>  S2, S4 unchanged (rotation-invariance).
--   period reading:   rescale every x by c  =>  ln x -> ln x + ln c, a constant phase  =>  the
--                      periodogram power is unchanged (the x -> c*x scale-invariance; the exact
--                      property the PHASE engine fails and these engines hold by construction).
--
-- Both are the SAME fact. `resultant_norm_global_phase` proves it for an ARBITRARY frequency k,
-- so it covers the compass (k = 2, 4) and the period engine (k = 2*pi/Delta) in one theorem.
--
-- ------------------------------------------------------------------------------------------
-- WHAT THIS PROVES:   a property of the ruler. It is the Lean certificate behind the RUNTIME
--   invariance self-check (engine1d_period/periodogram.unit_invariance_check; the compass twin):
--   the engine asserts this on the real lake every run, and now the assertion has a proof.
-- WHAT THIS DOES NOT PROVE: anything about 16/pi or the lattice.
-- CORRESPONDENCE:  parallel definition + human audit, not verified extraction.
-- ------------------------------------------------------------------------------------------
--
-- COMPILED GREEN on the beast 2026-11-22 (Lean 4.37.0-rc1 / mathlib master). Depends on
-- KishLattice.Axial. One lesson banked: inline lambdas over a List ℝ must pin `(θ : ℝ)`, or the
-- elaborator infers `ℂ → ℂ` and silently coerces the whole list (named defs like p2/p4 are immune).
-- Likely beast-side adjustment if a name drifted in mathlib master:
--   `norm_rot` uses `Complex.norm_exp_ofReal_mul_I` (‖exp(↑r·I)‖ = 1). If that name is unknown,
--   replace its proof body with:  `rw [Complex.norm_exp]; simp [Complex.mul_re]`
--   (the exponent is purely imaginary, so its real part is 0 and ‖·‖ = exp 0 = 1).

import Mathlib
import KishLattice.Axial

open Complex
open KishLattice.Axial

namespace KishLattice.ScaleInvariance

/-- A purely-imaginary exponential has unit modulus: ‖exp(↑r · i)‖ = 1. -/
private theorem norm_rot (r : ℝ) : ‖Complex.exp ((r : ℂ) * Complex.I)‖ = 1 :=
  Complex.norm_exp_ofReal_mul_I r

/-! ### Per-element phase factoring -/

/-- The 2-fold phasor under a constant shift: `p2 (θ + φ) = exp(2φi) · p2 θ`. -/
theorem p2_shift (θ φ : ℝ) : p2 (θ + φ) = Complex.exp (2 * (φ : ℂ) * I) * p2 θ := by
  simp only [p2]
  rw [← Complex.exp_add]; congr 1; push_cast; ring

/-- The 4-fold phasor under a constant shift: `p4 (θ + φ) = exp(4φi) · p4 θ`. -/
theorem p4_shift (θ φ : ℝ) : p4 (θ + φ) = Complex.exp (4 * (φ : ℂ) * I) * p4 θ := by
  simp only [p4]
  rw [← Complex.exp_add]; congr 1; push_cast; ring

/-! ### The resultants pick up a single global factor under a global shift -/

/-- Shifting every angle by `φ` multiplies `S2sum` by the constant `exp(2φi)`. -/
theorem S2sum_shift (φ : ℝ) :
    ∀ θs : List ℝ, S2sum (θs.map (· + φ)) = Complex.exp (2 * (φ : ℂ) * I) * S2sum θs
  | [] => by simp [S2sum]
  | a :: l => by
      have ih := S2sum_shift φ l
      simp only [S2sum, List.map_cons, List.sum_cons] at ih ⊢
      rw [p2_shift a φ, ih]; ring

/-- Shifting every angle by `φ` multiplies `S4sum` by the constant `exp(4φi)`. -/
theorem S4sum_shift (φ : ℝ) :
    ∀ θs : List ℝ, S4sum (θs.map (· + φ)) = Complex.exp (4 * (φ : ℂ) * I) * S4sum θs
  | [] => by simp [S4sum]
  | a :: l => by
      have ih := S4sum_shift φ l
      simp only [S4sum, List.map_cons, List.sum_cons] at ih ⊢
      rw [p4_shift a φ, ih]; ring

/-! ### Hence the measured magnitudes are invariant (compass rotation / period scale) -/

/-- **S₂ is invariant under a global phase shift** — the compass's rotation-invariance. -/
theorem S2_global_phase_invariant (θs : List ℝ) (φ : ℝ) :
    ‖S2sum (θs.map (· + φ))‖ = ‖S2sum θs‖ := by
  rw [S2sum_shift φ θs, norm_mul,
      show (2 * (φ : ℂ) * I) = (((2 * φ : ℝ)) : ℂ) * I from by push_cast; ring,
      norm_rot, one_mul]

/-- **S₄ is invariant under a global phase shift.** -/
theorem S4_global_phase_invariant (θs : List ℝ) (φ : ℝ) :
    ‖S4sum (θs.map (· + φ))‖ = ‖S4sum θs‖ := by
  rw [S4sum_shift φ θs, norm_mul,
      show (4 * (φ : ℂ) * I) = (((4 * φ : ℝ)) : ℂ) * I from by push_cast; ring,
      norm_rot, one_mul]

/-- The reported statistic `S₂ = ‖resultant‖ / n` is invariant too (map preserves `n`). -/
theorem S2_normalised_global_phase (θs : List ℝ) (φ : ℝ) :
    ‖S2sum (θs.map (· + φ))‖ / (θs.map (· + φ)).length = ‖S2sum θs‖ / θs.length := by
  rw [S2_global_phase_invariant, List.length_map]

theorem S4_normalised_global_phase (θs : List ℝ) (φ : ℝ) :
    ‖S4sum (θs.map (· + φ))‖ / (θs.map (· + φ)).length = ‖S4sum θs‖ / θs.length := by
  rw [S4_global_phase_invariant, List.length_map]

/-! ### The general theorem — arbitrary frequency `k` (covers BOTH engines) -/

/-- Factor a constant out of a mapped sum. `f` is an opaque variable, so the coercion-lift that
    breaks an inline `fun θ => exp(…↑θ…)` induction never fires here. (Same reason the `p2`/`p4`
    inductions above compile: they map a *named* function, not a coercion-bearing lambda.) -/
private theorem sum_map_const_mul (c : ℂ) (f : ℝ → ℂ) :
    ∀ l : List ℝ, (l.map (fun x => c * f x)).sum = c * (l.map f).sum
  | [] => by simp
  | a :: l => by simp [sum_map_const_mul c f l, mul_add]

/-- **GLOBAL-PHASE INVARIANCE, general form.** For any real frequency `k`, the magnitude of the
    resultant `Σ exp(k·θ·i)` is unchanged when every angle is shifted by a constant `φ`.
    Compass: `k = 2, 4`. Period engine: `k = 2π/Δ` (the `x → c·x` scale-invariance). -/
theorem resultant_norm_global_phase (k φ : ℝ) (θs : List ℝ) :
    ‖(θs.map (fun θ : ℝ => Complex.exp ((k : ℂ) * ((θ + φ : ℝ) : ℂ) * I))).sum‖
      = ‖(θs.map (fun θ : ℝ => Complex.exp ((k : ℂ) * (θ : ℂ) * I))).sum‖ := by
  have hpt : ∀ θ : ℝ,
      Complex.exp ((k : ℂ) * ((θ + φ : ℝ) : ℂ) * I)
        = Complex.exp ((k : ℂ) * (φ : ℂ) * I) * Complex.exp ((k : ℂ) * (θ : ℂ) * I) := by
    intro θ; rw [← Complex.exp_add]; congr 1; push_cast; ring
  have hfun :
      (fun θ : ℝ => Complex.exp ((k : ℂ) * ((θ + φ : ℝ) : ℂ) * I))
        = (fun θ : ℝ => Complex.exp ((k : ℂ) * (φ : ℂ) * I) * Complex.exp ((k : ℂ) * (θ : ℂ) * I)) :=
    funext hpt
  have hfac :
      (θs.map (fun θ : ℝ =>
          Complex.exp ((k : ℂ) * (φ : ℂ) * I) * Complex.exp ((k : ℂ) * (θ : ℂ) * I))).sum
        = Complex.exp ((k : ℂ) * (φ : ℂ) * I)
          * (θs.map (fun θ : ℝ => Complex.exp ((k : ℂ) * (θ : ℂ) * I))).sum :=
    sum_map_const_mul _ _ θs
  rw [hfun, hfac, norm_mul,
      show ((k : ℂ) * (φ : ℂ) * I) = (((k * φ : ℝ)) : ℂ) * I from by push_cast; ring,
      norm_rot, one_mul]

end KishLattice.ScaleInvariance
