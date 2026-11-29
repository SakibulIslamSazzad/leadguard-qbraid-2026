# Consequential mathematical gap and proposed contract

The most consequential near-term gap is **a residual-aware matrix-to-feature theorem tied to the actual verifier metrics**. This is a proof/implementation obligation, not a claim that a new open mathematical problem has been discovered. The current 36-theorem module is unchanged and remains the checked milestone.

## Why this gap matters

`compiler_channel_error` assumes U†U=W†W=I exactly. `zx_verify_matrix.py` instead accepts finite normalized Frobenius residuals for both matrices. Treating a numerical tolerance test as exact unitarity would apply the theorem outside its assumptions. The Lean module also uses exact reals/complexes; no proof currently certifies the floating-point residual estimates themselves.

The second major gap is downstream: bounded raw summaries do not automatically imply unchanged scaled features, RBF kernels, classifier scores or acquisition choices. The Lean fixed-scale lemma addresses one scalar scaling step only. Finally, the CPU feature code used by the frozen learning study is separate from the compiled pilot. There is no executed end-to-end compiled-feature predictive experiment to retroactively certify.

## Written residual-aware bound — not yet Lean checked

Let U,W be arbitrary finite complex m×m matrices. Phase-align W once by z with |z|=1, and set

\[
\epsilon=\|U-zW\|_F,\qquad
\eta_U=\|U^\dagger U-I\|_F,\qquad
\eta_W=\|W^\dagger W-I\|_F.
\]

Each localized column satisfies ||u||²≤1+η_U, ||w||²≤1+η_W and ||u−zw||≤ε. Reverse triangle inequality and Cauchy–Schwarz give

\[
\frac12\sum_i\big||u_i|^2-|w_i|^2\big|
\le\frac\epsilon2\left(\sqrt{1+\eta_U}+\sqrt{1+\eta_W}\right).
\]

The column probability masses can differ; their absolute difference is at most η_U+η_W. For any atom-property event 0≤a_i≤1, positive/negative-part decomposition gives

\[
\left|\sum_i a_i(p_i-q_i)\right|
\le\tfrac12\left(\sum_i|p_i-q_i|+\left|\sum_i(p_i-q_i)\right|\right).
\]

Therefore a sufficient uniform raw-summary bound is

\[
B=\frac{\epsilon(\sqrt{1+\eta_U}+\sqrt{1+\eta_W})+\eta_U+\eta_W}{2}.
\]

Nonnegative source averaging with denominator max(source count,1) cannot increase B. Transfer, channel-return and physical-mask global-return summaries inherit it without discarding or renormalizing padding outcomes. At η_U=η_W=0 it reduces to the already checked exact-unitary bound B=ε.

The frozen verifier reports δ=ε/√m, ρ_U=η_U/√m and ρ_W=η_W/√m. Substitute ε=√mδ and η=√mρ; use the padded matrix dimension m. This formula uses Frobenius norms throughout; no spectral/operator-norm bridge is silently assumed. The half-L1 quantity for unequal masses is not a distance between normalized probability distributions.

**Status:** algebraic derivation proposed for independent review and Lean formalization. It is not in the checked theorem register, not a new acceptance rule and not used to rescue failed benchmark cases. A rigorous numerical certificate additionally needs certified upper bounds or rounding-error allowances for the norm calculations.

## Next formalization milestones, in order

1. Generalize the event lemma to unequal mass, then generalize normalized-state Cauchy–Schwarz and prove the residual-aware matrix bound above.
2. Prove physical masks/padding correspondence and map each mathematical summary to `al_features.py` and `zx_verify_matrix.py`; distinguish exact semantics from tested floating-point implementation.
3. For frozen positive scales s_k, propagate B_k to B_k/s_k and then to a full vector bound. Prove an RBF perturbation bound and a fixed-SVM score bound. A margin larger than the score bound can certify stability of a fixed prediction.
4. Treat a refitted classifier or greedy acquisition policy separately. Acquisition rankings can change discontinuously at near ties; a fixed-predictor bound does not establish trajectory stability. A new compiled-feature evaluation needs a separately frozen study and fresh holdout.

The spectral interval, Gaussian-kernel PSD and evolution covariance remain useful library obligations, but closing them first would not resolve the exact-versus-numerical mismatch that directly affects the current compiler evidence.
