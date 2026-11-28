import Mathlib.Data.Complex.BigOperators
import Mathlib.Data.Matrix.Mul
import Mathlib.LinearAlgebra.Matrix.Hermitian
import Mathlib.Tactic.Ring
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.NormNum
import Mathlib.Analysis.Normed.Algebra.MatrixExponential
import Mathlib.Analysis.Complex.Basic
import Mathlib.Algebra.Order.BigOperators.Ring.Finset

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

/-- Real quadratic energy of the unscaled weighted Laplacian. -/
def realEnergy (A : Matrix V V ℝ) (x : V → ℝ) : ℝ :=
  ∑ i, ∑ j, x i * laplacian A i j * x j

theorem realEnergy_expand (A : Matrix V V ℝ) (x : V → ℝ) :
    realEnergy A x = (∑ i, (∑ j, A i j) * (x i)^2) -
      ∑ i, ∑ j, A i j * x i * x j := by
  simp only [realEnergy, laplacian, Matrix.sub_apply, mul_sub, sub_mul,
    Finset.sum_sub_distrib]
  congr 1
  · apply Finset.sum_congr rfl
    intro i hi
    simp [Matrix.diagonal_apply, mul_ite, ite_mul]
    ring
  · apply Finset.sum_congr rfl
    intro i hi
    apply Finset.sum_congr rfl
    intro j hj
    ring

theorem laplacian_real_energy (A : Matrix V V ℝ)
    (hA : ∀ i j, A i j = A j i) (x : V → ℝ) :
    realEnergy A x = (1 / 2 : ℝ) * ∑ i, ∑ j, A i j * (x i - x j)^2 := by
  have swap : (∑ i, ∑ j, A i j * (x j)^2) = ∑ i, ∑ j, A i j * (x i)^2 := by
    rw [Finset.sum_comm]
    apply Finset.sum_congr rfl
    intro i hi
    apply Finset.sum_congr rfl
    intro j hj
    rw [hA j i]
  have expand : (∑ i, ∑ j, A i j * (x i - x j)^2) =
      (∑ i, ∑ j, A i j * (x i)^2) + (∑ i, ∑ j, A i j * (x j)^2) -
        2 * ∑ i, ∑ j, A i j * x i * x j := by
    simp only [Finset.mul_sum, ← Finset.sum_add_distrib, ← Finset.sum_sub_distrib]
    apply Finset.sum_congr rfl
    intro i hi
    apply Finset.sum_congr rfl
    intro j hj
    ring
  rw [realEnergy_expand, expand, swap]
  simp_rw [← Finset.sum_mul]
  ring

/-- Re(x† L x), written in real and imaginary coordinates. -/
def complexEnergy (A : Matrix V V ℝ) (x : V → ℂ) : ℝ :=
  realEnergy A (fun i => (x i).re) + realEnergy A (fun i => (x i).im)

theorem laplacian_complex_energy (A : Matrix V V ℝ)
    (hA : ∀ i j, A i j = A j i) (x : V → ℂ) :
    complexEnergy A x = (1 / 2 : ℝ) * ∑ i, ∑ j, A i j * Complex.normSq (x i - x j) := by
  rw [complexEnergy, laplacian_real_energy A hA, laplacian_real_energy A hA]
  rw [← mul_add]
  congr 1
  simp only [Complex.normSq_apply, Complex.sub_re, Complex.sub_im,
    mul_add, Finset.sum_add_distrib, pow_two]

theorem laplacian_complex_energy_nonneg (A : Matrix V V ℝ)
    (hA : ∀ i j, A i j = A j i) (hpos : ∀ i j, 0 ≤ A i j) (x : V → ℂ) :
    0 ≤ complexEnergy A x := by
  rw [laplacian_complex_energy A hA]
  apply mul_nonneg (by norm_num)
  exact Finset.sum_nonneg fun i _ => Finset.sum_nonneg fun j _ =>
    mul_nonneg (hpos i j) (Complex.normSq_nonneg _)

theorem complexEnergy_eq_re (A : Matrix V V ℝ) (x : V → ℂ) :
    complexEnergy A x =
      (∑ i, ∑ j, star (x i) * (laplacian A i j : ℂ) * x j).re := by
  simp only [complexEnergy, realEnergy, ← Finset.sum_add_distrib, Complex.re_sum]
  apply Finset.sum_congr rfl
  intro i hi
  apply Finset.sum_congr rfl
  intro j hj
  simp [Complex.mul_re, Complex.mul_im]

