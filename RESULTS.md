# Initial hERG audit and classical baselines

Run date: November 25, 2026. These are local exploratory results, not a TDC leaderboard submission or a quantum advantage result.

## Dataset audit

- Official archive: **655 rows**, including **648 distinct isomeric structures**, rather than 648 rows advertised on the task webpage.
- Official split: **523 train/validation rows** and **132 test rows**. Each prescribed seed gives 457 training and 66 validation rows before sensitivity cleaning.
- No invalid SMILES or missing binary labels. Positive label means hERG blocker.
- Seven exact-structure duplicate groups; three have conflicting labels. No exact-isomeric or raw Murcko-scaffold overlap across official train/validation/test partitions.
- Six neutralized fragment-parent identities overlap train/validation versus test when stereochemistry is ignored. This is a broader identity test, not proof that every parent variant is biologically equivalent.
- Test set: 97 blockers and 35 non-blockers across 69 raw scaffolds. Positive prevalence is 0.735, so high average precision alone is not strong evidence of usefulness.
- Median nearest-training Morgan Tanimoto similarity is 0.500; maximum is 0.857.
- License statement on TDC's task page is ambiguous. Raw structures, row-level predictions and trained models remain local under ignored `data/`.

## Frozen evaluation protocol

Six model families, three hyperparameter candidates each, five official training/validation seeds. All candidates use class balancing. Morgan fingerprints use radius 2, 2048 bits and no chirality. The two compressed baselines fit 4- or 8-component PCA and scaling inside training folds. These are intended as matched-feature controls for later quantum experiments, not final selected quantum encodings.

Select parameters by validation AUROC. Then calibrate on three training-only scaffold folds and choose a validation threshold targeting at least 90% sensitivity. Train/validation rows are not combined after selection. All 60 models and thresholds were frozen before any test predictions. Both regimes use the same untouched official test rows. See `baseline_protocol.json`, `results/baseline-freeze.json`, and `results/validation-candidates.csv`.

**Official** preserves all benchmark rows. **Parent-clean sensitivity** removes parent overlap from training, excludes validation parents found in test, removes within-partition conflicting parent labels, and retains one row per remaining parent. Selection uses no test labels; matching test structures is an audit-informed sensitivity procedure and is not the official leaderboard protocol. It intentionally changes the effective training sample size and class balance, so score changes cannot be attributed only to leakage removal. Test duplicate rows remain and contribute to official metrics.

## Test results

AUROC is mean ± sample standard deviation across five seeds; the same test set is reused, so these are not five independent test samples. AP is average precision, a stepwise summary of the precision–recall curve. All remaining columns are five-seed means.

| Regime | Model | AUROC ± seed SD | AP | Brier ↓ | Sensitivity | Specificity | Flagged |
|---|---|---:|---:|---:|---:|---:|---:|
| official | morgan_logistic | 0.773 ± 0.035 | 0.880 | 0.148 | 0.918 | 0.497 | 0.808 |
| official | morgan_random_forest | 0.794 ± 0.014 | 0.893 | 0.141 | 0.953 | 0.463 | 0.842 |
| official | morgan_rbf_svm | 0.742 ± 0.025 | 0.833 | 0.147 | 0.936 | 0.503 | 0.820 |
| official | morgan_tanimoto_svm | 0.735 ± 0.036 | 0.839 | 0.151 | 0.928 | 0.497 | 0.815 |
| official | pca4_rbf_svm | 0.621 ± 0.037 | 0.767 | 0.189 | 0.963 | 0.109 | 0.944 |
| official | pca8_rbf_svm | 0.675 ± 0.037 | 0.823 | 0.172 | 0.918 | 0.337 | 0.850 |
| parent_clean | morgan_logistic | 0.806 ± 0.027 | 0.901 | 0.142 | 0.913 | 0.531 | 0.795 |
| parent_clean | morgan_random_forest | 0.820 ± 0.019 | 0.914 | 0.139 | 0.930 | 0.486 | 0.820 |
| parent_clean | morgan_rbf_svm | 0.786 ± 0.022 | 0.868 | 0.141 | 0.928 | 0.531 | 0.806 |
| parent_clean | morgan_tanimoto_svm | 0.766 ± 0.033 | 0.863 | 0.153 | 0.909 | 0.503 | 0.800 |
| parent_clean | pca4_rbf_svm | 0.663 ± 0.019 | 0.795 | 0.178 | 0.944 | 0.177 | 0.912 |
| parent_clean | pca8_rbf_svm | 0.661 ± 0.026 | 0.810 | 0.177 | 0.891 | 0.360 | 0.824 |

