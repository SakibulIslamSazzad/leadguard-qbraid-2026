# Validation-only feature study

Development study run November 26, 2026. No new test-set structures, labels, predictions or outcome tables were read by the experiment or this summary. Earlier experiments already evaluated the official test set; this study does not make that set unseen again.

## Decision

Selected compact representation: **chem8**, using the predeclared mean classical angle-RBF validation AUROC across all 20 settings. C was chosen inside training-only scaffold folds, not on the outer validation labels. The selection is development optimization and needs independent confirmation.

| Representation | Mean validation AUROC over 20 settings | Setting SD |
|---|---:|---:|
| chem4 | 0.801 | 0.090 |
| chem8 | 0.816 | 0.046 |
| pca4 | 0.623 | 0.131 |
| pca8 | 0.667 | 0.117 |

![Feature representations](results/feature-validation/feature-comparison.png)

## Development readout

The selected chem8 representation scores 0.816 with angle-RBF, versus 0.667 for PCA-8 angle-RBF. The **unbounded standardized chem8 RBF is stronger at 0.835**; retaining this control prevents a quantum comparison from hiding a better classical mapping.

On chem8, the fixed entangled map averages 0.807 and product map 0.777. Entanglement does not consistently beat matched chem8 RBF across regimes/budgets. These means aggregate the same 20 development settings and are not independent confirmation. The evidence supports changing the molecular representation, while the current quantum kernel still needs a stronger justification.

## Descriptor definitions and protocol

- chem4: molecular weight, calculated MolLogP, TPSA and net formal charge.
- chem8: chem4 plus hydrogen-bond donors, hydrogen-bond acceptors, rotatable bonds and aromatic rings.
- Molecular weight is in g/mol, TPSA in square angstroms, and formal charge is an integer charge on the provided structure. Formal charge is not a pKa model or physiological charge; calculated descriptors are not measured assays. Salts/charged forms are kept as originally supplied.
- pca4/pca8: randomized PCA of the same 2048-bit radius-2 Morgan fingerprints used earlier. Every training fold fits its own PCA and scaler.
- Each representation is tested with standardized RBF and arctan-bounded RBF. Gamma is derived only from training mapped-feature variance. A full-fingerprint RBF and a Tanimoto SVM provide strong classical controls.
- Fixed 64/128 training subsets, two regimes and five saved seeds. Outer validation labels are additional: 66 original and 51–59 parent-clean rows. Three scaffold-grouped inner folds select C from 0.1/1/10 by mean raw-score AUROC. The outer validation set scores each fitted candidate once.
- Parent-clean memberships inherit exclusions from the earlier test-structure audit; no new test input is accessed. Repeated outer validation across feature/circuit research remains development use, not independent validation.

## Classical validation results

AUROC mean ± sample SD across five overlapping split seeds. SD is descriptive, not a confidence interval. Validation sets differ by seed and are not independent. The ranking above combines regimes/budgets equally; it is not a pooled single holdout score.

### official

| Model | 64 training | 128 training |
|---|---:|---:|
| pca4_angle_rbf | 0.618 ± 0.157 | 0.635 ± 0.123 |
| pca8_angle_rbf | 0.617 ± 0.128 | 0.685 ± 0.097 |
| chem4_angle_rbf | 0.769 ± 0.104 | 0.846 ± 0.077 |
| chem8_angle_rbf | 0.805 ± 0.071 | 0.842 ± 0.022 |
| morgan_rbf | 0.685 ± 0.085 | 0.697 ± 0.093 |
| morgan_tanimoto | 0.662 ± 0.076 | 0.710 ± 0.137 |

### parent_clean

| Model | 64 training | 128 training |
|---|---:|---:|
| pca4_angle_rbf | 0.628 ± 0.126 | 0.613 ± 0.158 |
| pca8_angle_rbf | 0.674 ± 0.155 | 0.692 ± 0.104 |
| chem4_angle_rbf | 0.791 ± 0.084 | 0.797 ± 0.105 |
| chem8_angle_rbf | 0.796 ± 0.045 | 0.823 ± 0.030 |
| morgan_rbf | 0.721 ± 0.078 | 0.719 ± 0.062 |
| morgan_tanimoto | 0.707 ± 0.100 | 0.696 ± 0.104 |