theorem laplacian_inner_energy (A : Matrix V V ℝ)
    (hA : A.transpose = A) (x : V → ℂ) :
    (∑ i, ∑ j, star (x i) * (laplacian A i j : ℂ) * x j) =
      (( (1 / 2 : ℝ) * ∑ i, ∑ j, A i j * Complex.normSq (x i - x j) : ℝ) : ℂ) := by
  have hsym : ∀ i j, laplacian A i j = laplacian A j i := by
    intro i j
    exact (congrArg (fun B : Matrix V V ℝ => B j i) (laplacian_transpose A hA))
  have hentry : ∀ i j,
      (star (x i) * (laplacian A i j : ℂ) * x j).im =
        -(star (x j) * (laplacian A j i : ℂ) * x i).im := by
    intro i j
    rw [hsym i j]
    simp [Complex.mul_im, Complex.mul_re]
    ring
  have him : (∑ i, ∑ j, star (x i) * (laplacian A i j : ℂ) * x j).im = 0 := by
    have hz : (∑ i, ∑ j, (star (x i) * (laplacian A i j : ℂ) * x j).im) =
        -(∑ i, ∑ j, (star (x i) * (laplacian A i j : ℂ) * x j).im) := by
      calc
        _ = ∑ i, ∑ j, -(star (x j) * (laplacian A j i : ℂ) * x i).im := by
          apply Finset.sum_congr rfl
          intro i hi
          apply Finset.sum_congr rfl
          intro j hj
          exact hentry i j
        _ = _ := by simp only [Finset.sum_neg_distrib]; rw [Finset.sum_comm]
    simp only [Complex.im_sum]
    linarith
  apply Complex.ext
  · rw [← complexEnergy_eq_re]
    exact laplacian_complex_energy A (fun i j =>
      (congrArg (fun B : Matrix V V ℝ => B j i) hA)) x
  · simpa using him

/-- Continuous-time graph walk for any exactly Hermitian generator. -/
def walk (H : Matrix V V ℂ) (t : ℝ) : Matrix V V ℂ :=
  NormedSpace.exp ℂ ((((-t : ℝ) : ℂ) * Complex.I) • H)

theorem walk_unitary (H : Matrix V V ℂ) (hH : H.conjTranspose = H) (t : ℝ) :
    (walk H t).conjTranspose * walk H t = 1 ∧
      walk H t * (walk H t).conjTranspose = 1 := by
  let B : Matrix V V ℂ := (((-t : ℝ) : ℂ) * Complex.I) • H
  have hB : B.conjTranspose = -B := by
    dsimp [B]
    simp [Matrix.conjTranspose_smul, hH, smul_neg, neg_smul]
  have left : NormedSpace.exp ℂ (-B) * NormedSpace.exp ℂ B = 1 := by
    rw [← Matrix.exp_add_of_commute ℂ (-B) B ((Commute.refl B).neg_left)]
    simp
  have right : NormedSpace.exp ℂ B * NormedSpace.exp ℂ (-B) = 1 := by
    rw [← Matrix.exp_add_of_commute ℂ B (-B) ((Commute.refl B).neg_right)]
    simp
  change (NormedSpace.exp ℂ B).conjTranspose * NormedSpace.exp ℂ B = 1 ∧
    NormedSpace.exp ℂ B * (NormedSpace.exp ℂ B).conjTranspose = 1
  rw [← Matrix.exp_conjTranspose, hB]
  exact ⟨left, right⟩

theorem normalized_laplacian_energy (A : Matrix V V ℝ)
    (hA : ∀ i j, A i j = A j i) (x : V → ℂ) (c : ℝ) :
    complexEnergy A x / c = (1 / (2 * c)) * ∑ i, ∑ j, A i j * Complex.normSq (x i - x j) := by
  rw [laplacian_complex_energy A hA]
  simp only [div_eq_mul_inv, mul_inv_rev]
  ring

theorem normalized_laplacian_energy_nonneg (A : Matrix V V ℝ)
    (hA : ∀ i j, A i j = A j i) (hpos : ∀ i j, 0 ≤ A i j)
    (x : V → ℂ) (c : ℝ) (hc : 0 < c) : 0 ≤ complexEnergy A x / c :=
  div_nonneg (laplacian_complex_energy_nonneg A hA hpos x) (le_of_lt hc)

def graphGenerator (A : Matrix V V ℝ) (c : ℝ) : Matrix V V ℂ :=
  fun i j => ((laplacian A i j / c : ℝ) : ℂ)