![Classical baseline comparison](results/classical-baselines.png)

Random forest has the highest observed mean AUROC in both regimes. Its official mean test sensitivity is 95.3%, specificity 46.3%, and flagged fraction 84.2%. The official AUROC cluster interval is approximately [0.675, 0.908]; the paired random-forest-versus-Tanimoto interval includes zero. Parent cleaning changes data quantity and class balance, so its higher AUROC is not evidence that cleaning necessarily improves generalization. Four- and eight-feature PCA models are weaker in this run, emphasizing the need to compare quantum models with both matched-feature controls and strong full-feature baselines.

## Uncertainty and interpretation

Intervals below use 1,000 paired test-scaffold cluster bootstrap resamples of mean per-seed AUROC. This retains rows within a scaffold and uses the same resamples across models. Intervals are conditional on this small test set and fitted models; they do not include dataset-selection uncertainty, additional model searches, or an independent external validation. Seed SD and bootstrap intervals answer different questions. Deltas compare each model with the Tanimoto SVM in its own regime.

| Regime | Model | AUROC 95% cluster CI | Delta vs Tanimoto | Delta 95% CI |
|---|---|---:|---:|---:|
| official | morgan_logistic | [0.655, 0.897] | +0.038 | [-0.013, +0.080] |
| official | morgan_random_forest | [0.675, 0.908] | +0.059 | [-0.017, +0.122] |
| official | morgan_rbf_svm | [0.604, 0.903] | +0.007 | [-0.023, +0.030] |
| official | morgan_tanimoto_svm | [0.604, 0.889] | +0.000 | [+0.000, +0.000] |
| official | pca4_rbf_svm | [0.472, 0.792] | -0.114 | [-0.202, -0.002] |
| official | pca8_rbf_svm | [0.528, 0.833] | -0.060 | [-0.134, -0.001] |
| parent_clean | morgan_logistic | [0.696, 0.908] | +0.040 | [-0.005, +0.080] |
| parent_clean | morgan_random_forest | [0.723, 0.913] | +0.055 | [-0.004, +0.109] |
| parent_clean | morgan_rbf_svm | [0.659, 0.912] | +0.021 | [-0.028, +0.053] |
| parent_clean | morgan_tanimoto_svm | [0.647, 0.896] | +0.000 | [+0.000, +0.000] |
| parent_clean | pca4_rbf_svm | [0.508, 0.840] | -0.103 | [-0.209, +0.044] |
| parent_clean | pca8_rbf_svm | [0.517, 0.828] | -0.104 | [-0.176, -0.018] |

A validation sensitivity target is not a test sensitivity guarantee. False negatives remain material; these estimates support assay prioritization research and do not establish clinical safety. With 35 negative test rows, one additional false positive changes specificity by about 2.9 percentage points.

The next quantum comparison should reuse these memberships and identical training-only features, with classical RBF/Tanimoto and random-feature controls. Test performance is now visible, so subsequent architecture selection must remain validation-driven; confirm any apparent improvement on an independent external or prospective holdout before making strong claims. Low-label learning curves (64/128/256) and quantum models have not been run in this initial baseline experiment.

## Reproduction and provenance

Run `fetch_benchmark.py`, `audit_dataset.py`, `run_baselines.py`, then `summarize_results.py` in a fresh copy without prior results. The baseline script refuses to overwrite an existing frozen experiment. `requirements-lock.txt` captures the environment. Full per-seed results, validation search, retained training sizes and bootstrap intervals are in `results/`. Dataset SHA-256 hashes and TDC source version are in `results/dataset-audit.json`.

Primary references:
- Dataset protocol: https://tdcommons.ai/benchmark/overview/
- Dataset and label descriptions: https://tdcommons.ai/single_pred_tasks/tox/
- Benchmark summary: https://tdcommons.ai/benchmark/admet_group/overview/
- Original dataset paper linked by TDC: https://doi.org/10.1021/acs.molpharmaceut.6b00471
