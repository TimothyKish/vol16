-- ==============================================================================
-- COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
-- Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
-- ==============================================================================
--
-- lean/KishLattice/Permutation.lean
--
-- Tier-1 theorem #2: PERMUTATION INERTNESS of the directional resultants.
--
-- The 2-fold and 4-fold resultants (defined in Axial.lean) are sums over a finite
-- population of angles. A sum does not care about order, so the statistics are
-- INVARIANT under any permutation of the input list.
--
-- ------------------------------------------------------------------------------------------
-- WHAT THIS PROVES:   a property of the measurement statistic (the "ruler"): reordering the
--   pulsars / data points cannot change S2, S4, or the reported S_k = ‖resultant‖ / n.
-- WHY IT MATTERS:
--   (1) p-hacking door closed: no sort order of the data can manufacture or inflate a lock.
--   (2) It is the formal footing for the SCRAMBLE null. The scramble re-pairs the magnitude
--       and direction channels; because each channel's statistic is order-inert, any excess
--       the scramble destroys is genuine magnitude<->direction COUPLING, not an artifact of
--       the ordering. (See nulls.json: scramble is the always-on spine.)
-- WHAT THIS DOES NOT PROVE: anything about 16/pi or the lattice. Lean proves the ruler.
-- CORRESPONDENCE:  mirrors the list-sum form of engine_vectorcompass/axial_alignment.py by
--   PARALLEL DEFINITION + human audit, not verified extraction.
-- ------------------------------------------------------------------------------------------
--
-- COMPILED GREEN on the beast 2026-11-22 (Lean 4.37.0-rc1 / mathlib master), first try, no fixes.
-- Build: `lake build` from lean/. Depends on KishLattice.Axial (S2sum/S4sum/p2/p4).

import Mathlib
import KishLattice.Axial

open Complex
open KishLattice.Axial

namespace KishLattice.Permutation

/-! ### The resultant sums are permutation-invariant -/

/-- **The 2-fold resultant is order-blind.** Permuting the angle list leaves `S2sum` unchanged:
    mapping the phasor across a permutation is still a permutation, and sums of permuted lists
    are equal. -/
theorem S2sum_perm {θs θs' : List ℝ} (h : θs.Perm θs') : S2sum θs = S2sum θs' := by
  simpa only [S2sum] using (h.map p2).sum_eq

/-- **The 4-fold resultant is order-blind**, by the same argument on `p4`. -/
theorem S4sum_perm {θs θs' : List ℝ} (h : θs.Perm θs') : S4sum θs = S4sum θs' := by
  simpa only [S4sum] using (h.map p4).sum_eq

/-! ### Hence the measured magnitudes and the reported statistic are invariant -/

/-- The measured 2-fold magnitude is permutation-invariant. -/
theorem S2_norm_perm {θs θs' : List ℝ} (h : θs.Perm θs') : ‖S2sum θs‖ = ‖S2sum θs'‖ := by
  rw [S2sum_perm h]

/-- The measured 4-fold magnitude is permutation-invariant. -/
theorem S4_norm_perm {θs θs' : List ℝ} (h : θs.Perm θs') : ‖S4sum θs‖ = ‖S4sum θs'‖ := by
  rw [S4sum_perm h]

/-- **The reported statistic `S₂ = ‖resultant‖ / n` is permutation-invariant.** This is the
    headline: the number that goes in the receipt cannot be moved by reordering the data,
    because a permutation preserves both the resultant and the point count `n`. -/
theorem S2_normalised_perm {θs θs' : List ℝ} (h : θs.Perm θs') :
    ‖S2sum θs‖ / θs.length = ‖S2sum θs'‖ / θs'.length := by
  rw [S2sum_perm h, h.length_eq]

/-- Likewise for the 4-fold reported statistic. -/
theorem S4_normalised_perm {θs θs' : List ℝ} (h : θs.Perm θs') :
    ‖S4sum θs‖ / θs.length = ‖S4sum θs'‖ / θs'.length := by
  rw [S4sum_perm h, h.length_eq]

end KishLattice.Permutation