theorem graphGenerator_hermitian (A : Matrix V V ℝ) (hA : A.transpose = A) (c : ℝ) :
    (graphGenerator A c).conjTranspose = graphGenerator A c := by
  ext i j
  have h := congrArg (fun B : Matrix V V ℝ => B i j) (laplacian_transpose A hA)
  simpa [graphGenerator, Matrix.conjTranspose_apply, Matrix.transpose_apply] using
    congrArg (fun r : ℝ => ((r / c : ℝ) : ℂ)) h

theorem graph_walk_unitary (A : Matrix V V ℝ) (hA : A.transpose = A) (c t : ℝ) :
    (walk (graphGenerator A c) t).conjTranspose * walk (graphGenerator A c) t = 1 ∧
      walk (graphGenerator A c) t * (walk (graphGenerator A c) t).conjTranspose = 1 :=
  walk_unitary _ (graphGenerator_hermitian A hA c) t

omit [DecidableEq V] in
/-- Squared amplitude error controls measurement L1 error for normalized states. -/
theorem probability_l1_of_amplitude_error (u v : V → ℂ) (ε : ℝ) (hε : 0 ≤ ε)
    (hu : ∑ i, Complex.normSq (u i) = 1)
    (hv : ∑ i, Complex.normSq (v i) = 1)
    (herr : ∑ i, Complex.normSq (u i - v i) ≤ ε^2) :
    ∑ i, |Complex.normSq (u i) - Complex.normSq (v i)| ≤ 2 * ε := by
  let a := fun i => |‖u i‖ - ‖v i‖|
  let b := fun i => ‖u i‖ + ‖v i‖
  have ha : (∑ i, (a i)^2) ≤ ε^2 := by
    apply le_trans (Finset.sum_le_sum fun i _ => ?_) herr
    dsimp [a]
    rw [Complex.normSq_eq_norm_sq]
    exact sq_le_sq₀ (abs_nonneg _) (norm_nonneg _) |>.mpr (abs_norm_sub_norm_le _ _)
  have hb : (∑ i, (b i)^2) ≤ 4 := by
    have hb' : (∑ i, (b i)^2) ≤ ∑ i, 2 * (Complex.normSq (u i) + Complex.normSq (v i)) := by
      apply Finset.sum_le_sum
      intro i hi
      dsimp [b]
      rw [Complex.normSq_eq_norm_sq, Complex.normSq_eq_norm_sq]
      nlinarith [sq_nonneg (‖u i‖ - ‖v i‖)]
    rw [← Finset.mul_sum, Finset.sum_add_distrib, hu, hv] at hb'
    norm_num at hb'
    exact hb'
  have hc := Finset.sum_mul_sq_le_sq_mul_sq Finset.univ a b
  have ha0 : 0 ≤ ∑ i, (a i)^2 := Finset.sum_nonneg fun _ _ => sq_nonneg _
  have hsquare : (∑ i, a i * b i)^2 ≤ 4 * ε^2 :=
    hc.trans ((mul_le_mul_of_nonneg_left hb ha0).trans (by nlinarith [ha]))
  have hid : (∑ i, |Complex.normSq (u i) - Complex.normSq (v i)|) = ∑ i, a i * b i := by
    apply Finset.sum_congr rfl
    intro i hi
    dsimp [a, b]
    rw [Complex.normSq_eq_norm_sq, Complex.normSq_eq_norm_sq,
      sq_sub_sq, abs_mul, abs_of_nonneg (add_nonneg (norm_nonneg _) (norm_nonneg _))]
    ring
  rw [hid]
  nlinarith [sq_nonneg ((∑ i, a i * b i) - 2 * ε)]

