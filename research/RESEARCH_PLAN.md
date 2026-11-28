# LeadGuard research transition

Working title: **Formal Foundations and Reproducible Evaluation of Quantum Walk Molecular Kernels for hERG Liability**.

This extends the hackathon prototype into a methods and verification research project. The current evidence supports an exploratory benchmark and compiler-correctness study. It does not establish a predictive quantum increment, biological benefit or quantum speedup. Basic graph-walk and kernel facts are established mathematics; writing derivations or Lean proofs does not by itself establish research novelty.

## Research questions

1. Does a quantum-derived molecular feature contribution improve low-data hERG prediction beyond strong classical controls under scaffold/document shift? The completed frozen study did not satisfy its joint criterion; preserve that result.
2. Which mathematical properties of the implemented summaries and mixtures can be established independently of floating-point code? Initial targets are probability normalization under unitary assumptions, permutation invariance, channel interpretation and PSD-mixture closure.
3. How reliably does the software toolchain preserve those mathematical contracts? The completed ZX pilot retained 432 cases with 336 valid, 72 upstream parser failures and 24 final-verification failures. The separately versioned diagnostics distinguish import errors from higher-level compiler fidelity loss.

## Three evidence layers

| Layer | Evidence | What it does not establish |
|---|---|---|
| Mathematics | Written derivations and kernel-checked conditional Lean theorems | Accuracy of every Python/Qiskit implementation or biological relevance |
| Numerical contracts | Matrix, distribution, feature, layout and precision checks | A formal proof of the compiler or quantum hardware |
| Empirical evaluation | Frozen data, budgets, controls, predictions and complete outcomes | Universal superiority, clinical safety, prospective assay savings or speedup |

Formalize the mathematical model, not a conclusion that the quantum method must win. The paper should report the negative empirical findings and the software failure modes together with the verified mathematical scope.

## Planned paper structure

1. hERG lead-selection problem, assay heterogeneity and claim boundaries.
2. Prior work: graph kernels, quantum walks, kernel mixtures, active learning, ZX compilation and existing formalizations. Audit closest full texts/citations before a novelty claim.
3. Mathematical definitions and derivations, with explicit channel overlap and absent-channel handling.
4. Lean theorem statements, assumptions, trust/dependency audit and proof-to-implementation correspondence.
5. Dataset curation and the completed frozen empirical study, including every comparator and uncertainty limitation.
6. Compiler resource pilot and separately versioned import/fidelity diagnostics, preserving all failures.
7. Limitations, reproducibility artifacts and a prospective validation roadmap.

## Immediate mathematical milestones

- The foundation module covers Laplacian symmetry, zero row sums and the energy identity; exponential walk unitarity; probability normalization; channel reindexing; overlapping-channel interpretation; convex PSD-mixture closure; and Frobenius-error propagation to raw transfer and return summaries. A fixed-scale preprocessing bound records possible amplification. Exact completed declarations and assumptions are recorded in the theorem register and hashed build receipt.
- Next proof tier: a residual-aware bridge for nonunitary numerical matrices and the library operator-norm bridge, followed by covariance of evolution under atom permutations, padding equivalence, the spectral interval, and the Gaussian kernel theorem or a precise library dependency establishing it. Kernel/predictor perturbation requires a further argument.
- Keep every theorem's proof status in a register. Unfinished targets are plans, not verified claims. Do not use `sorry`, `admit` or new axioms to label a theorem complete.

## Empirical milestones

Localize the fidelity-losing higher-level compiler transformation before choosing a revised precision-preserving pipeline. Freeze and validate that pipeline before a new resource comparison. Any new predictive representation needs development validation and a fresh assay-compatible holdout because the current holdout is consumed. Do not retune on its results.

## Team and project organization

Sakib Sazzad leads the current team. The user reports that Asif Iqbal accepted the repository collaborator invitation. This records the collaboration update, not a verified account handle, authorship agreement or startup eligibility decision. The research track can proceed independently of hackathon eligibility; a hackathon entry still needs the organizers' eligibility requirements satisfied.

Keep the private GitHub repository and requested Drive project folder as delivery locations. Lean/compiler/dependency caches are reproducible tooling, not research evidence to silently mix with the frozen experiments. Pin the Lean/mathlib versions, save build logs and theorem/source hashes, and distinguish archived runtime files from portable project source.
