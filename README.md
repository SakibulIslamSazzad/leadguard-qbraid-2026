# qBraid drug discovery exploration

Initial direction: **LeadGuard — assess hERG liability under limited labels and unfamiliar molecular scaffolds.** This is a research hypothesis, not a demonstrated quantum advantage or a clinical safety assessment.

Private team repository: https://github.com/SakibulIslamSazzad/leadguard-qbraid-2026

Assay-source audit: [ASSAY_DATASET_AUDIT.md](ASSAY_DATASET_AUDIT.md) documents a ChEMBL 37 candidate cohort of 3,689 previously unseen parents, including 3,593 also disjoint from prior scaffolds. A fixed joint scaffold/document feasibility probe separates 680 candidates while leaving 2,913. Source-condition review is still required; no models or new holdout evaluation were run. Active outputs are `results/assay-audit-v2/`; version 1 is superseded by a documented assay-description correction.

Research direction: [LITERATURE_METHODOLOGY.md](LITERATURE_METHODOLOGY.md) maps established methods and proposes assay-aware, budget-matched quantum-assisted active learning under scaffold shift. The 18-source evidence matrix is `literature-study.json`; `research_methodology_proposal.json` is a proposal, not a preregistered or executed study. Quantum kernels, graph walks, residual kernel mixtures and calibration already have prior art; novelty of the combined evaluation remains provisional.

The initial audit and six classical baseline families are documented in [RESULTS.md](RESULTS.md). See [TEAM_SETUP.md](TEAM_SETUP.md) to share the prepared source bundle through a private GitHub repository and reproduce the environment.

The 64/128/256/full training-size experiment is documented in [LEARNING_CURVES.md](LEARNING_CURVES.md), with saved protocol and aggregate results under `results/learning-curves/`.

The first exact-simulation 4/8-qubit kernel comparison at 64 and 128 training examples is complete: see [QUANTUM_RESULTS.md](QUANTUM_RESULTS.md). These fixed circuits did not establish a predictive advantage. New primary AUROC uses raw decision scores; calibrated metrics remain separately available.

Figures use **Times New Roman**, a red/green/blue palette and vector PDF/SVG exports. See [FIGURE_STYLE.md](FIGURE_STYLE.md).

A subsequent **validation-only feature study** selected eight chemical descriptors (chem8), improving mean development AUROC to 0.816 versus 0.667 for PCA-8. No new test data was accessed. The fixed quantum maps still show no consistent improvement over the matched chem8 RBF. See [FEATURE_VALIDATION.md](FEATURE_VALIDATION.md); these are selection-stage development results requiring independent confirmation.

A **development-only molecular quantum-walk study** now compares graph-derived RBF features with matched classical diffusion, bond-aware WL and retained Morgan/chem8 controls. At parent-clean/128, mean validation AUROC is 0.755 for quantum walks, 0.702 for diffusion, 0.760 for WL, 0.792 for the quantum+chem8 hybrid and 0.856 for chem8 alone. The planned quantum-versus-diffusion interval includes zero; no consistent quantum advantage is established. See the molecular graph walk follow-up in [QUANTUM_RESULTS.md](QUANTUM_RESULTS.md) and `results/walk-validation/`. No original-test or NCATS data was read by this follow-up.

## Challenge requirements reviewed November 25, 2026

Official source: https://account.qbraid.com/hackathons/2026/quantum-applications

The drug-discovery track seeks small-molecule property prediction that improves hit or lead decisions. Submission needs 5–8 slides, a private prototype repository shared with judges, and a credible validation/scaling roadmap. Benchmarks are optional. Judges assess potential quantum advantage, practical impact, and roadmap realism.

Deadline: December 2, 2026 at 11:59 PM Central = December 3 at 12:59 AM Eastern. Aim to finish December 1. Judging December 3; notification December 4; winner presentation December 7.

