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

## Development-only molecular graph walk follow-up

This is a separate exploratory study, not a rerun of the historical test comparisons above. Its scripts read only the 523 development rows, saved memberships, and prior development-validation predictions/results. They do not read the original test file, the evaluated NCATS set, or outcomes from either holdout. The validation folds have been reused across development studies, so favorable results cannot establish independent quantum advantage.

The frozen design is `walk_validation_protocol.json`; exact source/data/environment hashes are in `results/walk-validation/protocol-freeze.json`. Molecules retain supplied fragments and charges. Atoms are graph vertices; bond orders weight symmetric adjacency A. The graph Hamiltonian is H=(D-A)/max(1,max weighted degree). This is not an electronic-structure Hamiltonian or a simulation of molecular binding.

The continuous-time quantum transition probabilities are abs(exp(-i*t*H)) squared; matched classical diffusion uses exp(-t*H). Both average localized starts within ten atom channels (seven element groups, aromaticity, positive and negative formal charge) and summarize channel-to-channel transfer and return probabilities. These finite summaries are invariant to atom order but do not uniquely characterize every graph. Each model applies a classical RBF kernel to its summaries; this is not a quantum state-overlap kernel or a demonstrated hard-to-simulate feature map. The [classical/quantum walk distinction](https://pmc.ncbi.nlm.nih.gov/articles/PMC10217120/) motivates the controlled comparison; our specific chemical summaries are a project design choice.

Both walk types use identical time-profile choices: short [0.5,1], medium [1,2,4], long [2,4,8]. Pure-walk models are primary; walk-plus-chem8 hybrids are secondary. Each training subset uses three-fold scaffold-grouped CV to select its profile and C from [0.1,1,10], with training-fold-only StandardScaler and RBF gamma. Outer validation scores do not select those options. A bond-aware [Weisfeiler-Lehman subtree kernel](https://www.jmlr.org/papers/v12/shervashidze11a.html) selects cumulative depth 0..3 and C using the same inner folds. Chem8 standardized RBF and Morgan RBF/Tanimoto controls retain their previously training-tuned settings and matching validation scores.

All 20 original/parent-clean, 64/128-example, five-seed settings are retained. Primary contrasts, fixed before extraction, compare pure quantum walk against diffusion, WL, and chem8 standardized RBF at parent-clean/128. Report equal-seed mean AUROC and average precision, with all other settings and hybrids secondary. The 2,000 paired scaffold reweightings share weights across models and overlapping seeds. Three primary intervals use 98.33% levels for nominal family-wise 95% coverage; other intervals are descriptive 95%. They condition on fixed tuned fits, omit training/search uncertainty, and are not independent or selection-adjusted confirmation.

Feature extraction passed two-node analytic tests, direct matrix-exponential checks, probability conservation/unitarity, atom-permutation checks on ten graphs, and four normalized WL kernel PSD checks. Maximum tested atom-renumbering error was below 1e-14. The largest graph has 58 atoms; extraction took about 8 seconds on this CPU and is classically tractable. Training made 2,880 inner-fold fits over 960 candidate settings, producing 100 new graph fits and verifying 60 reused controls. No QPU calls were made. Timings describe this run, not a fair hardware benchmark or quantum speedup.

### Walk-study results

Main planned setting: parent-clean, 128 training examples, equal-weight mean over the five fixed seeds. Each seed uses 51–59 additional outer validation examples; their overlap is handled in the paired scaffold reweightings.

| Model | Mean validation AUROC | Mean average precision |
| --- | ---: | ---: |
| Quantum walk | 0.7555 | 0.8573 |
| Classical diffusion | 0.7017 | 0.8129 |
| Quantum walk + chem8 (secondary) | 0.7918 | 0.8807 |
| Diffusion + chem8 (secondary) | 0.7348 | 0.8333 |
| WL subtree | 0.7604 | 0.8528 |
| Chem8 standardized RBF | **0.8562** | **0.9056** |
| Morgan RBF | 0.7194 | 0.8412 |
| Morgan Tanimoto | 0.6961 | 0.8307 |

| Primary quantum-walk contrast | Mean AUROC difference | 98.33% conditional interval |
| --- | ---: | ---: |
| Minus classical diffusion | +0.0538 | [-0.0061, +0.1137] |
| Minus WL subtree | -0.0050 | [-0.0938, +0.0838] |
| Minus chem8 standardized RBF | -0.1007 | [-0.1917, -0.0151] |

Pure quantum-walk summaries have a higher observed mean than matched diffusion here, but that planned interval includes zero. They perform similarly to WL and fall below the strongest retained chemical descriptor control. At original/64, original/128 and parent-clean/64, the quantum-minus-diffusion point differences are approximately -0.009, +0.002 and -0.052, respectively: no consistent gain across settings.

The secondary quantum-walk-plus-chem8 model exceeds its matched diffusion hybrid by +0.0570 [0.0152, 0.1033] using a descriptive, unadjusted 95% conditional interval. It still has lower observed AUROC than chem8 alone. This isolated secondary comparison is a development signal, not a broadly supported or independently confirmed quantum advantage. No feature combination or model was selected for external evaluation from these outer-validation results.

All 160 per-seed model settings, 32 aggregate rows and 44 paired contrasts are saved. All 2,000 scaffold reweightings were valid in each of the four regimes/budgets. The 480 weighted-AUROC crosschecks agreed with scikit-learn to 2.3e-16; all 100 fitted training kernels passed PSD checks. Average precision reflects the validation-set prevalence and should not be compared directly with the much less prevalent NCATS external positives from the earlier assay-transfer study.

![Molecular graph walk comparison](results/walk-validation/walk-comparison.png)

![Planned paired walk contrasts](results/walk-validation/walk-paired-contrasts.png)

The study supports keeping chemically interpretable classical features as the current baseline. Any further walk development must remain exploratory, and independent confirmation requires a new untouched dataset; neither the original test set nor the already evaluated NCATS cohort can provide that confirmation.

Reproduce in a fresh copy without existing walk outputs, after reproducing the saved development feature study and memberships:

```powershell
.\.venv\Scripts\python.exe build_walk_features.py
.\.venv\Scripts\python.exe run_walk_validation.py
.\.venv\Scripts\python.exe summarize_walk_validation.py
.\.venv\Scripts\python.exe verify_figure_fonts.py
```

The feature builder refuses to overwrite a protocol freeze; the runner and summary preserve first outputs. Local walk caches, row-level diagnostics/predictions and fitted models stay in ignored `data/walk-validation/`. Shared code and aggregate audits/results live under `results/walk-validation/`; figures use Times New Roman and the established RGB colors.
