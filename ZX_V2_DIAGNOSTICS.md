# ZX v2 import and fidelity diagnostics

This is a separately frozen, post-v1 engineering investigation. It does not replace the completed 432-case resource pilot or run a new resource benchmark. Labels and predictive outcomes were not used. All acceptance tolerances remain unchanged.

## Direct importer validation

The direct `h/cx/rz` importer passed all **24 original common-source circuits** using the existing unitary, matrix, distribution, padding and feature checks. Maximum errors across those sources were:

| Quantity | Maximum observed | Existing limit |
|---|---:|---:|
| Normalized Frobenius matrix error | 1.692e-13 | 1e-8 |
| Spectral operator error | 2.082e-13 | 1e-7 |
| Per-start total variation error | 1.540e-13 | 1e-7 |
| Padding leakage | 4.352e-27 | 1e-10 |
| Molecular summary error | 2.918e-13 | 1e-6 |

Another **108 synthetic import/rewrite cases** passed: one through six qubits; tiny, negative, irrational and large rotations; direct roundtrip, ZX full and ZX teleport; explicit global-phase alignment. An unsupported RX gate was rejected rather than silently converted. Synthetic summary error stayed below 3.22e-15.

The importer transfers each stored floating-point angle/pi ratio into a `Fraction` without denominator limiting. This is numeric preservation within verified bounds, not symbolic exact real arithmetic. It avoids QASM scientific-notation parsing and the tested small-angle rounding behavior. Selected-molecule ZX rewrites and final resource comparisons were not rerun using this importer.

## Saved failure reconciliation

All **24 failed final cases** were checked against their saved inputs and outputs. Their source circuits passed the original normalized matrix tolerance: maximum source error was 1.542e-13 for standard, 1.816e-9 for ZX full and 5.658e-9 for ZX teleport. The compiled logical matrices still failed, with maximum normalized errors around 5.4e-5.

Raw physical-wire matrices can differ much more because of routing permutations. Correct logical-layout handling removes those large permutation differences but leaves the smaller failing residuals. The saved failures therefore are not cured merely by ignoring or changing wire-order interpretation.

## Fixed controls on the first failing standard case

| Diagnostic control | Normalized matrix error | All existing tolerances |
|---|---:|---|
| Reproduce level 3 | 5.388e-5 | Fail |
| Level 3, arbitrary/nonzero inputs | 5.388e-5 | Fail |
| Level 3 without final optimization stage | 5.388e-5 | Fail |
| Level 0 | 8.670e-13 | Pass |
| Level 1 | 6.603e-14 | Pass |
| Level 2 | 5.388e-5 | Fail |

These are diagnostic interventions on one representative failure, not a search for the compiler with the most favorable gate counts. They show that neither the default all-zero-input assumption nor the final optimization stage alone explains this case. They narrow the investigation to higher-level pipeline transformations that remain when final optimization is omitted. An exact pass-level causal attribution has not been established for every failed case.

## Independent small-angle reproduction

Synthetic two-qubit RZZ gates at angles 1e-7 and 1e-5 reproduced matrix-tolerance failures in level-3 compilation even with `approximation_degree=1.0` and nonzero-input semantics. Level 0 preserved them. At angle 1e-5 the normalized matrix error was approximately 5e-6.

The default Weyl decomposition also approximated the near-identity examples enough to fail our matrix bound; using `fidelity=None` preserved them at roughly machine precision. Qiskit's [Weyl decomposition documentation](https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.synthesis.TwoQubitWeylDecomposition) describes automatic high-symmetry specialization with a default requested average fidelity of 0.999999999. A high average fidelity and a strict matrix-norm bound are different requirements.

This is evidence for an available small-angle/specialization mechanism consistent with the observed residuals. It does not prove that this specific class or one particular transpiler pass caused every original failure. The full synthetic table contains 32 controls, including near-CNOT examples that do not all exhibit the same behavior.

## Bounded next step

Keep version 1 unchanged and retain its failed primary criterion. The importer is validated for conversion under the tested source basis, but it is not a demonstrated resource improvement or a complete repair of final compilation. Before any revised 432-case comparison, localize the lossy transformation using stage/pass-level diagnostics and validate a semantics-preserving compiler policy symmetrically for all branches. Freeze that policy, scripts and environment before results. Do not weaken the tolerances, select a favorable surviving subset or silently switch optimization levels in the completed benchmark.

The new scripts remain top-to-bottom without custom functions, classes or lambdas. No Qiskit callback exception was needed for these controls. Results and the diagnostic freeze are under `results/zx-followup-v2/`; raw diagnostic circuits remain local under ignored `data/zx-followup-v2/`.