Status (user report, November 25): Discord registration completed and a new team started. Startup-led legal-entity eligibility remains unverified. Academic and student partners are allowed. Exact submission steps are on Discord and have not been verified here. No external posting has been performed by this assistant.

## Candidate ideas and choice

| Approach | Strength | Main risk | Decision |
|---|---|---|---|
| Small quantum kernel plus classical fingerprints for hERG | Small public benchmark; directly measurable decision task | Compression and classical kernels may explain all benefit | Recommended short prototype |
| Quantum electronic-structure descriptors for metabolism | Physical route to future quantum value | Molecular preparation, active-space validation and endpoint linkage exceed a short sprint | Longer-term alternative |
| Quantum generative molecule design | Attractive demo | Hard to validate novelty, synthesis and ADMET in one week | Defer |

The recommendation is based on feasibility, not evidence that it will outperform classical models. A 4–8-qubit circuit is classically simulable and cannot establish computational quantum advantage.

## Proposed experiment

Use the TDC **hERG** benchmark (binary labels, official scaffold split, AUROC). The webpage advertises 648 compounds, but the audited official archive has 655 rows representing 648 distinct isomeric structures. Do not substitute the much larger hERG Central dataset silently. Label 1 means blocker and 0 means non-blocker. Data reuse terms remain ambiguous, so raw data stays local.

1. Preserve official test partition and baseline membership; audit duplicates, conflicting labels and scaffold overlap. Report a separately named parent-clean sensitivity analysis. Fit preprocessing exclusively inside each training fold.
2. Classical baselines: Morgan fingerprint Tanimoto SVM, regularized logistic regression, random forest and an RBF SVM. Include a baseline on exactly the compressed features used by the quantum model.
3. Fit a training-only reduction to 4–8 features. Build a shallow angle-encoding circuit with entanglement. Evaluate fidelity kernels locally and an optional convex mixture with the classical kernel. Select mixture weight and hyperparameters on validation data only.
4. Use fixed learning-curve subsets (e.g. 64/128/256 and full available training size), shared splits and comparable tuning budgets. Repeat training/validation seeds without choosing the best test seed.
5. Report AUROC, AUPRC, calibration and false-negative rate at a validation-selected operating threshold. Assess assay prioritization retrospectively at a fixed budget; do not equate this with proven laboratory savings.
6. Report paired uncertainty intervals, runtime, circuit counts, shot budgets and noise sensitivity. Add entanglement-off and classical Fourier/random-feature controls. Kernel construction scales quadratically in sample count; disclose this cost.
7. Keep the test set untouched until choices are frozen. If results are inconclusive or classical wins, report that result and use it to define the next experiment.

Product concept: a chemist supplies SMILES and receives an estimated hERG liability, applicability warning, and a ranked list for further assays. Any abstention/calibration rule must be validated; scaffold shift weakens ordinary exchangeability assumptions. Do not label a compound safe or a drug discovered.

## One-week roadmap

- Nov 25: requirements, eligibility investigation and verified local environment.
- Nov 26: obtain and audit benchmark; reproduce classical baselines.
- Nov 27: implement kernel and matched-feature controls.
- Nov 28–29: learning curves, ablations and uncertainty estimates.
- Nov 30: freeze experiments; build a small reviewable demo.
- Dec 1: prepare seven slides: problem, workflow, quantum hypothesis, prototype, comparisons, resources/limitations, roadmap.
- Dec 2: reproduce results and submit through the verified Discord instructions if eligible.

## Local environment

Use the isolated `.venv` in this folder. No global Python packages need modification.

