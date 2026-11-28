# Frozen active-learning comparison, version 1

27 November 2026. The full executable specification is `active_learning_protocol.json`; assay admission is `assay_admission_rules.json`. This is a locally frozen exploratory retrospective protocol, not external preregistration or a powered confirmatory trial. No current-cohort models or predictions were produced to choose these rules.

## Admission decision

Admit the existing 3,593-parent audit-v2 cohort for pooled human hERG patch-clamp IC50 replay at the 10 µM threshold. Preserve record-quality, censoring, parent-conflict and prior-identity exclusions unchanged. Unknown temperature, voltage, exposure or host details do not automatically exclude otherwise qualified records. Positive evidence of an incompatible endpoint does exclude them. No annotated variants are admitted; missing variant annotations do not establish sequence-verified wild type.

Tier A requires original-method verification of platform, cell, voltage, exposure and temperature. Tier B has original methods with some unknown conditions; tier C is curator-description-qualified only. The sentinel review establishes one B source and eleven C sources; all unreviewed sources remain C. Multiple-source molecules retain every provenance link and tier. These fields are reporting variables, not predictive inputs. The cohort is broadly endpoint-compatible, not condition-harmonized. The harmonized confirmatory gate remains closed; this decision opens an exploratory comparison only.

Contradictory new evidence requires a dated amendment before scoring, retaining original assignments for surviving molecules. Post-scoring evidence is post hoc. No favorable cohort replacement or split reroll is allowed.

## Fair comparison

All arms share the fixed 680-molecule holdout, 32 calibration molecules and the same 64 initial training molecules within each of five seeds. Two batches of 32 give training sizes 64/96/128 and **total label costs 96/128/160**. Calibration labels are used to fit a fixed sigmoid for acquisition and predictions; they are not independent calibration-validation data. Historical design data are additional research overhead.

| Model | Acquisition |
|---|---|
| chem8 RBF SVC | uncertainty + diversity; random; diversity only |
| Morgan Tanimoto SVC | uncertainty + diversity |
| Bond-aware WL SVC | uncertainty + diversity |
| Morgan random forest | uncertainty + diversity |
| chem8 + quantum graph-walk kernel mixture | uncertainty + diversity; random |
| chem8 + matched diffusion kernel mixture | uncertainty + diversity |

Nine arms, five seeds, three checkpoints. Quantum and diffusion use identical graphs, summaries, fixed times 1/2/4, mixture weights 0/0.25/0.5/1 and C grid 0.1/1/10. Alpha zero must remain available. These are classically computed graph-walk features, not simulations of molecular electronic structure or hERG binding.

Hyperparameters are chosen inside current training only, using joint-component-grouped cross-validation and average precision. Preprocessing fits only the relevant training fold. Quantum and diffusion each have twelve grid candidates; chem8, Morgan and RF each have three, WL twelve. Report this tuning-cost difference rather than claiming equal computation.

The acquisition score is half the percentile rank of calibrated probability uncertainty and half Morgan distance from training, calibration and already selected batch molecules. Greedy selection updates diversity, not the model, within a batch. Fixed SHA256 tie rules, random orders, calibration failures and CV fallbacks are specified in JSON. Random controls share exactly the same acquisitions across their two models. Pool labels are revealed only after selected IDs are persisted; test labels belong to the final evaluator.

## Analysis and decision rule

Primary outcome is normalized trapezoidal area under held-out average precision versus **total labels**: `(AP96 + 2*AP128 + AP160)/4`, then equal average across seeds. Average precision itself uses the [scikit-learn AP definition](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html), not trapezoidal PR area. Grouped tuning follows [StratifiedGroupKFold](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.StratifiedGroupKFold.html); the installed dependency lock governs execution.

Five co-primary contrasts compare quantum AL against each of the four classical AL pipelines and matched diffusion AL. Use 10,000 paired bootstrap resamples of the 162 joint test components, shared across arms, seeds and checkpoints. Report 99% percentile intervals per contrast, an approximate Bonferroni familywise 95% procedure. These are conditional intervals for fixed fitted trajectories, not selection-adjusted evidence for new campaigns.

An exploratory increment requires **all five** lower interval limits above zero, all five mean gains at least **0.02 absolute normalized learning-curve area**, and positive differences in at least four of five seeds for every contrast. The threshold is a research target, not a clinically validated benefit. No power simulation has been completed and no 80% power claim is allowed. Report each seed and leave-one-seed-out ranges; overlapping seeds are not independent trials. Failure is inconclusive/no supported increment, not proof of equivalence.

Secondary outcomes include AUROC, AP at each budget, Brier/log loss, sensitivity/specificity at p=0.5, random-policy comparisons, acquisition diversity, condition-evidence subsets and resource costs. Evidence-tier subsets need at least 20 test molecules and five per class; otherwise report insufficient support. They cannot replace the primary cohort or justify a success claim.

## Execution gate and amendments

Before any current-cohort fitting, implement the runner and separate evaluator, verify them with synthetic data and freeze their code hashes. Required checks cover walk mathematics, feature/kernel validity, grouped preprocessing, deterministic acquisition, label access, calibration and budget accounting. Validate and hash all **91,800** checkpoint test probabilities before a single batch evaluation joins test labels. No interim test scoring or best-seed/checkpoint selection.

Invalid features, material non-PSD kernels, failed fits, missing predictions or hash mismatches stop execution; do not drop unsuccessful seeds. Amendments require a new version and a reason before results are accessed. The freeze verifier reads membership structures and hashes existing files; it does not fit models or compute cohort performance.

This specification supersedes proposal choices for a bootstrap uncertainty ensemble, OOF calibration, time-profile search, a development-selected classical champion and optional descriptor/QPU branches. Those were proposals, not executed commitments. The original partition/audit files remain unchanged. We selected a fixed-budget sigmoid, fixed times and explicit classical comparators to make the planned experiment finite and reviewable.

Reproduce the specification check with `.venv\Scripts\python.exe freeze_active_learning_protocol.py`. The immutable hash manifest is `results/active-learning-v1/protocol-freeze.json`. Later implementation must preserve these scientific rules or record an explicit amendment.
