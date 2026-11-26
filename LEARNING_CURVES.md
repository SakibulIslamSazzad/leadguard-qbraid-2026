# Low-data classical learning curves

Run date: November 25, 2026. This section reports classical models only. See QUANTUM_RESULTS.md for the subsequent quantum comparison.

## What was run

- Six classical model families at 64, 128, 256 and full available training sizes, across five prescribed split seeds and both original regimes.
- **180 new fitted models**, plus **60 reused frozen full-data models**. Each new fit selects from three hyperparameter candidates using the fixed validation set, then uses training-only scaffold-fold probability calibration.
- Shared, nested, approximately class-stratified subsets are generated once per regime/seed. All model families see the same rows. PCA and scaling are refit inside every training/calibration fold.
- Official full training size is 457 rows. Parent-clean full training size varies from 388 to 394 rows (mean 389.6). Cleaned regimes alter the available data, so their scores are sensitivity analyses, not the official benchmark protocol.
- Validation is held fixed across training budgets: 66 rows for official and 51–59 rows for parent-clean. **These labels are additional to the displayed training budget.** A 64-training-row model therefore uses 115–130 labeled development examples in total.
- Subsampling stratifies rows, not entire training scaffolds. Outer validation/test scaffolds remain excluded, and inner calibration folds group scaffolds. The official regime retains the previously disclosed duplicate/conflicting records; the parent-clean regime uses one consistent-label parent per training row.
- All new model choices and operating thresholds were frozen before additional test predictions. The test set was already evaluated during the original baseline study: this is an **exploratory comparison**, not new independent confirmation.

![Low-data learning curves](results/learning-curves/learning-curves.png)

## AUROC results

Mean ± sample SD over five seeds. These seeds share the same test set and overlapping development data; they are not five independent test samples. Light bands for random forest and PCA 8 show seed SD, not confidence intervals.

### official

| Model | 64 train | 128 train | 256 train | Full train |
|---|---:|---:|---:|---:|
| Morgan logistic | 0.768 ± 0.037 | 0.763 ± 0.031 | 0.739 ± 0.035 | 0.773 ± 0.035 |
| Morgan random forest | 0.759 ± 0.034 | 0.787 ± 0.042 | 0.781 ± 0.022 | 0.794 ± 0.014 |
| Morgan RBF SVM | 0.756 ± 0.022 | 0.766 ± 0.027 | 0.763 ± 0.043 | 0.742 ± 0.025 |
| Morgan Tanimoto SVM | 0.736 ± 0.033 | 0.755 ± 0.053 | 0.750 ± 0.029 | 0.735 ± 0.036 |
| PCA 4 + RBF SVM | 0.604 ± 0.061 | 0.638 ± 0.047 | 0.629 ± 0.045 | 0.621 ± 0.037 |
| PCA 8 + RBF SVM | 0.715 ± 0.022 | 0.695 ± 0.059 | 0.651 ± 0.030 | 0.675 ± 0.037 |

### parent_clean

| Model | 64 train | 128 train | 256 train | Full train |
|---|---:|---:|---:|---:|
| Morgan logistic | 0.722 ± 0.049 | 0.765 ± 0.056 | 0.800 ± 0.032 | 0.806 ± 0.027 |
| Morgan random forest | 0.727 ± 0.050 | 0.780 ± 0.034 | 0.827 ± 0.013 | 0.820 ± 0.019 |
| Morgan RBF SVM | 0.742 ± 0.030 | 0.787 ± 0.034 | 0.795 ± 0.034 | 0.786 ± 0.022 |
| Morgan Tanimoto SVM | 0.708 ± 0.040 | 0.733 ± 0.029 | 0.760 ± 0.019 | 0.766 ± 0.033 |
| PCA 4 + RBF SVM | 0.633 ± 0.050 | 0.624 ± 0.049 | 0.670 ± 0.025 | 0.663 ± 0.019 |
| PCA 8 + RBF SVM | 0.660 ± 0.047 | 0.650 ± 0.083 | 0.706 ± 0.065 | 0.661 ± 0.026 |

## What the curves suggest

- Official random forest test AUROC is 0.759 / 0.787 / 0.781 / 0.794 at 64 / 128 / 256 / full training rows. Its paired low-budget-minus-full intervals all include zero; this does not prove equal performance or a plateau.
- Parent-clean random forest scores 0.727 / 0.780 / 0.827 / 0.820. The 64-minus-full AUROC change is -0.093, with an unadjusted 95% paired scaffold interval approximately [-0.150, -0.021]. Differences at 128 and 256 are inconclusive.
- Matched 4/8-feature PCA models generally remain weaker than full-fingerprint baselines. Their nonmonotonic curves can reflect shifting PCA representations, subset composition, tuning and calibration. More training labels do not guarantee an observed increase on this particular test set.
- Probability calibration needs attention at small sample sizes: the official 64-row Tanimoto model has mean Brier score 0.258. Ranking quality alone is insufficient for an assay decision tool.
- A reasonable next experiment is a pre-specified quantum comparison at 64 and 128 training rows, with the same fixed additional validation labels and both cleaning regimes. Select circuit details using validation only. Require comparison against full-fingerprint RBF/random-forest models as well as matched-feature controls.

## Paired uncertainty

The CSV includes 95% intervals from 1,000 paired test-scaffold cluster bootstrap resamples, conditional on fitted models and the 69 test scaffolds. Resamples are shared across every model, budget and seed. The change below is low-budget mean AUROC minus the same model's full-data mean AUROC. Intervals do not include dataset-selection or hyperparameter-search uncertainty and are not adjusted for multiple comparisons. An interval containing zero does not establish equivalence or a plateau.

