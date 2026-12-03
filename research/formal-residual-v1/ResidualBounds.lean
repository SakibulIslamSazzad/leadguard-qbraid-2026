import Foundations

open scoped BigOperators
noncomputable section

namespace LeadGuard.Residual
variable {V C : Type*} [Fintype V] [DecidableEq V]

omit [DecidableEq V] in
theorem product_sum_bound (f g : V → ℝ) (a b : ℝ) (ha : 0 ≤ a) (hb : 0 ≤ b)
    (hf : ∑ i, (f i)^2 ≤ a^2) (hg : ∑ i, (g i)^2 ≤ b^2) :
    ∑ i, f i * g i ≤ a * b := by
  have hc := Finset.sum_mul_sq_le_sq_mul_sq Finset.univ f g
  have hs : (∑ i, f i * g i)^2 ≤ a^2 * b^2 :=
    hc.trans (mul_le_mul hf hg (Finset.sum_nonneg fun _ _ => sq_nonneg _) (sq_nonneg _))
  apply (le_abs_self _).trans
  apply (sq_le_sq₀ (abs_nonneg _) (mul_nonneg ha hb)).mp
  simpa only [sq_abs, mul_pow] using hs

omit [DecidableEq V] in
theorem probability_l1_general (u v : V → ℂ) (ε a b : ℝ)
    (hε : 0 ≤ ε) (ha : 0 ≤ a) (hb : 0 ≤ b)
    (hu : ∑ i, Complex.normSq (u i) ≤ a^2)
    (hv : ∑ i, Complex.normSq (v i) ≤ b^2)
    (herr : ∑ i, Complex.normSq (u i - v i) ≤ ε^2) :
    ∑ i, |Complex.normSq (u i) - Complex.normSq (v i)| ≤ ε * (a + b) := by
  have point : ∀ i, |Complex.normSq (u i) - Complex.normSq (v i)| ≤
      ‖u i - v i‖ * ‖u i‖ + ‖u i - v i‖ * ‖v i‖ := by
    intro i
    rw [Complex.normSq_eq_norm_sq, Complex.normSq_eq_norm_sq, sq_sub_sq, abs_mul,
      abs_of_nonneg (add_nonneg (norm_nonneg _) (norm_nonneg _))]
    calc
      (‖u i‖ + ‖v i‖) * |‖u i‖ - ‖v i‖| ≤
          (‖u i‖ + ‖v i‖) * ‖u i - v i‖ :=
        mul_le_mul_of_nonneg_left (abs_norm_sub_norm_le _ _) (add_nonneg (norm_nonneg _) (norm_nonneg _))
      _ = _ := by ring
  have hu' : ∑ i, ‖u i‖^2 ≤ a^2 := by simpa only [← Complex.normSq_eq_norm_sq] using hu
  have hv' : ∑ i, ‖v i‖^2 ≤ b^2 := by simpa only [← Complex.normSq_eq_norm_sq] using hv
  have he' : ∑ i, ‖u i - v i‖^2 ≤ ε^2 := by simpa only [← Complex.normSq_eq_norm_sq] using herr
  calc
    _ ≤ ∑ i, (‖u i - v i‖ * ‖u i‖ + ‖u i - v i‖ * ‖v i‖) := Finset.sum_le_sum fun i _ => point i
    _ = (∑ i, ‖u i - v i‖ * ‖u i‖) + ∑ i, ‖u i - v i‖ * ‖v i‖ := Finset.sum_add_distrib
    _ ≤ ε * a + ε * b := add_le_add
      (product_sum_bound _ _ ε a hε ha he' hu') (product_sum_bound _ _ ε b hε hb he' hv')
    _ = _ := by ring

omit [DecidableEq V] in
theorem event_error_unequal_mass (p q w : V → ℝ) (L r : ℝ)
    (hw0 : ∀ i, 0 ≤ w i) (hw1 : ∀ i, w i ≤ 1)
    (hL : ∑ i, |p i - q i| ≤ L) (hr : |∑ i, (p i - q i)| ≤ r) :
    |∑ i, w i * (p i - q i)| ≤ (L + r) / 2 := by
  have upper : ∀ i, 2 * (w i * (p i - q i)) ≤ |p i - q i| + (p i - q i) := by
    intro i
    by_cases h : 0 ≤ p i - q i
    · rw [abs_of_nonneg h]
      nlinarith [mul_nonneg (sub_nonneg.mpr (hw1 i)) h]
    · have hn := le_of_not_ge h
      rw [abs_of_nonpos hn]
      nlinarith [mul_nonpos_of_nonneg_of_nonpos (hw0 i) hn]
  have lower : ∀ i, -|p i - q i| + (p i - q i) ≤ 2 * (w i * (p i - q i)) := by
    intro i
    by_cases h : 0 ≤ p i - q i
    · rw [abs_of_nonneg h]
      nlinarith [mul_nonneg (hw0 i) h]
    · have hn := le_of_not_ge h
      rw [abs_of_nonpos hn]
      nlinarith [mul_nonpos_of_nonneg_of_nonpos (sub_nonneg.mpr (hw1 i)) hn]
  have hu := Finset.sum_le_sum (fun i (_ : i ∈ Finset.univ) => upper i)
  have hl := Finset.sum_le_sum (fun i (_ : i ∈ Finset.univ) => lower i)
  simp only [← Finset.mul_sum, Finset.sum_add_distrib, Finset.sum_neg_distrib] at hu hl
  have hm := abs_le.mp hr
  exact abs_le.mpr ⟨by linarith, by linarith⟩

