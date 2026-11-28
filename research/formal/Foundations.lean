import Mathlib.Data.Complex.BigOperators
import Mathlib.Data.Matrix.Mul
import Mathlib.LinearAlgebra.Matrix.Hermitian
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum

open scoped BigOperators

noncomputable section

namespace LeadGuard

variable {V C : Type*} [Fintype V] [DecidableEq V]

/-- A normalized molecular graph Laplacian is handled separately from its scale. -/
def laplacian (A : Matrix V V ℝ) : Matrix V V ℝ :=
  Matrix.diagonal (fun i => ∑ j, A i j) - A

theorem laplacian_transpose (A : Matrix V V ℝ) (hA : A.transpose = A) :
    (laplacian A).transpose = laplacian A := by
  simp [laplacian, hA]

theorem laplacian_row_sum_zero (A : Matrix V V ℝ) (i : V) :
    ∑ j, laplacian A i j = 0 := by
  simp [laplacian, Matrix.sub_apply, Matrix.diagonal_apply, Finset.sum_sub_distrib]

/-- Localized-start transition probability: no phase information is retained. -/
def quantumProb (U : Matrix V V ℂ) (i j : V) : ℝ := Complex.normSq (U i j)

omit [Fintype V] [DecidableEq V] in
theorem quantumProb_nonneg (U : Matrix V V ℂ) (i j : V) :
    0 ≤ quantumProb U i j := Complex.normSq_nonneg _

theorem quantumProb_column_sum (U : Matrix V V ℂ)
    (hU : U.conjTranspose * U = 1) (j : V) :
    ∑ i, quantumProb U i j = 1 := by
  have h := congrArg (fun B : Matrix V V ℂ => (B j j).re) hU
  simpa [Matrix.mul_apply, quantumProb, Complex.normSq_apply, Complex.mul_re] using h

theorem quantumProb_row_sum (U : Matrix V V ℂ)
    (hU : U * U.conjTranspose = 1) (i : V) :
    ∑ j, quantumProb U i j = 1 := by
  have h := congrArg (fun B : Matrix V V ℂ => (B i i).re) hU
  simpa [Matrix.mul_apply, quantumProb, Complex.normSq_apply, Complex.mul_re] using h

theorem quantumProb_le_one (U : Matrix V V ℂ)
    (hU : U.conjTranspose * U = 1) (i j : V) :
    quantumProb U i j ≤ 1 := by
  calc
    quantumProb U i j ≤ ∑ k, quantumProb U k j :=
      Finset.single_le_sum (fun k _ => quantumProb_nonneg U k j) (Finset.mem_univ i)
    _ = 1 := quantumProb_column_sum U hU j

/-- The implementation's denominator also handles absent source channels. -/
def channelFeature (Q : V → V → ℝ) (M : V → C → ℝ) (a b : C) : ℝ :=
  (∑ i, ∑ j, M i a * Q i j * M j b) / max (∑ j, M j b) 1

omit [DecidableEq V] in
theorem channelFeature_reindex (Q : V → V → ℝ) (M : V → C → ℝ)
    (e : V ≃ V) (a b : C) :
    channelFeature (fun i j => Q (e i) (e j)) (fun i c => M (e i) c) a b =
      channelFeature Q M a b := by
  unfold channelFeature
  rw [e.sum_comp (fun j => M j b)]
  congr 1
  calc
    (∑ i, ∑ j, M (e i) a * Q (e i) (e j) * M (e j) b) =
        ∑ i, ∑ j, M (e i) a * Q (e i) j * M j b := by
      apply Finset.sum_congr rfl
      intro i hi
      exact e.sum_comp (fun j => M (e i) a * Q (e i) j * M j b)
    _ = ∑ i, ∑ j, M i a * Q i j * M j b :=
      e.sum_comp (fun i => ∑ j, M i a * Q i j * M j b)

/-- Overlapping atom channels need not constitute an exclusive probability partition. -/
theorem overlapping_channels_not_stochastic :
    (∑ a : Fin 2,
      channelFeature (fun _ _ : Fin 1 => (1 : ℝ))
        (fun (_ : Fin 1) (_ : Fin 2) => (1 : ℝ)) a 0) ≠ 1 := by
  norm_num [channelFeature, Fin.sum_univ_succ]

def quadraticForm (K : V → V → ℝ) (c : V → ℝ) : ℝ :=
  ∑ i, ∑ j, c i * c j * K i j

def IsKernelPSD (K : V → V → ℝ) : Prop :=
  (∀ i j, K i j = K j i) ∧ ∀ c, 0 ≤ quadraticForm K c

omit [DecidableEq V] in
theorem quadraticForm_mix (K J : V → V → ℝ) (α : ℝ) (c : V → ℝ) :
    quadraticForm (fun i j => (1 - α) * K i j + α * J i j) c =
      (1 - α) * quadraticForm K c + α * quadraticForm J c := by
  simp only [quadraticForm, Finset.mul_sum]
  rw [← Finset.sum_add_distrib]
  apply Finset.sum_congr rfl
  intro i hi
  rw [← Finset.sum_add_distrib]
  apply Finset.sum_congr rfl
  intro j hj
  ring

omit [DecidableEq V] in
theorem kernelPSD_convex_mix (K J : V → V → ℝ)
    (hK : IsKernelPSD K) (hJ : IsKernelPSD J)
    (α : ℝ) (hα0 : 0 ≤ α) (hα1 : α ≤ 1) :
    IsKernelPSD (fun i j => (1 - α) * K i j + α * J i j) := by
  constructor
  · intro i j
    change (1 - α) * K i j + α * J i j = (1 - α) * K j i + α * J j i
    rw [hK.1 i j, hJ.1 i j]
  · intro c
    rw [quadraticForm_mix]
    exact add_nonneg (mul_nonneg (sub_nonneg.mpr hα1) (hK.2 c))
      (mul_nonneg hα0 (hJ.2 c))

#print axioms laplacian_transpose
#print axioms laplacian_row_sum_zero
#print axioms quantumProb_nonneg
#print axioms quantumProb_column_sum
#print axioms quantumProb_row_sum
#print axioms quantumProb_le_one
#print axioms channelFeature_reindex
#print axioms overlapping_channels_not_stochastic
#print axioms quadraticForm_mix
#print axioms kernelPSD_convex_mix

end LeadGuard