omit [DecidableEq V] in
/-- Any [0,1]-valued event is Lipschitz in total variation. -/
theorem event_error_of_l1 (p q w : V → ℝ) (ε : ℝ)
    (hsum : ∑ i, (p i - q i) = 0)
    (hw0 : ∀ i, 0 ≤ w i) (hw1 : ∀ i, w i ≤ 1)
    (herr : ∑ i, |p i - q i| ≤ 2 * ε) :
    |∑ i, w i * (p i - q i)| ≤ ε := by
  have pointUpper : ∀ i, 2 * (w i * (p i - q i)) ≤ |p i - q i| + (p i - q i) := by
    intro i
    by_cases h : 0 ≤ p i - q i
    · rw [abs_of_nonneg h]
      nlinarith [mul_nonneg (sub_nonneg.mpr (hw1 i)) h]
    · have hn := le_of_not_ge h
      rw [abs_of_nonpos hn]
      nlinarith [mul_nonpos_of_nonneg_of_nonpos (hw0 i) hn]
  have pointLower : ∀ i, -( |p i - q i|) + (p i - q i) ≤ 2 * (w i * (p i - q i)) := by
    intro i
    by_cases h : 0 ≤ p i - q i
    · rw [abs_of_nonneg h]
      nlinarith [mul_nonneg (hw0 i) h]
    · have hn := le_of_not_ge h
      rw [abs_of_nonpos hn]
      nlinarith [mul_nonpos_of_nonneg_of_nonpos (sub_nonneg.mpr (hw1 i)) hn]
  have upper := Finset.sum_le_sum (fun i (_ : i ∈ Finset.univ) => pointUpper i)
  have lower := Finset.sum_le_sum (fun i (_ : i ∈ Finset.univ) => pointLower i)
  simp only [← Finset.mul_sum, Finset.sum_add_distrib, Finset.sum_neg_distrib, hsum, add_zero] at upper lower
  exact abs_le.mpr ⟨by linarith, by linarith⟩

omit [DecidableEq V] in
/-- Averaging nonnegative source weights does not amplify a uniform error. -/
theorem normalized_average_error (x y w : V → ℝ) (ε : ℝ) (hε : 0 ≤ ε)
    (hw : ∀ i, 0 ≤ w i) (herr : ∀ i, |x i - y i| ≤ ε) :
    |(∑ i, w i * x i) / max (∑ i, w i) 1 -
      (∑ i, w i * y i) / max (∑ i, w i) 1| ≤ ε := by
  have hd : 0 < max (∑ i, w i) 1 := lt_of_lt_of_le (by norm_num) (le_max_right _ _)
  rw [← sub_div, ← Finset.sum_sub_distrib]
  simp_rw [← mul_sub]
  rw [abs_div, abs_of_pos hd, div_le_iff₀ hd]
  calc
    |∑ i, w i * (x i - y i)| ≤ ∑ i, |w i * (x i - y i)| := Finset.abs_sum_le_sum_abs _ _
    _ ≤ ∑ i, w i * ε := by
      apply Finset.sum_le_sum
      intro i hi
      rw [abs_mul, abs_of_nonneg (hw i)]
      exact mul_le_mul_of_nonneg_left (herr i) (hw i)
    _ = ε * (∑ i, w i) := by rw [← Finset.sum_mul]; ring
    _ ≤ ε * max (∑ i, w i) 1 := mul_le_mul_of_nonneg_left (le_max_left _ _) hε

omit [DecidableEq V] in
theorem channelFeature_error (Q R : V → V → ℝ) (M : V → C → ℝ)
    (a b : C) (ε : ℝ) (hε : 0 ≤ ε)
    (hM0 : ∀ i c, 0 ≤ M i c) (hM1 : ∀ i c, M i c ≤ 1)
    (hsum : ∀ j, ∑ i, (Q i j - R i j) = 0)
    (herr : ∀ j, ∑ i, |Q i j - R i j| ≤ 2 * ε) :
    |channelFeature Q M a b - channelFeature R M a b| ≤ ε := by
  have event : ∀ j, |(∑ i, M i a * Q i j) - (∑ i, M i a * R i j)| ≤ ε := by
    intro j
    simpa only [← Finset.sum_sub_distrib, ← mul_sub] using
      event_error_of_l1 (fun i => Q i j) (fun i => R i j) (fun i => M i a) ε
        (hsum j) (fun i => hM0 i a) (fun i => hM1 i a) (herr j)
  have reorder : ∀ S : V → V → ℝ,
      (∑ i, ∑ j, M i a * S i j * M j b) = ∑ j, M j b * ∑ i, M i a * S i j := by
    intro S
    rw [Finset.sum_comm]
    apply Finset.sum_congr rfl
    intro j hj
    rw [Finset.mul_sum]
    apply Finset.sum_congr rfl
    intro i hi
    ring
  simpa only [channelFeature, reorder] using
    normalized_average_error (fun j => ∑ i, M i a * Q i j)
      (fun j => ∑ i, M i a * R i j) (fun j => M j b) ε hε (fun j => hM0 j b) event

/-- Full Frobenius error controls every localized initial state. -/
def frobeniusErrorSq (U W : Matrix V V ℂ) : ℝ :=
  ∑ j, ∑ i, Complex.normSq (U i j - W i j)

