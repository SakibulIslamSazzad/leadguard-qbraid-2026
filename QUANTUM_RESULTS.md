# First quantum-kernel comparison: 64 and 128 training examples

Run date: November 25, 2026. Exact local simulation, no QPU jobs or hardware advantage claim. All plots use Times New Roman and red/green/blue groupings.

## Outcome

The current fixed quantum circuits do not establish a predictive advantage. The 8-qubit entangled model has a small positive mean difference against matched RBF in the original 64-row setting, but this is not consistent across sizes or cleaning regimes. Full-fingerprint classical models remain stronger in the observed means. This finding applies to these circuits and encodings; it is not a conclusion about all quantum methods.

![Eight-qubit comparison](results/quantum-kernels/quantum-comparison-d8.png)

![Paired effects](results/quantum-kernels/quantum-paired-differences.png)

## Protocol and fairness

Reuse the exact saved low-data memberships for two regimes, two training budgets and five seeds. Each new kernel family uses the same training-only 4/8-component PCA, standardization and arctan angle mapping. PCA/scaling are refit inside each of the three scaffold-grouped calibration folds. Validation labels remain additional: 66 original or 51–59 parent-clean rows.

Matched RBF uses gamma=1/(d*training-angle variance). Its Fourier control uses 256 fixed-seed random features. Both quantum kernels use H initialization and two RZ/RY encoding rounds. The entangled map inserts a directed CNOT ring between rounds; the product map omits the ring. A final common unitary would cancel in a fidelity kernel, so the entangler is deliberately between encoding rounds. The kernel is squared state overlap.

Select C from 0.1/1/10 by raw validation AUROC with the same candidate budget for all new families. Fit a training-OOF sigmoid using a fixed high-C logistic regression, then set an operating threshold for at least 90% validation sensitivity. New kernels share this calibration procedure. Existing full-fingerprint references retain their original frozen scikit-learn calibration; they are broader performance controls, not identical-preprocessing ablations.

**Primary AUROC here uses raw decision scores for every model**, including reused controls. Calibrated AUROC is stored separately. Earlier classical reports used calibrated probabilities; the stored calibrated metrics of all 80 reused references match those reports exactly. New matched controls use bounded angles, whereas the earlier PCA baselines used standardized, unbounded PCA features: they should not be silently equated.

All 160 new model choices were frozen before test feature construction or predictions; 80 full-fingerprint models were reused. The same 132 test rows had already been evaluated in earlier studies. The entire comparison is exploratory and needs external confirmation. The primary contrasts were predeclared as 8-qubit entangled minus matched RBF and minus product kernel. Four-qubit and remaining contrasts are secondary. Circuit dimension was not selected on test outcomes.

## Test AUROC

Mean ± sample SD over five seeds; seeds share the same test set and overlapping development data. Q=quantum circuit feature map. RFF=random Fourier features. No model was chosen as a winner using these test tables.

### official

| Model | 64 training rows | 128 training rows |
|---|---:|---:|
| morgan_logistic | 0.768 ± 0.037 | 0.763 ± 0.031 |
| morgan_random_forest | 0.759 ± 0.034 | 0.787 ± 0.042 |
| morgan_rbf_svm | 0.756 ± 0.022 | 0.766 ± 0.027 |
| morgan_tanimoto_svm | 0.736 ± 0.033 | 0.755 ± 0.053 |
| matched_rbf_d4 | 0.616 ± 0.064 | 0.649 ± 0.046 |
| matched_rff_d4 | 0.618 ± 0.034 | 0.653 ± 0.059 |
| quantum_product_d4 | 0.642 ± 0.054 | 0.625 ± 0.041 |
| quantum_entangled_d4 | 0.593 ± 0.086 | 0.648 ± 0.031 |
| matched_rbf_d8 | 0.716 ± 0.038 | 0.711 ± 0.062 |
| matched_rff_d8 | 0.693 ± 0.069 | 0.706 ± 0.054 |
| quantum_product_d8 | 0.696 ± 0.038 | 0.640 ± 0.064 |
| quantum_entangled_d8 | 0.725 ± 0.037 | 0.652 ± 0.057 |

### parent_clean

