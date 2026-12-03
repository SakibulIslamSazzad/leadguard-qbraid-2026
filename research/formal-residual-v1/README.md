# Residual-aware matrix-to-feature bounds v1

This additive module imports the unchanged 36-theorem foundation and checks 16 further theorems (52 total across the modules). It closes the exact-unitarity assumption gap for raw molecular summaries. It does not certify floating-point norms, executable compiler/Python semantics, or downstream fitted-model/acquisition stability.

For arbitrary finite complex U,W, unit phase z, and nonnegative bounds with

`sum |U-zW|² <= epsilon²`, `sum |U†U-I|² <= eta_U²`, `sum |W†W-I|² <= eta_W²`,

the phase-aligned transfer error is at most

`B = (epsilon * (sqrt(1+eta_U)+sqrt(1+eta_W)) + eta_U + eta_W) / 2`.

The event, singleton, channel-return and all-index global-return variants are checked. A physical-only return on a padded space uses a zero-on-padding source mask in the return theorem. The normalized transfer theorem explicitly converts normalized Frobenius metrics using the full finite index cardinality. The source averages use max(sum weights,1), covering absent channels; overlapping channels are permitted individually. Both matrices may be nonunitary, including singular matrices.

## Reproduce

Use the pinned Lean4.19.0/mathlib4.19.0 environment from `../formal/README.md`. First run that foundation verifier to regenerate its unchanged `build/Foundations.olean`. Then, from this folder:

```powershell
.\verify.ps1 -MathlibRoot 'C:\path\to\mathlib' -LeanBin 'C:\path\to\lean-4.19.0-windows\bin'
```

The verifier checks the original source against its archived receipt and the regenerated foundation binary against its fresh local build receipt, together with pinned mathlib and lock, the source hash before/after compilation, and every theorem's axiom audit. Binary hashes need not be portable between build locations. It rejects unfinished proofs and unexpected logical dependencies. `verification/` records the successful log and receipt. Standard logical dependencies are disclosed, not called axiom-free. Generated binaries/caches are excluded from sharing and should be regenerated locally.

`review_bound.py` is a function-free synthetic internal cross-check with 320 cases, independently using the centered-event decomposition. Its output includes a one-dimensional unequal-mass counterexample to omitting the correction. Numerical tests are not proofs, external peer review, or rounding-error certificates. `REVIEW_REPORT.md` distinguishes those levels of evidence.

The verified contribution is a conditional, application-specific mathematical artifact and its reproducible statement map. Standard norm inequalities are not claimed as new mathematics; research novelty remains subject to external review. Original benchmark tolerances, predictions and results are unchanged.
