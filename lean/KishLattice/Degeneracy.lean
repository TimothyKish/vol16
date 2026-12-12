-- ==============================================================================
-- COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
-- Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
-- ==============================================================================
--
-- lean/KishLattice/Degeneracy.lean
--
-- Tier-1 theorem #4 (THE CAPSTONE): the N*ln(k)/C degeneracy.
-- REV 2 -- amended after two independent, blind referee rulings (AM-LEAN-01-R1 Mondy;
-- AM-LEAN-02 Astra), both AMEND. Changes: container generalised; dependence wording fixed;
-- identifiability prose narrowed; uniform witness exposed; citation language corrected.
--
-- WHAT IT SAYS (carefully).
--   The register coordinate feeds a phasor at frequency omega = 2*pi/Delta, with
--   Delta = N*ln(k)/(C*pi), so omega = 2*pi^2 / (N*ln k / C) = 2*pi^2 / invar, where
--       invar(C,N,k) := N*ln(k)/C.
--   FOR A FIXED DATA LIST, the resultant depends on the PARAMETERS (N,k,C) ONLY through `invar`.
--   (Astra: omega is a parameter, not a summary of the data -- the dependence runs parameters ->
--   statistic, and it collapses to the single number invar.)
--
-- BOTH ENGINES, ONE THEOREM.  `ls` is the engine's REGISTER COORDINATE, computed upstream and
--   free of (N,k,C):  ls = ln x  (period engine)  or  ls = ln(1 + x/x0)  (phase engine). Since
--   (N,k,C) enter only through omega and never through `ls`, the single theorem below covers the
--   period AND the phase engine. (This answers Mondy's "add the phase engine" without inventing a
--   second statistic: the coordinate is upstream of the degeneracy.)
--
-- ------------------------------------------------------------------------------------------
-- WHAT THIS PROVES:  an exact reparameterisation invariance of a STATED statistic. In the
--   unconstrained real-register model, changing k can be absorbed into N (uniformly, for every
--   dataset), and likewise the container trades against k -- only invar = N*ln k/C is fixed.
-- WHAT THIS DOES *NOT* PROVE (both referees, explicitly):
--   * It does NOT prove "no experiment can estimate k." Restricting N' to INTEGER registers breaks
--     the universal reparameterisation (Astra's counterexample: k'=exp(sqrt 2) has no integer N').
--     Integer registers retain an INFINITE exact alias family k^(1/q), N_q = q*N (unbounded q),
--     and a FIXED FINITE register set with known frequencies leaves only conditional (finite or
--     unique) identifiability. So k is non-identifiable in the RELAXED real model; the integer
--     question is separate and design-dependent.
--   * It does NOT derive 16/pi, establish a lattice, certify significance, or prove correspondence
--     to the running Python engine. "k_geo is a DEFINITION / never a fit" is a MODELLING POLICY of
--     the programme, not a universal mathematical consequence of this theorem.
-- CORRESPONDENCE:  omega mirrors engine1d_period/periodogram.py `delta_N = N*ln k/(C*pi)` (C=24) by
--   parallel definition + human audit, NOT verified extraction. Lean checks the unfolding; the
--   Python<->Lean bridge is asserted and pending an audit tied to an exact commit.
-- CITATION (after a verified build): "the formal phasor resultant has the proved reparameterisation
--   invariance under the stated domain; correspondence to the Python implementation is separately
--   asserted/audited." NOT: "Lean establishes that k_geo cannot be measured."
-- ------------------------------------------------------------------------------------------
--
-- COMPILED GREEN on the beast 2026-11-24 (Lean 4.37.0-rc1 / mathlib master), first try, no fixes.
-- Amended per two independent BLIND referee rulings (Mondy AM-LEAN-01-R1; Astra AM-LEAN-02-R1),
-- both AMEND; integration AM-LEAN-01-R2. The GREEN is about the compile ONLY. Two obligations
-- remain OPEN and are NOT certified by the build: (a) the Python<->Lean correspondence audit
-- against engine1d_period/periodogram.py at an exact commit; (b) the Vol 12 exact-statement
-- cross-check (until done, "formalization of the real-register, general-container product
-- degeneracy", NOT "machine-checked twin of Vol 12"). The two PENDING corollaries at the bottom
-- are stated but commented out (Astra: do not ship unproved lemmas to look complete); add them one
-- build at a time.

import Mathlib

open Complex

namespace KishLattice.Degeneracy

noncomputable section

/-- The single combination the statistic factors through: `invar = N*ln(k)/C`. Container `C` is a
    PARAMETER (both referees: fixing `C=24` hides the container<->k trade). -/
def invar (C N k : ℝ) : ℝ := N * Real.log k / C

/-- Phase frequency `omega = 2*pi/Delta`, `Delta = N*ln k/(C*pi)`, written so the factoring through
    `invar` is visible in the definition rather than buried. -/
def omega (C N k : ℝ) : ℝ := 2 * Real.pi ^ 2 / invar C N k

/-- The complex phasor RESULTANT (the SUM, not its norm) over the register-coordinate list `ls`.
    `ls` is the engine's coordinate (`ln x` period / `ln(1+x/x0)` phase), computed upstream and
    independent of (N,k,C). The reported statistic is the norm / normalised form of this; the
    equality proved below is stronger than norm equality (norm has extra symmetries, e.g.
    omega -> -omega conjugates the sum but preserves its norm). -/
def resultant (C N k : ℝ) (ls : List ℝ) : ℂ :=
  (ls.map (fun l : ℝ => Complex.exp ((omega C N k : ℂ) * (l : ℂ) * I))).sum

/-- **THE DEGENERACY (general container).** Any two configurations that share `invar = N*ln k/C`
    produce the identical resultant on every dataset. Only `N*ln k/C` is fixed by the statistic --
    neither `k`, nor `N`, nor the container `C` is pinned alone. -/
theorem degeneracy (C N k C' N' k' : ℝ) (ls : List ℝ)
    (h : invar C N k = invar C' N' k') :
    resultant C N k ls = resultant C' N' k' ls := by
  simp only [resultant, omega, h]

/-- **UNIFORM REPARAMETERISATION (real registers).** Fixing the container, for any alternative
    constant `k'` with `ln k' ≠ 0`, ONE real register `N' = N*ln k/ln k'` reproduces the identical
    resultant for EVERY dataset. This is a structural symmetry of the statistic, not a coincidence
    on one dataset. (It is NOT a statement about integer registers -- see the header.) -/
theorem real_register_reparameterization (C N k k' : ℝ) (hk' : Real.log k' ≠ 0) :
    ∃ N' : ℝ, ∀ ls : List ℝ, resultant C N' k' ls = resultant C N k ls := by
  have hprod : (N * Real.log k / Real.log k') * Real.log k' = N * Real.log k :=
    div_mul_cancel₀ _ hk'
  exact ⟨N * Real.log k / Real.log k', fun ls =>
    degeneracy _ _ _ _ _ _ ls (by unfold invar; rw [hprod])⟩

/-- **PER-REGISTER ADMISSIBLE CONSTANT (the finite-ambiguity statement).** Hold the container and a
    candidate register `N' ≠ 0`; there is exactly ONE constant `k' = exp(N*ln k/N')` that reproduces
    the statistic. Restricting `N'` to a finite register set `S` therefore leaves at most `|S|`
    admissible `(N',k')` pairs at a single identified frequency -- the integer prior converts a
    continuum of ambiguity into a FINITE, conditional one (it does not, by itself, remove it). -/
theorem admissible_k_of_register (C N k N' : ℝ) (hN' : N' ≠ 0) (ls : List ℝ) :
    resultant C N' (Real.exp (N * Real.log k / N')) ls = resultant C N k ls := by
  apply degeneracy
  unfold invar
  rw [Real.log_exp]
  field_simp

end

end KishLattice.Degeneracy

-- ==============================================================================
-- PENDING COROLLARIES (stated, NOT yet in the build -- add one at a time after green).
-- Per Astra: keep additional corollaries explicit and pending, do not ship to look complete.
--
--   -- Positive-domain scoping: N>0, k>1, k'>1 makes the witness register positive.
--   theorem reparameterization_pos (C N k k' : ℝ) (hN : 0 < N) (hk : 1 < k) (hk' : 1 < k') :
--       ∃ N' : ℝ, 0 < N' ∧ ∀ ls : List ℝ, resultant C N' k' ls = resultant C N k ls := by
--     have hlk  : 0 < Real.log k  := Real.log_pos hk
--     have hlk' : 0 < Real.log k' := Real.log_pos hk'
--     have hprod : (N * Real.log k / Real.log k') * Real.log k' = N * Real.log k :=
--       div_mul_cancel₀ _ (ne_of_gt hlk')
--     exact ⟨N * Real.log k / Real.log k', div_pos (mul_pos hN hlk) hlk',
--       fun ls => degeneracy _ _ _ _ _ _ ls (by unfold invar; rw [hprod])⟩
--
--   -- The infinite integer root-alias family that SURVIVES integer registers (Astra):
--   -- k^(1/q), N_q = q*N (physical case: q a positive integer).
--   theorem integer_root_alias (C N k q : ℝ) (hk : 0 < k) (hq : q ≠ 0) (ls : List ℝ) :
--       resultant C (q * N) (k ^ (1 / q)) ls = resultant C N k ls := by
--     apply degeneracy
--     unfold invar
--     rw [Real.log_rpow hk]
--     field_simp
-- ==============================================================================