| Model | 64 training rows | 128 training rows |
|---|---:|---:|
| morgan_logistic | 0.722 ± 0.049 | 0.765 ± 0.056 |
| morgan_random_forest | 0.727 ± 0.050 | 0.780 ± 0.034 |
| morgan_rbf_svm | 0.742 ± 0.030 | 0.787 ± 0.034 |
| morgan_tanimoto_svm | 0.708 ± 0.040 | 0.733 ± 0.029 |
| matched_rbf_d4 | 0.625 ± 0.053 | 0.632 ± 0.024 |
| matched_rff_d4 | 0.626 ± 0.060 | 0.640 ± 0.036 |
| quantum_product_d4 | 0.615 ± 0.058 | 0.595 ± 0.031 |
| quantum_entangled_d4 | 0.620 ± 0.068 | 0.599 ± 0.027 |
| matched_rbf_d8 | 0.650 ± 0.048 | 0.701 ± 0.106 |
| matched_rff_d8 | 0.659 ± 0.062 | 0.694 ± 0.121 |
| quantum_product_d8 | 0.635 ± 0.037 | 0.686 ± 0.074 |
| quantum_entangled_d8 | 0.635 ± 0.038 | 0.680 ± 0.087 |

## Predeclared primary contrasts

Delta is entangled minus control mean AUROC. Percentile 95% intervals use 1,000 paired resamples of the 69 raw test-scaffold clusters, holding fitted models fixed. They do not include training-resampling, search, dataset-selection or external-validation uncertainty. Intervals are unadjusted for multiple comparisons; these exploratory intervals cannot establish a general advantage. All secondary contrasts are in `results/quantum-kernels/paired-contrasts.csv`.

| Regime | Training rows | Control | AUROC delta | Paired 95% interval |
|---|---:|---|---:|---:|
| official | 64 | matched_rbf_d8 | +0.009 | [-0.017, +0.040] |
| official | 64 | quantum_product_d8 | +0.028 | [-0.004, +0.065] |
| official | 128 | matched_rbf_d8 | -0.059 | [-0.086, -0.026] |
| official | 128 | quantum_product_d8 | +0.012 | [-0.018, +0.049] |
| parent_clean | 64 | matched_rbf_d8 | -0.015 | [-0.064, +0.023] |
| parent_clean | 64 | quantum_product_d8 | -0.001 | [-0.027, +0.032] |
| parent_clean | 128 | matched_rbf_d8 | -0.022 | [-0.047, -0.001] |
| parent_clean | 128 | quantum_product_d8 | -0.006 | [-0.046, +0.041] |

## Verification and resources

- 240 evaluated models, 31,680 row predictions, 480 validation candidates, all source/protocol/subset hashes checked.
- Batched complex128 statevector evolution independently matched 640 Qiskit circuit statevectors at tolerance 1e-11. All 640 training kernel blocks are symmetric and positive semidefinite within numerical tolerance. No kernel-matrix repair was needed.
- Four/eight qubits use 16/256 amplitudes per state. The product feature map has 20/40 single-qubit gates and depth 5; the entangled map adds 4/8 CNOTs and depth 9/13. These are logical feature-state preparation counts, not compiled hardware or full overlap-circuit resources.
- Kernel construction is quadratic in sample count, and this simulation's overlap calculation additionally scales with 2^d. These small circuits are straightforward to simulate classically. Product-map overlaps also factorize into single-qubit contributions.
- No finite-shot or hardware-noise evaluation was performed. Circuit pair counts are resource estimates, not QPU jobs. Feature-preparation timing is shared across four kernels and should not be summed as four independent preparations.
- Negative training-OOF sigmoid slopes occurred in 0 of 160 new models. Raw and calibrated ranking metrics are kept distinct; low-data probability calibration remains a separate risk.
- Kernel concentration/effective rank and PCA explained variance are recorded per fold in `kernel-diagnostics.csv`; runtime, Brier score, sensitivity and specificity are in per-seed/summary CSVs. Do not interpret predicted liability as clinical safety.

## What to do next

Do not tune the circuit repeatedly against these test results. First investigate feature compression and encoding on validation folds, retaining exact matched-feature and strong classical controls. Any new positive result needs an external scaffold holdout or prospective confirmation. An application demo can already present the honest classical-versus-quantum comparison; the research roadmap should explain what evidence would justify a larger quantum experiment.

## Reproduction

In a fresh reproduction copy, fetch and audit the dataset, then reproduce the original baselines and low-data curves to recreate ignored model artifacts. Run `run_quantum_kernels.py`, `summarize_quantum_results.py`, and `plot_quantum_results.py`. Existing quantum freeze files are intentionally protected from overwrite. Exact environment: `requirements-lock.txt`. Protocol: `quantum_kernel_protocol.json`.

Raw structures, fitted models and row predictions remain in ignored `data/`. Only code, aggregate results and diagrams are shared. Times New Roman must be installed to reproduce the requested typography; font files are not redistributed. Qiskit circuit diagrams are human-readable text, not executable OpenQASM despite the legacy `.qasm.txt` suffix.

Primary implementation reference for the Fourier control: https://scikit-learn.org/stable/modules/generated/sklearn.kernel_approximation.RBFSampler.html