## Predeclared feature contrast

chem8 angle-RBF minus pca8 angle-RBF. A shared scaffold-cluster reweighting preserves dependence across overlapping validation seeds. Intervals are conditional on fitted/tuned models, unadjusted, and omit training, search and representation-selection uncertainty. They are descriptive development evidence; they do not establish generalization or superiority of the selected winner.

| Regime | Training | AUROC difference | Conditional 95% interval |
|---|---:|---:|---:|
| official | 64 | +0.188 | [+0.083, +0.282] |
| official | 128 | +0.157 | [+0.074, +0.236] |
| parent_clean | 64 | +0.123 | [+0.030, +0.213] |
| parent_clean | 128 | +0.130 | [+0.034, +0.211] |

## Mapping sensitivity

The full standardized-versus-arctan results are in `mapping-comparison.csv`. A nonzero mapping difference can reflect distance distortion and C selection rather than loss from dimensional compression alone; it is not a quantum effect.

## Fixed quantum maps after feature selection

![Selected features and fixed quantum maps](results/feature-validation/selected-feature-quantum.png)

After locking the classical feature selection, the previous product/entangled circuits were evaluated on that representation and the fixed PCA-8 reference. Their C values use the same training-only inner folds. These are post-selection development comparisons on reused validation labels. They do not provide independent confirmation of the selected feature set or a quantum advantage. No probability calibration, operating threshold tuning or QPU jobs were used in this feature study.

| Regime | Training | Representation | Map | Quantum minus matched RBF AUROC | Paired seed SD |
|---|---:|---|---|---:|---:|
| official | 64 | chem8 | product | -0.091 | 0.069 |
| official | 64 | chem8 | entangled | -0.044 | 0.056 |
| official | 64 | pca8 | product | +0.007 | 0.037 |
| official | 64 | pca8 | entangled | +0.018 | 0.028 |
| official | 128 | chem8 | product | -0.035 | 0.043 |
| official | 128 | chem8 | entangled | -0.017 | 0.011 |
| official | 128 | pca8 | product | -0.007 | 0.049 |
| official | 128 | pca8 | entangled | +0.005 | 0.047 |
| parent_clean | 64 | chem8 | product | -0.020 | 0.066 |
| parent_clean | 64 | chem8 | entangled | +0.019 | 0.055 |
| parent_clean | 64 | pca8 | product | +0.034 | 0.057 |
| parent_clean | 64 | pca8 | entangled | +0.023 | 0.047 |
| parent_clean | 128 | chem8 | product | -0.014 | 0.047 |
| parent_clean | 128 | chem8 | entangled | +0.004 | 0.014 |
| parent_clean | 128 | pca8 | product | +0.019 | 0.059 |
| parent_clean | 128 | pca8 | entangled | +0.014 | 0.041 |

## Reproduction and access boundary

Run `run_feature_validation.py`, `summarize_feature_validation.py` and `plot_feature_validation.py` in a fresh project copy without existing feature-study results. The runner needs only `data/herg/train_val.csv`, saved `data/learning-curve-membership.csv`, non-outcome freeze metadata, the protocol and pinned environment. It does not load `test.csv`, the mixed audit-annotations table, or any previous prediction/outcome CSV. It protects its classical-selection freeze from overwrite.

Exact input/source hashes and selection are in `classical-selection-freeze.json`. `run-complete.json` lists inputs and counts. Models and row-level validation predictions remain in ignored `data/`. Only aggregate results and code are shared. All figures use Times New Roman and the project RGB palette.

Next evidence must come from a genuinely independent external or prospective holdout after the representation and circuit are locked. Do not use the already-seen test set to select further encodings.

Descriptor implementation reference: https://www.rdkit.org/docs/GettingStartedInPython.html
