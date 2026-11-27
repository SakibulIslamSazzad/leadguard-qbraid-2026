# External validation preparation

Status: exploratory assay-transfer evaluation completed after an explicit user-authorized amendment before predictions. The original confirmatory endpoint-verification gate remains unmet. Preparation and protocol freezes are preserved; their preparation-only status is historical.

## Exploratory results

The user chose an explicitly exploratory comparison because complete assay-curation methods could not be verified. `results/external-validation/exploratory-amendment.json` records that choice and code/protocol hashes before inference. No cohort, model, feature, C, training membership, seed, metric or bootstrap contrast was changed. All 63,680 scores from 80 model settings were frozen before joining external labels. The 40 reconstructed quantum fits reproduced saved development scores to within 3.0e-15; 80 independent Qiskit state checks and 40 training-kernel checks passed. No QPU was used.

Main planned setting: 754 parent-and-scaffold-disjoint molecules, 37 positives / 717 negatives; parent-clean training with 128 examples; equal-weight mean across five fixed seeds.

| Model | Mean AUROC | Mean average precision |
| --- | ---: | ---: |
| Chem8 standardized RBF | 0.7195 | 0.1736 |
| Chem8 angle RBF | 0.6820 | 0.1343 |
| Chem8 quantum product | 0.7085 | 0.1168 |
| Chem8 quantum entangled | 0.6871 | 0.1073 |

Positive prevalence is 0.0491, the reference level for average precision. The five seeds share the same external molecules and are not independent external datasets. No raw-score ensemble is used.

| Planned contrast | Mean AUROC difference | 97.5% paired scaffold-bootstrap interval |
| --- | ---: | ---: |
| Entangled minus angle RBF | +0.0050 | [-0.0331, +0.0478] |
| Entangled minus standardized RBF | -0.0325 | [-0.0810, +0.0176] |

Both intervals include zero, providing no clear support for a quantum improvement in this setting. Standardized RBF has the highest observed main-setting AUROC and average precision; this does not establish a statistically certain ordering of every model. Incomplete endpoint evidence, differing assay thresholds, 37 positive examples, and uncertainty conditional on fixed development fits limit interpretation. This is not clinical validation or evidence for a general quantum advantage.

![Exploratory external comparison](results/external-validation/exploratory-external-comparison.png)

All 160 per-seed/cohort metrics, 32 aggregate summaries and 48 paired contrasts are saved, including the secondary cohort, budgets and regimes. Bootstrap uncertainty used 2,000 shared scaffold-cluster samples per cohort; 480 independent weighted-AUROC checks against scikit-learn passed (maximum absolute error 1.2e-16). See `external-per-seed.csv`, `external-summary.csv`, `external-contrasts.csv`, `bootstrap-checks.csv` and `evaluation-verification.json` in `results/external-validation/`.

The external labels have now been used for evaluation. Further model changes based on these results are exploratory and need another untouched holdout for independent confirmation. The practical next step is to document the classical baseline and limitations in the hackathon story, preserving the quantum comparison as an honest negative/uncertain result.

Reproduction commands after preparation, the source evidence audit and explicit authorization of an exploratory amendment:

```powershell
.\.venv\Scripts\python.exe audit_endpoint_sources.py
.\.venv\Scripts\python.exe run_external_predictions.py
.\.venv\Scripts\python.exe summarize_external_validation.py
.\.venv\Scripts\python.exe plot_external_validation.py
.\.venv\Scripts\python.exe verify_figure_fonts.py
```

Do not rerun into an existing inference amendment, prediction file or results directory. Inference and evaluation refuse to overwrite their first frozen outputs. Source evidence files are local prerequisites for `audit_endpoint_sources.py`; Figshare file IDs 5513951 (XLSX) and 5513954 (PDF), with hashes in the aggregate audit, identify the public original supplements. Plots use the agreed RGB colors and Times New Roman in PNG/PDF/SVG.

## Source and interpretation