def gramResidualSq (U : Matrix V V ℂ) : ℝ := frobeniusErrorSq (U.conjTranspose * U) 1

omit [DecidableEq V] in
theorem frobeniusErrorSq_nonneg (U W : Matrix V V ℂ) : 0 ≤ frobeniusErrorSq U W :=
  Finset.sum_nonneg fun _ _ => Finset.sum_nonneg fun _ _ => Complex.normSq_nonneg _

theorem gramResidualSq_nonneg (U : Matrix V V ℂ) : 0 ≤ gramResidualSq U := frobeniusErrorSq_nonneg _ _

theorem column_mass_residual (U : Matrix V V ℂ) (η : ℝ) (hη : 0 ≤ η)
    (herr : gramResidualSq U ≤ η^2) (j : V) :
    |(∑ i, Complex.normSq (U i j)) - 1| ≤ η := by
  have hentry : Complex.normSq ((U.conjTranspose * U) j j - (1 : Matrix V V ℂ) j j) ≤ gramResidualSq U := by
    apply le_trans (Finset.single_le_sum
      (fun i _ => Complex.normSq_nonneg ((U.conjTranspose * U) i j - (1 : Matrix V V ℂ) i j)) (Finset.mem_univ j))
    exact column_error_le_frobenius (U.conjTranspose * U) 1 j
  have hre : ((U.conjTranspose * U) j j - (1 : Matrix V V ℂ) j j).re =
      (∑ i, Complex.normSq (U i j)) - 1 := by
    simp [Matrix.mul_apply, Complex.mul_re, Complex.normSq_apply]
  have hs := Complex.re_sq_le_normSq ((U.conjTranspose * U) j j - (1 : Matrix V V ℂ) j j)
  rw [hre] at hs
  have hb : ((∑ i, Complex.normSq (U i j)) - 1)^2 ≤ η^2 := by
    nlinarith [hentry.trans herr]
  apply (sq_le_sq₀ (abs_nonneg _) hη).mp
  simpa only [sq_abs] using hb

def errorBudget (ε ηU ηW : ℝ) : ℝ :=
  (ε * (Real.sqrt (1 + ηU) + Real.sqrt (1 + ηW)) + ηU + ηW) / 2

theorem errorBudget_nonneg (ε ηU ηW : ℝ) (hε : 0 ≤ ε) (hu : 0 ≤ ηU) (hw : 0 ≤ ηW) :
    0 ≤ errorBudget ε ηU ηW := by
  unfold errorBudget
  exact div_nonneg (add_nonneg (add_nonneg
    (mul_nonneg hε (add_nonneg (Real.sqrt_nonneg _) (Real.sqrt_nonneg _))) hu) hw) (by norm_num)

theorem residual_event_bound (U W : Matrix V V ℂ) (ε ηU ηW : ℝ)
    (hε : 0 ≤ ε) (hu : 0 ≤ ηU) (hw : 0 ≤ ηW)
    (he : frobeniusErrorSq U W ≤ ε^2)
    (hU : gramResidualSq U ≤ ηU^2) (hW : gramResidualSq W ≤ ηW^2)
    (w : V → ℝ) (hw0 : ∀ i, 0 ≤ w i) (hw1 : ∀ i, w i ≤ 1) (j : V) :
    |∑ i, w i * (quantumProb U i j - quantumProb W i j)| ≤ errorBudget ε ηU ηW := by
  have massU := column_mass_residual U ηU hu hU j
  have massW := column_mass_residual W ηW hw hW j
  have upperU : (∑ i, Complex.normSq (U i j)) ≤ (Real.sqrt (1 + ηU))^2 := by
    rw [Real.sq_sqrt (by linarith : 0 ≤ 1 + ηU)]
    linarith [(abs_le.mp massU).2]
  have upperW : (∑ i, Complex.normSq (W i j)) ≤ (Real.sqrt (1 + ηW))^2 := by
    rw [Real.sq_sqrt (by linarith : 0 ≤ 1 + ηW)]
    linarith [(abs_le.mp massW).2]
  have l1 := probability_l1_general (fun i => U i j) (fun i => W i j) ε
    (Real.sqrt (1 + ηU)) (Real.sqrt (1 + ηW)) hε (Real.sqrt_nonneg _) (Real.sqrt_nonneg _)
    upperU upperW ((column_error_le_frobenius U W j).trans he)
  have mass : |∑ i, (quantumProb U i j - quantumProb W i j)| ≤ ηU + ηW := by
    simp only [Finset.sum_sub_distrib, quantumProb]
    have hid : (∑ i, Complex.normSq (U i j)) - (∑ i, Complex.normSq (W i j)) =
        ((∑ i, Complex.normSq (U i j)) - 1) - ((∑ i, Complex.normSq (W i j)) - 1) := by ring
    rw [hid]
    exact (abs_sub _ _).trans (add_le_add massU massW)
  have bound := event_error_unequal_mass (fun i => quantumProb U i j) (fun i => quantumProb W i j) w
    (ε * (Real.sqrt (1 + ηU) + Real.sqrt (1 + ηW))) (ηU + ηW) hw0 hw1 l1 mass
  convert bound using 1 <;> unfold errorBudget <;> ring

