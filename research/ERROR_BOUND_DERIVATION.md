# From compiler residuals to molecular summaries

This note states the exact contracts represented by the Lean theorems in `formal/Foundations.lean`. Completion is established by the successful build receipt and theorem register, not by this prose alone.

## Laplacian energy

For finite real symmetric A, let L = diag(A1) − A. Expanding and interchanging i,j in one diagonal contribution gives

\[
x^\dagger Lx = \frac12\sum_{i,j} A_{ij}|x_i-x_j|^2.
\]

The complex inner product has zero imaginary part by symmetry. If A has nonnegative entries, the energy is nonnegative. With c>0, division gives

\[
x^\dagger (L/c)x = \frac1{2c}\sum_{i,j}A_{ij}|x_i-x_j|^2\ge0.
\]

The formal identity does not require zero diagonal: diagonal self-loop contributions cancel. It proves nonnegative quadratic energy; it does not yet prove the spectral interval [0,2]. `graphGenerator` embeds the real L/c entrywise into complex matrices. Its Hermitian property is proved for every real c; the energy's nonnegativity after scaling uses c>0.

## Walk evolution

For H†=H and real t, B=−itH satisfies B†=−B. The matrix exponential commutes with conjugate transpose. Since B and −B commute,

\[
U(t)^\dagger U(t)=e^{-B}e^B=e^0=I,
\qquad U(t)U(t)^\dagger=I.
\]

Lean derives both identities for `walk`, and then instantiates them with `graphGenerator`. Together with the earlier normalization theorems, this establishes normalized localized-start probabilities for the ideal walk. It does not identify a floating-point eigendecomposition with the exact matrix exponential.

## Amplitude error and measurement error

Let u,v be normalized complex state vectors and suppose Σᵢ|uᵢ−vᵢ|²≤ε² with ε≥0. Put aᵢ=||uᵢ|−|vᵢ|| and bᵢ=|uᵢ|+|vᵢ|. The reverse triangle inequality and normalization give

\[
\sum_i a_i^2\le\varepsilon^2,\qquad
\sum_i b_i^2\le2\sum_i(|u_i|^2+|v_i|^2)=4.
\]

Cauchy–Schwarz therefore yields

\[
\sum_i\big||u_i|^2-|v_i|^2\big|
=\sum_i a_i b_i\le2\varepsilon.
\]

Thus total variation is at most ε. For any event weights 0≤wᵢ≤1 and p,q of equal total mass, the sharper event inequality is

\[
\left|\sum_i w_i(p_i-q_i)\right|
\le\frac12\sum_i|p_i-q_i|\le\varepsilon.
\]

It follows by summing the pointwise upper/lower bounds on 2wᵢ(pᵢ−qᵢ). Overlapping atom-property channels are permitted; each individual event is bounded, without incorrectly treating all channels as an exclusive partition.

## Compiler matrices and features

Let U be the ideal padded unitary and W the compiled unitary after one global-phase alignment. Define E²=ΣⱼΣᵢ|Uᵢⱼ−Wᵢⱼ|², the squared Frobenius residual. Each column's squared error is at most E². Hence E≤ε suffices for the preceding bound for every localized start.

For source weights wⱼ≥0, division by max(Σⱼwⱼ,1) cannot amplify a uniform error. Consequently every individual channel-transfer coordinate, channel-return coordinate, and averaged return coordinate differs by at most ε. Absent channels remain covered by the max-denominator formula. A separate theorem proves that multiplication by a unit-modulus scalar leaves probabilities unchanged and preserves column unitarity, so the transfer bound also applies to the original compiled W when its residual was phase aligned.

The benchmark reports δ=E/√m for the full padded matrix dimension m. Therefore the certified sufficient bound is

\[
|F_{ab}(U)-F_{ab}(W)|\le \sqrt m\,\delta.
\]

`compiler_channel_error_normalized` checks this conversion explicitly. The return bounds use the same full Frobenius hypothesis. Use m=2^ceil(log₂n), rather than the unpadded atom count, when converting the benchmark's normalized residual.

Physical atom channels have zero weights on padding. For a physical-only global return, use a nonnegative physical-atom mask in `returnFeature`; its bound is `compiler_return_error`. The separate `globalReturn` definition averages all indices in its type. Do not confuse its full-space average with a physical-only average on a padded space. No measurement outcomes are discarded and renormalized in these bounds.

The frozen `zx_verify_matrix.py` uses exactly this normalized Frobenius definition, phase-aligns by the full-matrix overlap, and calculates the same physical-block transfer/return summaries. Its frozen Frobenius threshold is 10⁻⁸. On the pilot's 5- and 6-qubit matrices (m=32,64), the conditional raw-feature bounds are approximately 5.657×10⁻⁸ and 8×10⁻⁸. This explains the relationship between residual and feature checks; it neither changes the existing thresholds nor converts a failed case into a passing case. The script's numerical unitarity tolerances remain numerical tests, not proofs of the theorem's exact hypotheses.

## Preprocessing and remaining limits

These are bounds on raw summaries. For a fixed fitted scale s>0 and mean μ,

\[
\left|\frac{x-\mu}s-\frac{y-\mu}s\right|\le\frac\varepsilon s.
\]

`standardized_feature_error` proves the amplification factor. Fit and freeze the preprocessing on training data; the proof does not license refitting it on test or compiled features. Propagation through a complete scaled feature vector, Gaussian kernel, fitted predictor, or acquisition decision requires additional bounds and is not claimed here.

The sharper inequality based directly on the spectral/operator norm is compatible with the amplitude argument, but the library-level operator-norm-to-column-error bridge is not yet formalized. The proved matrix-to-feature result uses the explicit full Frobenius sum above.

The matrix theorems assume exact column unitarity, and event bounds use exact equality of probability mass. A floating-point matrix passing a tolerance test does not satisfy those equations by proof. With nonunitary approximations, retain explicit norm and mass residuals rather than applying the exact-unitary bound unconditionally. These results do not prove the compiler correct or change the frozen empirical conclusions.
