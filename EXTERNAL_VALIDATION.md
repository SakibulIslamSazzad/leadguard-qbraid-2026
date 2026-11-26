# External validation preparation

Status: dataset preparation and evaluation design only. No external predictions or performance results have been computed. Scoring is not released until the endpoint evidence gate below is resolved.

## Source and interpretation

Use the author-designated 839-row prospective validation file from [NCATS/herg-ml](https://github.com/ncats/herg-ml/blob/183a1ac54a43253375fc35e0f5cc7fce02eceb55/data/train_valid/validation_set.csv), pinned to commit `183a1ac54a43253375fc35e0f5cc7fce02eceb55`. The [original study](https://doi.org/10.1021/acs.jcim.0c00884) describes prospective screening of in-house compounds using a thallium-flux assay. This source was chosen before any LeadGuard external prediction. “Prospective” describes that study, not newly collected measurements for LeadGuard.

The source contains SMILES, binary activity, and assay source. Preserve published labels without inventing a concentration threshold. This is a separately sourced assay-transfer evaluation, not proof that its endpoint matches the original TDC hERG benchmark. The primary methods' precise cutoff, curve-quality/ambiguity handling, and positive-label direction must be documented for NCATS and TDC before scoring. Full primary methods were not accessible through the sources checked in this session; the abstract and repository alone do not settle those details. Do not substitute a secondary paper's reported 10 micromolar cutoff as verified evidence.

No explicit license file appeared in the inspected repository tree. Public availability does not establish redistribution permission. Raw data, structures, labels, normalization logs, and row-level audit stay under ignored `data/`; the handoff includes code, protocol, hashes, and aggregate counts only. No source model code or pickle is executed.

## Frozen design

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

Public labels are inspected for aggregate counts, validity, and duplicate-label conflicts during preparation. This is operational separation, not cryptographic blinding. Future inference must consume the feature file without joining quarantined labels, freeze every prediction, then join labels once for the planned report. Verify every saved hash and resolve endpoint evidence before that run. Any changes after inspecting performance are exploratory and need another holdout.
