import Mathlib.Analysis.SpecialFunctions.Integrals.Basic
import Mathlib.MeasureTheory.Integral.IntervalIntegral.FundThmCalculus
import Mathlib.Tactic

open Set MeasureTheory

namespace KishLattice.Reach01

/-- Poisson folded spacing-ratio PDF on [0, 1]: P(r) = 2 / (1 + r)^2. -/
noncomputable def poissonRatioPDF (r : ℝ) : ℝ :=
  2 / (1 + r) ^ 2

/-- Normalization check: ∫₀¹ P(r) dr = 1. -/
theorem poissonRatioPDF_integral_eq_one :
    ∫ r in (0 : ℝ)..1, poissonRatioPDF r = 1 := by
  have h01 : (0 : ℝ) ≤ 1 := by norm_num
  have hcont : ContinuousOn poissonRatioPDF (Icc (0 : ℝ) 1) := by
    have h1 : ContinuousOn (fun r : ℝ => 1 + r) (Icc (0 : ℝ) 1) :=
      continuousOn_const.add (continuousOn_id' (Icc (0 : ℝ) 1))
    have h2 : ContinuousOn (fun r : ℝ => (1 + r) ^ 2) (Icc (0 : ℝ) 1) :=
      h1.pow 2
    have h0 : ∀ r ∈ Icc (0 : ℝ) 1, (1 + r) ^ 2 ≠ 0 := by
      intro r hr
      simp only [mem_Icc] at hr
      have hx0 : (0 : ℝ) ≤ r := hr.1
      have hpos : (0 : ℝ) < 1 + r := by linarith
      exact pow_ne_zero 2 (ne_of_gt hpos)
    unfold poissonRatioPDF
    exact continuousOn_const.div h2 h0
  have hint : IntervalIntegrable poissonRatioPDF volume (0 : ℝ) 1 :=
    ContinuousOn.intervalIntegrable_of_Icc h01 hcont
  have hderiv : ∀ x ∈ uIcc (0 : ℝ) 1,
      HasDerivAt (fun r : ℝ => -2 / (1 + r)) (poissonRatioPDF x) x := by
    intro x hx
    rw [uIcc_of_le h01] at hx
    simp only [mem_Icc] at hx
    have hx0 : (0 : ℝ) ≤ x := hx.1
    have hxne : (1 + x) ≠ 0 := ne_of_gt (by linarith : (0 : ℝ) < 1 + x)
    have hn : HasDerivAt (fun _r : ℝ => (-2 : ℝ)) 0 x := hasDerivAt_const x (-2 : ℝ)
    have hd : HasDerivAt (fun r : ℝ => 1 + r) 1 x :=
      (hasDerivAt_const_add_iff (1 : ℝ)).mpr (hasDerivAt_id' x)
    have hF : HasDerivAt (fun y : ℝ => (-2 : ℝ) / (1 + y))
        ((0 * (1 + x) - (-2) * 1) / (1 + x) ^ 2) x :=
      hn.fun_div hd hxne
    have hconv : ((0 : ℝ) * (1 + x) - (-2) * 1) / (1 + x) ^ 2 = poissonRatioPDF x := by
      simp [poissonRatioPDF]
    rw [hconv] at hF
    exact hF
  have hEq : (∫ r in (0 : ℝ)..1, poissonRatioPDF r) =
      (fun r : ℝ => -2 / (1 + r)) 1 - (fun r : ℝ => -2 / (1 + r)) 0 :=
    intervalIntegral.integral_eq_sub_of_hasDerivAt hderiv hint
  rw [hEq]
  simp
  norm_num

/-- Ruler (b): Exact Poisson expectation ∫₀¹ r * P(r) dr = 2 * log 2 - 1. -/
theorem poissonRatio_expectation :
    ∫ r in (0 : ℝ)..1, r * poissonRatioPDF r = 2 * Real.log 2 - 1 := by
  have h01 : (0 : ℝ) ≤ 1 := by norm_num
  have hcontPDF : ContinuousOn poissonRatioPDF (Icc (0 : ℝ) 1) := by
    have h1 : ContinuousOn (fun r : ℝ => 1 + r) (Icc (0 : ℝ) 1) :=
      continuousOn_const.add (continuousOn_id' (Icc (0 : ℝ) 1))
    have h2 : ContinuousOn (fun r : ℝ => (1 + r) ^ 2) (Icc (0 : ℝ) 1) :=
      h1.pow 2
    have h0 : ∀ r ∈ Icc (0 : ℝ) 1, (1 + r) ^ 2 ≠ 0 := by
      intro r hr
      simp only [mem_Icc] at hr
      have hx0 : (0 : ℝ) ≤ r := hr.1
      have hpos : (0 : ℝ) < 1 + r := by linarith
      exact pow_ne_zero 2 (ne_of_gt hpos)
    unfold poissonRatioPDF
    exact continuousOn_const.div h2 h0
  have hcontProd : ContinuousOn (fun r : ℝ => r * poissonRatioPDF r) (Icc (0 : ℝ) 1) :=
    (continuousOn_id' (Icc (0 : ℝ) 1)).mul hcontPDF
  have hint : IntervalIntegrable (fun r : ℝ => r * poissonRatioPDF r) volume (0 : ℝ) 1 :=
    ContinuousOn.intervalIntegrable_of_Icc h01 hcontProd
  have hderiv : ∀ x ∈ uIcc (0 : ℝ) 1,
      HasDerivAt (fun r : ℝ => 2 * Real.log (1 + r) + 2 / (1 + r))
        (x * poissonRatioPDF x) x := by
    intro x hx
    rw [uIcc_of_le h01] at hx
    simp only [mem_Icc] at hx
    have hx0 : (0 : ℝ) ≤ x := hx.1
    have hxne : (1 + x) ≠ 0 := ne_of_gt (by linarith : (0 : ℝ) < 1 + x)
    have hn : HasDerivAt (fun _r : ℝ => (2 : ℝ)) 0 x := hasDerivAt_const x (2 : ℝ)
    have hd : HasDerivAt (fun r : ℝ => 1 + r) 1 x :=
      (hasDerivAt_const_add_iff (1 : ℝ)).mpr (hasDerivAt_id' x)
    have hlog : HasDerivAt (fun y : ℝ => Real.log (1 + y)) (1 / (1 + x)) x :=
      hd.log hxne
    have h2log : HasDerivAt (fun y : ℝ => (2 : ℝ) * Real.log (1 + y)) (2 * (1 / (1 + x))) x :=
      HasDerivAt.const_mul 2 hlog
    have hr : HasDerivAt (fun y : ℝ => (2 : ℝ) / (1 + y))
        ((0 * (1 + x) - 2 * 1) / (1 + x) ^ 2) x :=
      hn.fun_div hd hxne
    have hsum := h2log.add hr
    have hconv : 2 * (1 / (1 + x)) + (0 * (1 + x) - 2 * 1) / (1 + x) ^ 2
        = x * poissonRatioPDF x := by
      simp only [poissonRatioPDF]
      field_simp
      ring
    rw [hconv] at hsum
    exact hsum
  have hEq : (∫ r in (0 : ℝ)..1, r * poissonRatioPDF r) =
      (fun r : ℝ => 2 * Real.log (1 + r) + 2 / (1 + r)) 1
        - (fun r : ℝ => 2 * Real.log (1 + r) + 2 / (1 + r)) 0 :=
    intervalIntegral.integral_eq_sub_of_hasDerivAt hderiv hint
  rw [hEq]
  simp
  ring_nf

end KishLattice.Reach01