theorem residual_channel_bound (U W : Matrix V V ℂ) (ε ηU ηW : ℝ)
    (hε : 0 ≤ ε) (hu : 0 ≤ ηU) (hw : 0 ≤ ηW)
    (he : frobeniusErrorSq U W ≤ ε^2)
    (hU : gramResidualSq U ≤ ηU^2) (hW : gramResidualSq W ≤ ηW^2)
    (M : V → C → ℝ) (a b : C) (hM0 : ∀ i c, 0 ≤ M i c) (hM1 : ∀ i c, M i c ≤ 1) :
    |channelFeature (quantumProb U) M a b - channelFeature (quantumProb W) M a b| ≤ errorBudget ε ηU ηW := by
  have events : ∀ j, |(∑ i, M i a * quantumProb U i j) - (∑ i, M i a * quantumProb W i j)| ≤ errorBudget ε ηU ηW := by
    intro j
    simpa only [← Finset.sum_sub_distrib, ← mul_sub] using
      residual_event_bound U W ε ηU ηW hε hu hw he hU hW (fun i => M i a)
        (fun i => hM0 i a) (fun i => hM1 i a) j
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
    normalized_average_error (fun j => ∑ i, M i a * quantumProb U i j)
      (fun j => ∑ i, M i a * quantumProb W i j) (fun j => M j b)
      (errorBudget ε ηU ηW) (errorBudget_nonneg ε ηU ηW hε hu hw) (fun j => hM0 j b) events

theorem residual_probability_entry_bound (U W : Matrix V V ℂ) (ε ηU ηW : ℝ)
    (hε : 0 ≤ ε) (hu : 0 ≤ ηU) (hw : 0 ≤ ηW)
    (he : frobeniusErrorSq U W ≤ ε^2)
    (hU : gramResidualSq U ≤ ηU^2) (hW : gramResidualSq W ≤ ηW^2) (i j : V) :
    |quantumProb U i j - quantumProb W i j| ≤ errorBudget ε ηU ηW := by
  have h := residual_event_bound U W ε ηU ηW hε hu hw he hU hW
    (fun k => if k = i then 1 else 0)
    (by intro k; dsimp only; split_ifs <;> norm_num)
    (by intro k; dsimp only; split_ifs <;> norm_num) j
  simpa [ite_mul] using h

theorem residual_return_bound (U W : Matrix V V ℂ) (ε ηU ηW : ℝ)
    (hε : 0 ≤ ε) (hu : 0 ≤ ηU) (hw : 0 ≤ ηW)
    (he : frobeniusErrorSq U W ≤ ε^2)
    (hU : gramResidualSq U ≤ ηU^2) (hW : gramResidualSq W ≤ ηW^2)
    (M : V → C → ℝ) (b : C) (hM0 : ∀ i, 0 ≤ M i b) :
    |returnFeature (quantumProb U) M b - returnFeature (quantumProb W) M b| ≤ errorBudget ε ηU ηW := by
  exact normalized_average_error _ _ (fun i => M i b) _
    (errorBudget_nonneg ε ηU ηW hε hu hw) hM0
    (fun i => residual_probability_entry_bound U W ε ηU ηW hε hu hw he hU hW i i)