| Regime | Model | Budget | Change vs full | 95% paired interval |
|---|---|---:|---:|---:|
| official | morgan_logistic | 64 | -0.005 | [-0.068, +0.063] |
| official | morgan_random_forest | 64 | -0.035 | [-0.096, +0.036] |
| official | morgan_rbf_svm | 64 | +0.014 | [-0.064, +0.085] |
| official | morgan_tanimoto_svm | 64 | +0.001 | [-0.085, +0.078] |
| official | pca4_rbf_svm | 64 | -0.017 | [-0.100, +0.039] |
| official | pca8_rbf_svm | 64 | +0.040 | [-0.048, +0.119] |
| official | morgan_logistic | 128 | -0.010 | [-0.054, +0.036] |
| official | morgan_random_forest | 128 | -0.007 | [-0.051, +0.041] |
| official | morgan_rbf_svm | 128 | +0.024 | [-0.046, +0.083] |
| official | morgan_tanimoto_svm | 128 | +0.020 | [-0.053, +0.080] |
| official | pca4_rbf_svm | 128 | +0.017 | [-0.029, +0.048] |
| official | pca8_rbf_svm | 128 | +0.020 | [-0.041, +0.078] |
| official | morgan_logistic | 256 | -0.035 | [-0.058, -0.006] |
| official | morgan_random_forest | 256 | -0.013 | [-0.054, +0.036] |
| official | morgan_rbf_svm | 256 | +0.021 | [-0.021, +0.056] |
| official | morgan_tanimoto_svm | 256 | +0.015 | [-0.022, +0.051] |
| official | pca4_rbf_svm | 256 | +0.008 | [-0.028, +0.036] |
| official | pca8_rbf_svm | 256 | -0.024 | [-0.048, +0.001] |
| parent_clean | morgan_logistic | 64 | -0.083 | [-0.146, -0.002] |
| parent_clean | morgan_random_forest | 64 | -0.093 | [-0.150, -0.021] |
| parent_clean | morgan_rbf_svm | 64 | -0.044 | [-0.121, +0.052] |
| parent_clean | morgan_tanimoto_svm | 64 | -0.058 | [-0.114, +0.004] |
| parent_clean | pca4_rbf_svm | 64 | -0.030 | [-0.115, +0.037] |
| parent_clean | pca8_rbf_svm | 64 | -0.002 | [-0.078, +0.080] |
| parent_clean | morgan_logistic | 128 | -0.040 | [-0.099, +0.038] |
| parent_clean | morgan_random_forest | 128 | -0.041 | [-0.096, +0.030] |
| parent_clean | morgan_rbf_svm | 128 | +0.001 | [-0.062, +0.092] |
| parent_clean | morgan_tanimoto_svm | 128 | -0.033 | [-0.088, +0.047] |
| parent_clean | pca4_rbf_svm | 128 | -0.039 | [-0.089, +0.004] |
| parent_clean | pca8_rbf_svm | 128 | -0.011 | [-0.080, +0.065] |
| parent_clean | morgan_logistic | 256 | -0.006 | [-0.031, +0.027] |
| parent_clean | morgan_random_forest | 256 | +0.006 | [-0.025, +0.045] |
| parent_clean | morgan_rbf_svm | 256 | +0.009 | [-0.022, +0.052] |
| parent_clean | morgan_tanimoto_svm | 256 | -0.005 | [-0.030, +0.019] |
| parent_clean | pca4_rbf_svm | 256 | +0.007 | [-0.025, +0.031] |
| parent_clean | pca8_rbf_svm | 256 | +0.045 | [+0.008, +0.085] |

## Limits and next experiment

Only one nested subset is sampled within each of five outer split seeds. Curves mix variation from splits, selected rows, tuning and calibration. They need not be monotonic, especially with few labels. Probability calibration can also change ranking when its estimated direction is unstable; AUROC here uses calibrated probabilities, matching the original baseline study.

Use validation performance to design the next quantum comparison. Reuse the saved subset membership and identical training-only molecular features. Compare against matched 4/8-feature classical models and strong full-fingerprint models. A gap between compressed and full-feature classical models is not evidence for quantum advantage.

The assay threshold targets at least 90% validation sensitivity, but does not guarantee 90% test sensitivity. Average precision, Brier score, sensitivity, specificity, flagged fraction, runtime, selected parameters and retained training sizes are available in the per-seed and summary CSVs. Predictions remain research estimates and are not clinical safety assessments.

## Reproduce

Use Python 3.12 and `requirements-lock.txt`, fetch and audit the data, and first reproduce `run_baselines.py` to recreate ignored full-data model artifacts. In a copy without existing learning-curve outputs, run:

```powershell
.\.venv\Scripts\python.exe run_learning_curves.py
.\.venv\Scripts\python.exe summarize_learning_curves.py
```

The runner refuses to overwrite its freeze file. Input checksums, exact nested subset membership, choices and source hashes are preserved. Raw structures, row-level test predictions and fitted models stay in ignored `data/`; aggregate outputs are in `results/learning-curves/`.

Verification: all 240 evaluation records and 31,680 row predictions present; nested subsets and fixed validation membership checked; all 60 reused full-data metric records match the original results; source/protocol hashes verified; vectorized AUROC independently checked against scikit-learn.