```powershell
.\.venv\Scripts\python.exe smoke_check.py
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

For exact versions use `requirements-lock.txt`. To obtain and audit the data, run `fetch_benchmark.py` then `audit_dataset.py`. The baseline experiment is split into `run_baselines.py` (validation selection then frozen test evaluation) and `summarize_results.py` (uncertainty and report). Use a fresh results directory for reproduction; the experiment refuses to overwrite frozen choices. Full instructions are in `TEAM_SETUP.md`.

`environment-check.json` records smoke-check results; `requirements-lock.txt` records resolved versions. No credentials are needed for local simulation. qBraid hardware access and credits can be configured later through the user's account.

## Primary references

External assay-transfer results: see [EXTERNAL_VALIDATION.md](EXTERNAL_VALIDATION.md). A user-authorized exploratory amendment preceded frozen predictions; the original confirmatory endpoint gate remains unmet. On 754 scaffold-disjoint molecules, parent-clean 128-example training yields mean AUROC 0.720 for standardized RBF, 0.682 for angle RBF, 0.709 for the quantum product kernel and 0.687 for the entangled kernel. Both planned entangled-versus-classical intervals include zero. All seeds and secondary comparisons are reported; no supported quantum advantage is claimed.

- Challenge: https://account.qbraid.com/hackathons/2026/quantum-applications
- TDC benchmark and protocol: https://tdcommons.ai/benchmark/admet_group/overview/
- hERG benchmark: https://tdcommons.ai/benchmark/admet_group/20herg/
- qBraid SDK setup: https://docs.qbraid.com/v2/sdk/user-guide/overview
- qBraid provider setup: https://docs.qbraid.com/v2/sdk/user-guide/providers/getting-started
- RDKit installation: https://www.rdkit.org/docs/Install.html
- Organizer-recommended chemistry perspective: https://doi.org/10.1021/acs.jctc.2c00574 (linked by organizer; full text was not accessible in this review).

## Candidate partition freeze

The completed active-learning evaluation did not meet the joint quantum-increment criterion; its holdout is consumed. The separate [ZX resource-pilot protocol](ZX_PILOT_PROTOCOL.md) specifies a label-free, size-stratified compiler comparison. Its protocol/selection freeze does not execute compilation or change the predictive study.

Runner/evaluator code and synthetic validation are described in [the implementation guide](ACTIVE_LEARNING_IMPLEMENTATION.md). Both study commands require explicit execution flags and frozen hashes. Implementation validation does not fit actual study models or score the actual holdout.

Admission and analysis rules are now specified in [the frozen active-learning protocol](ACTIVE_LEARNING_PROTOCOL.md): exploratory pooled patch-clamp replay, nine arms, five seeds, total label budgets 96/128/160. The condition-harmonized confirmatory gate remains closed. Runner implementation and its verification/hash freeze come before model fitting.

See [assay methods and partitions](ASSAY_METHODS_AND_PARTITIONS.md) for the provisional 3,593-molecule cohort freeze, five initial sets and source-methods limitations. No models were run; confirmatory methods and analysis gates remain open.

## ZX pilot implementation status

The isolated ZX environment passed 14 checks and all24 common sources were frozen before comparison. The completed432-case benchmark has336 valid records,72 blocked by parser failures and24 final-verification failures. The primary engineering criterion was not met. See [results](results/zx-pilot-v1/BENCHMARK_RESULTS.txt), [summary figure](results/zx-pilot-v1/pilot-status.png), [followup proposal](ZX_FOLLOWUP_PROPOSAL.md), [implementation details](ZX_PILOT_IMPLEMENTATION.md) and [hackathon alignment](HACKATHON_ALIGNMENT.md).

## ZX diagnostic followup completed

The separately frozen v2 diagnostics validated direct import on all24 common sources and108 synthetic import/rewrite cases at the original tolerances. All24 saved final-compilation failures were reconciled; fixed controls reproduce loss at levels2/3 but pass at0/1 on the selected diagnostic case. Small-angle controls identify a plausible specialization mechanism; exact pass attribution remains open. No revised resource benchmark has run. See [diagnostic findings](ZX_V2_DIAGNOSTICS.md) and [Discord recruitment draft](DISCORD_RECRUITMENT_POST.md).