omit [DecidableEq V] in
theorem column_error_le_frobenius (U W : Matrix V V ℂ) (j : V) :
    (∑ i, Complex.normSq (U i j - W i j)) ≤ frobeniusErrorSq U W := by
  exact Finset.single_le_sum
    (fun k _ => Finset.sum_nonneg fun i _ => Complex.normSq_nonneg (U i k - W i k))
    (Finset.mem_univ j)

theorem compiler_channel_error (U W : Matrix V V ℂ)
    (hU : U.conjTranspose * U = 1) (hW : W.conjTranspose * W = 1)
    (M : V → C → ℝ) (a b : C) (ε : ℝ) (hε : 0 ≤ ε)
    (hM0 : ∀ i c, 0 ≤ M i c) (hM1 : ∀ i c, M i c ≤ 1)
    (herr : frobeniusErrorSq U W ≤ ε^2) :
    |channelFeature (quantumProb U) M a b - channelFeature (quantumProb W) M a b| ≤ ε := by
  apply channelFeature_error _ _ M a b ε hε hM0 hM1
  · intro j
    rw [Finset.sum_sub_distrib, quantumProb_column_sum U hU, quantumProb_column_sum W hW]
    ring
  · intro j
    exact probability_l1_of_amplitude_error (fun i => U i j) (fun i => W i j) ε hε
      (quantumProb_column_sum U hU j) (quantumProb_column_sum W hW j)
      ((column_error_le_frobenius U W j).trans herr)

theorem compiler_channel_error_normalized (U W : Matrix V V ℂ)
    (hU : U.conjTranspose * U = 1) (hW : W.conjTranspose * W = 1)
    (M : V → C → ℝ) (a b : C) (δ : ℝ) (hδ : 0 ≤ δ)
    (hM0 : ∀ i c, 0 ≤ M i c) (hM1 : ∀ i c, M i c ≤ 1)
    (herr : frobeniusErrorSq U W ≤ (Fintype.card V : ℝ) * δ^2) :
    |channelFeature (quantumProb U) M a b - channelFeature (quantumProb W) M a b| ≤
      Real.sqrt (Fintype.card V : ℝ) * δ := by
  apply compiler_channel_error U W hU hW M a b _
    (mul_nonneg (Real.sqrt_nonneg _) hδ) hM0 hM1
  simpa only [mul_pow, Real.sq_sqrt (Nat.cast_nonneg (Fintype.card V))] using herr

theorem coordinate_error_of_l1 (p q : V → ℝ) (ε : ℝ) (k : V)
    (hsum : ∑ i, (p i - q i) = 0) (herr : ∑ i, |p i - q i| ≤ 2 * ε) :
    |p k - q k| ≤ ε := by
  have h := event_error_of_l1 p q (fun i => if i = k then 1 else 0) ε hsum
    (by intro i; dsimp only; split_ifs <;> norm_num)
    (by intro i; dsimp only; split_ifs <;> norm_num) herr
  simpa [ite_mul] using h

theorem compiler_probability_entry_error (U W : Matrix V V ℂ)
    (hU : U.conjTranspose * U = 1) (hW : W.conjTranspose * W = 1)
    (ε : ℝ) (hε : 0 ≤ ε) (herr : frobeniusErrorSq U W ≤ ε^2) (i j : V) :
    |quantumProb U i j - quantumProb W i j| ≤ ε := by
  apply coordinate_error_of_l1 (fun k => quantumProb U k j) (fun k => quantumProb W k j) ε i
  · rw [Finset.sum_sub_distrib, quantumProb_column_sum U hU, quantumProb_column_sum W hW]
    ring
  · exact probability_l1_of_amplitude_error (fun k => U k j) (fun k => W k j) ε hε
      (quantumProb_column_sum U hU j) (quantumProb_column_sum W hW j)
      ((column_error_le_frobenius U W j).trans herr)

def returnFeature (Q : V → V → ℝ) (M : V → C → ℝ) (b : C) : ℝ :=
  (∑ i, M i b * Q i i) / max (∑ i, M i b) 1

def globalReturn (Q : V → V → ℝ) : ℝ :=
  (∑ i, Q i i) / max (Fintype.card V : ℝ) 1

