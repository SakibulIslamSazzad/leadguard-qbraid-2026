# Lean mathematical foundations

`Foundations.lean` describes ideal finite matrices and real-valued kernel formulas. The theorem register records exact assumptions and the successful build receipt identifies the checked source. This extension covers the Laplacian energy identity, matrix-exponential walk unitarity, and Frobenius-residual bounds on raw transfer and return summaries. See `../ERROR_BOUND_DERIVATION.md` for the derivation and its limits. It does not verify the entire prediction or compiler implementation.

## Pinned dependencies

- Lean4.19.0, official release commit `6caaee842e94` (full version recorded by the build).
- mathlib tag v4.19.0, commit `c44e0c8ee63ca166450922a373c7409c5d26b00b`.
- The exact mathlib transitive dependency lock is `mathlib-lake-manifest.json`.

This compatible version pair is deliberately pinned for reproducibility; it is not claimed to be the latest release. Mathlib is obtained from its official repository. Use Lean's official installation instructions if installing separately: https://lean-lang.org/install/.

## Recheck

In a checkout of the pinned mathlib commit, fetch the compiled cache for the imports used in the source:

```powershell
lake exe cache get Mathlib/Data/Complex/BigOperators.lean Mathlib/Data/Matrix/Mul.lean Mathlib/LinearAlgebra/Matrix/Hermitian.lean Mathlib/Tactic/Ring.lean Mathlib/Tactic/Linarith.lean Mathlib/Tactic/NormNum.lean Mathlib/Analysis/Normed/Algebra/MatrixExponential.lean Mathlib/Analysis/Complex/Basic.lean Mathlib/Algebra/Order/BigOperators/Ring/Finset.lean
```

Then run the verifier, supplying the mathlib checkout and matching Lean bin directory:

```powershell
.\verify.ps1 -MathlibRoot 'C:\path\to\mathlib' -LeanBin 'C:\path\to\lean-4.19.0-windows\bin'
```

The script checks versions, clean tracked mathlib source and the dependency lock, invokes Lean to emit an `.olean`, and rejects unfinished proofs/custom axiom declarations or `sorryAx` in the theorem audit. Every declared theorem must have an axiom-audit entry. A successful run writes `build/verification.json` with hashes of the source, verifier, dependency lock, Lean executable, log and binary. The distributed `verification/` folder records the checked run. Standard Lean/mathlib logical dependencies such as propositional extensionality, quotient soundness and classical choice are disclosed rather than described as an axiom-free foundation.

The recorded build log, source hashes and binary hash identify the checked artifact. Tactics generate proof terms checked by Lean; the proofs are not outcomes inferred from passing Python tests. Conversely, Lean does not establish that floating-point eigendecomposition, QASM conversion, Qiskit or the experimental labels implement the exact model perfectly.

Toolchains, mathlib source and dependency caches live outside the research source folder. They are reproducible tooling and are not committed to GitHub. Regenerate `build/` when checking proofs at another location. Never edit frozen empirical artifacts to make them agree with a proof.

The error bounds assume exact column unitarity and fixed preprocessing. A finite tolerance test does not establish those exact equations for a numerical implementation. The proved residual-to-feature bridge uses the full Frobenius sum, with an explicit sqrt(m) conversion for the benchmark's normalized residual; the library-level spectral/operator-norm bridge remains open. A physical-only return on a padded space uses a physical-atom mask, not the full-space `globalReturn` average. Gaussian-kernel PSD, the spectral interval, padding equivalence and perturbation through the fitted predictor remain listed as separate obligations.