theorem residual_globalReturn_bound (U W : Matrix V V ℂ) (ε ηU ηW : ℝ)
    (hε : 0 ≤ ε) (hu : 0 ≤ ηU) (hw : 0 ≤ ηW)
    (he : frobeniusErrorSq U W ≤ ε^2)
    (hU : gramResidualSq U ≤ ηU^2) (hW : gramResidualSq W ≤ ηW^2) :
    |globalReturn (quantumProb U) - globalReturn (quantumProb W)| ≤ errorBudget ε ηU ηW := by
  simpa [globalReturn] using normalized_average_error (fun i => quantumProb U i i)
    (fun i => quantumProb W i i) (fun _ => 1) _ (errorBudget_nonneg ε ηU ηW hε hu hw)
    (fun _ => by norm_num)
    (fun i => residual_probability_entry_bound U W ε ηU ηW hε hu hw he hU hW i i)

theorem gram_phase_invariant (W : Matrix V V ℂ) (z : ℂ) (hz : Complex.normSq z = 1) :
    gramResidualSq (z • W) = gramResidualSq W := by
  have hg : (z • W).conjTranspose * (z • W) = W.conjTranspose * W := by
    rw [Matrix.conjTranspose_smul, Matrix.smul_mul, Matrix.mul_smul, smul_smul]
    have hs : star z * z = 1 := by
      change (starRingEnd ℂ) z * z = 1
      rw [← Complex.normSq_eq_conj_mul_self, hz]
      rfl
    rw [hs, one_smul]
  simp only [gramResidualSq, hg]

theorem residual_channel_phase_bound (U W : Matrix V V ℂ) (z : ℂ) (hz : Complex.normSq z = 1)
    (ε ηU ηW : ℝ) (hε : 0 ≤ ε) (hu : 0 ≤ ηU) (hw : 0 ≤ ηW)
    (he : frobeniusErrorSq U (z • W) ≤ ε^2)
    (hU : gramResidualSq U ≤ ηU^2) (hW : gramResidualSq W ≤ ηW^2)
    (M : V → C → ℝ) (a b : C) (hM0 : ∀ i c, 0 ≤ M i c) (hM1 : ∀ i c, M i c ≤ 1) :
    |channelFeature (quantumProb U) M a b - channelFeature (quantumProb W) M a b| ≤ errorBudget ε ηU ηW := by
  have hW' : gramResidualSq (z • W) ≤ ηW^2 := by simpa only [gram_phase_invariant W z hz] using hW
  simpa only [quantumProb_phase W z hz] using
    residual_channel_bound U (z • W) ε ηU ηW hε hu hw he hU hW' M a b hM0 hM1

theorem exact_unitary_budget (ε : ℝ) : errorBudget ε 0 0 = ε := by
  simp [errorBudget]
  ring

theorem residual_channel_normalized_bound (U W : Matrix V V ℂ) (z : ℂ) (hz : Complex.normSq z = 1)
    (δ ρU ρW : ℝ) (hd : 0 ≤ δ) (hu : 0 ≤ ρU) (hw : 0 ≤ ρW)
    (he : frobeniusErrorSq U (z • W) ≤ (Fintype.card V : ℝ) * δ^2)
    (hU : gramResidualSq U ≤ (Fintype.card V : ℝ) * ρU^2)
    (hW : gramResidualSq W ≤ (Fintype.card V : ℝ) * ρW^2)
    (M : V → C → ℝ) (a b : C) (hM0 : ∀ i c, 0 ≤ M i c) (hM1 : ∀ i c, M i c ≤ 1) :
    |channelFeature (quantumProb U) M a b - channelFeature (quantumProb W) M a b| ≤
      errorBudget (Real.sqrt (Fintype.card V : ℝ) * δ)
        (Real.sqrt (Fintype.card V : ℝ) * ρU) (Real.sqrt (Fintype.card V : ℝ) * ρW) := by
  apply residual_channel_phase_bound U W z hz _ _ _
    (mul_nonneg (Real.sqrt_nonneg _) hd) (mul_nonneg (Real.sqrt_nonneg _) hu)
    (mul_nonneg (Real.sqrt_nonneg _) hw)
  · simpa only [mul_pow, Real.sq_sqrt (Nat.cast_nonneg (Fintype.card V))] using he
  · simpa only [mul_pow, Real.sq_sqrt (Nat.cast_nonneg (Fintype.card V))] using hU
  · simpa only [mul_pow, Real.sq_sqrt (Nat.cast_nonneg (Fintype.card V))] using hW
  · exact hM0
  · exact hM1

#print axioms residual_channel_normalized_bound
#print axioms product_sum_bound
#print axioms probability_l1_general
#print axioms event_error_unequal_mass
#print axioms frobeniusErrorSq_nonneg
#print axioms gramResidualSq_nonneg
#print axioms column_mass_residual
#print axioms errorBudget_nonneg
#print axioms residual_event_bound
#print axioms residual_channel_bound
#print axioms residual_probability_entry_bound
#print axioms residual_return_bound
#print axioms residual_globalReturn_bound
#print axioms gram_phase_invariant
#print axioms residual_channel_phase_bound
#print axioms exact_unitary_budget
end LeadGuard.Residual