theorem compiler_return_error (U W : Matrix V V ℂ)
    (hU : U.conjTranspose * U = 1) (hW : W.conjTranspose * W = 1)
    (M : V → C → ℝ) (b : C) (ε : ℝ) (hε : 0 ≤ ε)
    (hM0 : ∀ i, 0 ≤ M i b) (herr : frobeniusErrorSq U W ≤ ε^2) :
    |returnFeature (quantumProb U) M b - returnFeature (quantumProb W) M b| ≤ ε := by
  exact normalized_average_error (fun i => quantumProb U i i) (fun i => quantumProb W i i)
    (fun i => M i b) ε hε hM0 (fun i => compiler_probability_entry_error U W hU hW ε hε herr i i)

theorem compiler_globalReturn_error (U W : Matrix V V ℂ)
    (hU : U.conjTranspose * U = 1) (hW : W.conjTranspose * W = 1)
    (ε : ℝ) (hε : 0 ≤ ε) (herr : frobeniusErrorSq U W ≤ ε^2) :
    |globalReturn (quantumProb U) - globalReturn (quantumProb W)| ≤ ε := by
  simpa [globalReturn] using
    normalized_average_error (fun i => quantumProb U i i) (fun i => quantumProb W i i)
      (fun _ => 1) ε hε (fun _ => by norm_num)
      (fun i => compiler_probability_entry_error U W hU hW ε hε herr i i)

omit [Fintype V] [DecidableEq V] in
theorem quantumProb_phase (W : Matrix V V ℂ) (z : ℂ) (hz : Complex.normSq z = 1) :
    quantumProb (z • W) = quantumProb W := by
  funext i j
  simp [quantumProb, Matrix.smul_apply, smul_eq_mul, Complex.normSq_mul, hz]

theorem phase_column_unitary (W : Matrix V V ℂ) (hW : W.conjTranspose * W = 1)
    (z : ℂ) (hz : Complex.normSq z = 1) :
    (z • W).conjTranspose * (z • W) = 1 := by
  rw [Matrix.conjTranspose_smul, Matrix.smul_mul, Matrix.mul_smul, smul_smul, hW]
  have hscalar : star z * z = 1 := by
    change (starRingEnd ℂ) z * z = 1
    rw [← Complex.normSq_eq_conj_mul_self, hz]
    rfl
  rw [hscalar, one_smul]

theorem compiler_channel_error_phase (U W : Matrix V V ℂ)
    (hU : U.conjTranspose * U = 1) (hW : W.conjTranspose * W = 1)
    (z : ℂ) (hz : Complex.normSq z = 1)
    (M : V → C → ℝ) (a b : C) (ε : ℝ) (hε : 0 ≤ ε)
    (hM0 : ∀ i c, 0 ≤ M i c) (hM1 : ∀ i c, M i c ≤ 1)
    (herr : frobeniusErrorSq U (z • W) ≤ ε^2) :
    |channelFeature (quantumProb U) M a b - channelFeature (quantumProb W) M a b| ≤ ε := by
  simpa only [quantumProb_phase W z hz] using
    compiler_channel_error U (z • W) hU (phase_column_unitary W hW z hz)
      M a b ε hε hM0 hM1 herr

omit [Fintype V] [DecidableEq V] in
theorem standardized_feature_error (x y μ s ε : ℝ) (hs : 0 < s)
    (herr : |x - y| ≤ ε) :
    |(x - μ) / s - (y - μ) / s| ≤ ε / s := by
  have hid : (x - μ) / s - (y - μ) / s = (x - y) / s := by ring
  rw [hid, abs_div, abs_of_pos hs]
  exact div_le_div_of_nonneg_right herr (le_of_lt hs)

#print axioms standardized_feature_error
#print axioms quantumProb_phase
#print axioms phase_column_unitary
#print axioms compiler_channel_error_phase
#print axioms complexEnergy_eq_re
#print axioms laplacian_inner_energy
#print axioms compiler_channel_error_normalized
#print axioms coordinate_error_of_l1
#print axioms compiler_probability_entry_error
#print axioms compiler_return_error
#print axioms compiler_globalReturn_error
#print axioms normalized_laplacian_energy
#print axioms normalized_laplacian_energy_nonneg
#print axioms graphGenerator_hermitian
#print axioms graph_walk_unitary
#print axioms column_error_le_frobenius
#print axioms compiler_channel_error
#print axioms probability_l1_of_amplitude_error
#print axioms event_error_of_l1
#print axioms normalized_average_error
#print axioms channelFeature_error
#print axioms realEnergy_expand
#print axioms laplacian_real_energy
#print axioms laplacian_complex_energy
#print axioms laplacian_complex_energy_nonneg
#print axioms walk_unitary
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
