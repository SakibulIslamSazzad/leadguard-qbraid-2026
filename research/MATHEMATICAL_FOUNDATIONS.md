# Mathematical foundations of the molecular walk model

This derivation describes the ideal finite-dimensional model used by LeadGuard. It distinguishes mathematical consequences from numerical tests and empirical utility. Lean proof status is recorded separately; a written derivation is not automatically a machine-checked proof.

## Weighted graph and normalized generator

Let a molecule have n≥1 atoms. Let A be its real symmetric bond-order adjacency matrix, with nonnegative entries and zero diagonal. Define dᵢ=ΣⱼAᵢⱼ, D=diag(d), c=max(1,maxᵢdᵢ), and H=(D−A)/c. This is a graph generator, not the electronic Hamiltonian of the molecule.

Symmetry gives H†=H. For a complex vector x,

\[
x^\dagger Hx=\frac{1}{2c}\sum_{i,j}A_{ij}|x_i-x_j|^2\geq0.
\]

The equality follows by expanding the squared difference, exchanging i and j in one diagonal contribution, and using Aᵢⱼ=Aⱼᵢ. Also H1=0 because each row of D−A sums to zero. The extended Lean module checks the real and full complex energy identities, cancellation of the imaginary part, nonnegative energy for nonnegative A, and the positive-scale normalization. Using |xᵢ−xⱼ|²≤2(|xᵢ|²+|xⱼ|²) and dᵢ≤c gives x†Hx≤2‖x‖², hence the spectrum lies in [0,2]; that spectral bound remains a written derivation and a separate formal obligation. These results do not assert biological dynamics.

## Quantum evolution and localized probabilities

For real t, define U(t)=exp(−itH). Since H is Hermitian, U†(t)=exp(itH) and U†U=UU†=I. Define Qᵢⱼ(t)=|Uᵢⱼ(t)|²: column j is the position distribution from localized start |j⟩.

\[
Q_{ij}\geq0,\qquad\sum_iQ_{ij}=1,\qquad\sum_jQ_{ij}=1.
\]

The column and row identities follow from the diagonal entries of U†U and UU†. Thus Q is doubly stochastic. Lean now derives both unitary identities directly from the exponential of the Hermitian generator, and instantiates this result with the normalized graph Laplacian. Real symmetry of H additionally implies Uᵀ=U and Qᵀ=Q; those transpose consequences are written here but are not additional completed Lean declarations. These properties concern ideal matrices, not automatic facts about rounded matrices or compiled circuits.

For comparison, P(t)=exp(−tH), t≥0, is the classical diffusion semigroup. Nonnegative off-diagonal entries of −H and H1=0 give nonnegative, normalized diffusion probabilities; symmetry gives both row and column normalization. Quantum and diffusion summaries are compared using the same graph/channels, not different input information.

## Atom-property channels and absent channels

Let Mᵢₐ∈{0,1} indicate atom i's membership in channel a, and s_b=ΣⱼMⱼ_b. The implementation uses

\[
F_{ab}(t)=\frac{\sum_{i,j}M_{ia}Q_{ij}(t)M_{jb}}{\max(s_b,1)},\quad
R_b(t)=\frac{\sum_i M_{ib}Q_{ii}(t)}{\max(s_b,1)},\quad
g(t)=\frac{\operatorname{tr}Q(t)}n.
\]

Absent source channels have zero numerator and return zero. For a nonempty source channel, Fₐ_b averages the probability of ending in property a over its localized starts; R_b averages return probabilities. Each component is in [0,1]. Preparing all localized starts and averaging their measurement statistics is different from preparing one coherent channel superposition.

The first seven element channels partition the atoms. Aromatic and positive/negative-charge channels overlap those element channels. Consequently the full ten-channel F matrix need not have row or column sums one. Minimal counterexample: Q=[1] and M=[1,1] give F as the two-by-two all-ones matrix, whose channel sums are two. This is a mathematical overlap example, not an assertion that a one-atom molecule is aromatic. Summing only an exclusive atom-property partition restores normalization for nonempty source channels.

## Invariance to atom ordering

Let S be a permutation matrix. Under consistent atom reordering,

\[
H'=SHS^T,\quad U'=SUS^T,\quad Q'=SQS^T,\quad M'=SM.
\]

Source-channel counts are unchanged, and

\[
(M')^TQ'M'=M^TS^TSQS^TSM=M^TQM.
\]

Hence F, channel returns, global return and the count-based features are unchanged. The first Lean feature theorem proves this finite reindexing identity given consistently reindexed Q and M. It does not by itself prove the preceding matrix-exponential covariance theorem; that is a separate proof obligation.

## Explicit features and kernels

The walk feature vector concatenates 13 shared base features with 111 transfer/return summaries at each of times1,2,4, giving 346 coordinates. The chemical anchor uses eight descriptors. Fit each preprocessing transformation inside training folds and hold it fixed when defining prediction-time kernels.

For a fixed feature map ψ and γ>0, the Gaussian kernel is k(x,y)=exp(−γ‖ψ(x)−ψ(y)‖²). Its PSD property is a standard kernel result, not evidence that the quantum-derived map is informative. For symmetric PSD kernels K_C and K_Q and 0≤α≤1,

\[
K_\alpha=(1-\alpha)K_C+\alpha K_Q,
\qquad
z^TK_\alpha z=(1-\alpha)z^TK_Cz+\alpha z^TK_Qz\geq0.
\]

The initial Lean theorem establishes convex-mixture closure under explicit finite PSD assumptions. It does not establish the Gaussian kernel theorem or the PSD of every floating-point matrix emitted by Python. Alpha zero recovers the anchor and must remain an admissible choice. PSD validity does not imply improved prediction, calibration or assay efficiency.

## Padding and a numerical error bridge

Embed H as H⊕0 on m=2^ceil(log₂n) positions. Then U becomes U⊕I and ideal physical starts cannot leak into padding. The implementation verifies padding rather than discarding or renormalizing its outcomes.

For ideal unitaries U,V aligned by one global phase, if ‖U−V‖op≤ε, then each localized state's probability distributions obey

\[
\frac12\sum_i\big||U_{ij}|^2-|V_{ij}|^2\big|
\leq\tfrac12\|u_j-v_j\|_2(\|u_j\|_2+\|v_j\|_2)\leq\varepsilon.
\]

The probability of any binary atom-property event differs by at most that total variation distance, so the averaged channel/return summaries inherit the bound. The extended Lean module proves the amplitude-to-probability bound, its propagation through event and source averages, and a full Frobenius-residual-to-feature theorem. In the benchmark's normalization this gives a raw-summary bound √m·δ, with a separate proof for phase alignment and a fixed-scaling bound ε/s. The library operator-norm-to-column-error bridge remains unformalized. If V is not exactly unitary, the normalization assumptions and resulting bound must be adjusted; an independent unitarity residual test is not a proof of exact unitarity. See `ERROR_BOUND_DERIVATION.md` for assumptions, padding masks, measured tolerance mapping and remaining obligations.

## Mathematical and empirical claims remain separate

The Lean model uses exact real/complex arithmetic. Python eigendecomposition, QASM conversion and compilation use finite precision and need explicit checks against that model. Neither a mathematical proof of normalization nor a successful compiler equivalence check proves improved hERG prediction, clinical safety, hardware fidelity or speedup. The completed negative predictive result and incomplete resource criterion remain part of the research evidence.