Use the author-designated 839-row prospective validation file from [NCATS/herg-ml](https://github.com/ncats/herg-ml/blob/183a1ac54a43253375fc35e0f5cc7fce02eceb55/data/train_valid/validation_set.csv), pinned to commit `183a1ac54a43253375fc35e0f5cc7fce02eceb55`. The [original study](https://doi.org/10.1021/acs.jcim.0c00884) describes prospective screening of in-house compounds using a thallium-flux assay. This source was chosen before any LeadGuard external prediction. “Prospective” describes that study, not newly collected measurements for LeadGuard.

The source contains SMILES, binary activity, and assay source. Preserve published labels without inventing a concentration threshold. This is a separately sourced assay-transfer evaluation, not proof that its endpoint matches the original TDC hERG benchmark. The primary methods' precise cutoff, curve-quality/ambiguity handling, and positive-label direction must be documented for NCATS and TDC before scoring. Full primary methods were not accessible through the sources checked in this session; the abstract and repository alone do not settle those details. Do not substitute a secondary paper's reported 10 micromolar cutoff as verified evidence.

No explicit license file appeared in the inspected repository tree. Public availability does not establish redistribution permission. Raw data, structures, labels, normalization logs, and row-level audit stay under ignored `data/`; the handoff includes code, protocol, hashes, and aggregate counts only. No source model code or pickle is executed.

## Endpoint evidence follow-up

The original Wang supporting activity spreadsheet is now available locally and audited with `audit_endpoint_sources.py`. All 655 TDC rows match structures in that primary source. Its footnote explicitly assigns 1 to blockers and 0 to non-blockers. All 526 rows with numeric pIC50 values agree with an IC50 <40 micromolar blocker rule; 129 source rows have missing numeric potency (40 blockers and 89 non-blockers). This consistency check does not establish the original main methods' exact boundary or the rules used to assign those missing values. Original test CSV labels were not read; source activities for all 655 rows were inspected for endpoint provenance only.

The accessible [NCATS original preprint](https://chemrxiv.org/engage/api-gateway/chemrxiv/assets/orp/resource/item/60c749e0469df4860ef43c54/original/critical-assessment-of-artificial-intelligence-methods-for-prediction-of-h-erg-channel-inhibition-in-the-big-data-era.pdf), Modeling Datasets paragraph, explicitly specifies a 30 micromolar threshold for thallium-flux data. Table 1's 53 blockers / 786 non-blockers agrees with the pinned source CSV's 53 activity=1 / 786 activity=0. Ambiguous-curve handling and exact boundary conventions were not specified in the inspected methods.

The original confirmatory endpoint gate remains closed. No inference occurred during the evidence audit; the later user-authorized exploratory run is documented above. The [primary Wang spreadsheet](https://doi.org/10.1021/acs.molpharmaceut.6b00471.s001) metadata lists CC BY-NC 4.0; this establishes the supplement's stated terms, not permissions for the separate NCATS repository or commercial uses. Raw files remain local.

See `results/external-validation/endpoint-source-audit.json` for exact hashes, aggregate checks, evidence locations and unresolved items. The original frozen protocol and preparation artifacts are preserved. The user subsequently authorized the exploratory amendment documented above. This does not meet the original verification requirement; full primary methods and referenced assay curation details remain necessary for a future confirmatory study.

## Frozen comparison details

Preparation retained the following cohorts (label 1 is the source's positive activity class, pending the methods gate):

| Cohort | Molecules | Positive | Negative |
| --- | ---: | ---: | ---: |
| Primary: parent and scaffold disjoint | 754 | 37 | 717 |
| Secondary: parent disjoint | 796 | 43 | 753 |

Of 839 source rows, 22 were excluded for seen-parent overlap, 20 for incomplete tautomer enumeration, and one as a repeated external parent. No contradictory external parent-label groups were found. The secondary cohort includes the 754 primary molecules plus 42 shared-scaffold molecules. Class imbalance makes average precision and uncertainty particularly relevant; neither cohort is selected from model performance.

[external_validation_protocol.json](external_validation_protocol.json) specifies the complete design. The script freezes its bytes, development source, environment, 80 model/C choices, memberships, and 40 classical artifacts before reading external labels. The quantum fits will be reconstructed from saved training subsets and frozen development C choices; no external tuning is permitted.

Primary setting: parent-clean training, 128 examples, all five fixed seeds. Models: chem8 standardized RBF, angle RBF, product quantum kernel, and entangled quantum kernel. Keep standardized RBF because it was the strongest tested development control. Other budgets/regimes are secondary. No full-data refit, ensemble-score averaging, probability calibration, threshold selection, or QPU execution is introduced here.

Primary cohort: no normalized parent or normalized nonchiral Murcko scaffold shared with any of the **655 previously seen TDC rows**, including the original 132 test rows. Secondary cohort: all eligible parent-disjoint compounds, including shared scaffolds. These cohorts overlap and are not independent replications. Normalization excludes matches using both neutral nonstereo parents and canonical tautomers. External groups with contradictory labels are rejected; otherwise retain the first source row per parent. Empty scaffolds are excluded from the primary cohort. External molecules whose tautomer enumeration is incomplete are excluded. Incomplete enumeration among seen molecules is disclosed; the identity audit does not guarantee exhaustive tautomer equivalence.

Primary outcome: equal-seed mean raw-score AUROC. Two primary contrasts compare the entangled kernel with angle RBF and standardized RBF. Use paired scaffold-cluster bootstrap samples shared across models/seeds (2,000 samples, seed 20261126), with 97.5% percentile intervals for each primary contrast, providing Bonferroni family-wise 95% coverage. Report individual seed results and average precision as secondary outcomes. Fewer than 20 positives or negatives makes a cohort exploratory without promoting a different cohort. These intervals condition on fixed fitted models and do not account for development selection uncertainty.

## Reproduce and inspect

From a fresh project environment with the original benchmark and completed feature study available:

```powershell
.\.venv\Scripts\python.exe fetch_external_validation.py
.\.venv\Scripts\python.exe prepare_external_validation.py
```

Preparation intentionally refuses to overwrite `results/external-validation/preparation-freeze.json`. Preserve an existing freeze rather than rerunning against it. The fetcher preserves downloaded files and checks an existing download manifest. Source SHA-256: `637587843b0fdde01e8754fa2242da0df642a3b92f7ccb5f2d192c97e1ed4ed3`.

Outputs:

- `results/external-validation/preparation-audit.json`: aggregate class counts, overlap exclusions, normalization status, integrity checks, and unresolved gate.
- `results/external-validation/protocol-and-model-freeze.json`: protocol, code, memberships, development choices, environment, and artifact hashes.
- `results/external-validation/frozen-model-choices.csv`: all planned model/C settings, without external outcomes.
- `results/external-validation/preparation-freeze.json`: output hashes; explicit flags that external evaluation was not performed or released.
- Local only: `data/external-validation/features.csv`, `quarantine/labels.csv`, and `overlap-audit.csv`.

During preparation, public labels were inspected for counts, validity and duplicate conflicts. Separation was operational, not cryptographic blinding. The later inference run froze every prediction before the evaluation script joined external labels. Its explicit exploratory amendment preserved the unmet original endpoint gate. Any changes after inspecting performance are exploratory and need another untouched holdout for confirmation.
