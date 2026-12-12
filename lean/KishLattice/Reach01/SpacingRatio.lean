import Mathlib.Data.Real.Basic
import Mathlib.Tactic

namespace KishLattice.Reach01

/-- Consecutive spacing ratio r(s₁, s₂) = min(s₁, s₂) / max(s₁, s₂). -/
noncomputable def spacingRatio (s₁ s₂ : ℝ) : ℝ :=
  min s₁ s₂ / max s₁ s₂

/-- Ruler (a1): For strictly positive spacings, r ∈ [0, 1]. -/
theorem spacingRatio_mem_Icc {s₁ s₂ : ℝ} (h₁ : 0 < s₁) (h₂ : 0 < s₂) :
    0 ≤ spacingRatio s₁ s₂ ∧ spacingRatio s₁ s₂ ≤ 1 := by
  have hmin : 0 < min s₁ s₂ := lt_min h₁ h₂
  have hmax : 0 < max s₁ s₂ :=
    lt_of_lt_of_le h₁ (le_max_left s₁ s₂)
  exact ⟨div_nonneg hmin.le hmax.le, (div_le_one hmax).mpr min_le_max⟩

/-- Ruler (a2): Positive scale invariance: r(c * s₁, c * s₂) = r(s₁, s₂) for c > 0. -/
theorem spacingRatio_scale_invariant {s₁ s₂ c : ℝ} (hc : 0 < c) :
    spacingRatio (c * s₁) (c * s₂) = spacingRatio s₁ s₂ := by
  unfold spacingRatio
  rw [← mul_min_of_nonneg s₁ s₂ hc.le,
      ← mul_max_of_nonneg s₁ s₂ hc.le,
      mul_div_mul_left _ _ hc.ne']

/-- Ruler (a3): Full affine invariance on consecutive coordinates under x ↦ c * x + b (c > 0). -/
theorem spacingRatio_affine_invariant {x₀ x₁ x₂ c b : ℝ} (hc : 0 < c) :
    spacingRatio ((c * x₁ + b) - (c * x₀ + b)) ((c * x₂ + b) - (c * x₁ + b)) =
      spacingRatio (x₁ - x₀) (x₂ - x₁) := by
  have h1 : (c * x₁ + b) - (c * x₀ + b) = c * (x₁ - x₀) := by ring
  have h2 : (c * x₂ + b) - (c * x₁ + b) = c * (x₂ - x₁) := by ring
  rw [h1, h2]
  exact spacingRatio_scale_invariant hc

/-- Ruler (a4): Order-reversal symmetry: r(s₁, s₂) = r(s₂, s₁). -/
theorem spacingRatio_symm (s₁ s₂ : ℝ) :
    spacingRatio s₁ s₂ = spacingRatio s₂ s₁ := by
  unfold spacingRatio
  rw [min_comm s₁ s₂, max_comm s₁ s₂]

end KishLattice.Reach01