# Quantum assisted hERG study methodology

LeadGuard currently studies prediction of an off-target ion-channel liability. This is one component of drug discovery: it does not discover a therapeutic mechanism, establish on-target potency, or prove cardiac safety. The proposed next study asks whether quantum-derived molecular information helps choose which compounds to assay when labels are scarce.

The recommended contribution is an **assay-aware, budget-matched evaluation of quantum-assisted active learning under scaffold shift**, with a strong classical fallback. Its novelty is provisional. Quantum kernels, kernel mixtures, quantum graph walks, uncertainty estimation, and active learning each have prior art. A rigorous comparison of their combined decision value is the research question, not an already established advantage.

## What the literature already does

| Method family | Representative primary literature | Consequence for this project |
| --- | --- | --- |
| Fingerprint/descriptor QSAR with RF, boosting, SVM and neural models | [Siramshetty et al. 2020](https://doi.org/10.1021/acs.jcim.0c00884); [representation benchmark 2024](https://doi.org/10.1021/acs.jcim.3c01301) | Strong chemical baselines and representation audits are essential. |
| Molecular graph attention and uncertainty | [AttenhERG 2024](https://link.springer.com/article/10.1186/s13321-024-00940-y) | Graph models, reliability analysis and unfamiliar-scaffold evaluation already exist for hERG. |
| Structure-based screening and ML scoring | [HERGAI 2025](https://doi.org/10.1186/s13321-025-01063-8) | Docking is a complementary model input, not an experimental safety label. |
| Molecular redesign and multiple cardiac channels | [CardioGenAI 2025](https://link.springer.com/article/10.1186/s13321-025-00976-8) | Generating lower-predicted-hERG analogues is not itself a new contribution. |
| Quantum QSAR and mixed kernels | [Q2SAR 2025 preprint](https://arxiv.org/abs/2506.14920); [2026 extension](https://arxiv.org/abs/2607.11701) | Quantum/classical kernel combination is established. Comparisons must retain full-information classical models. |
| Auditable residual quantum contribution | [QBioFusion-QSAR 2026 preprint](https://arxiv.org/abs/2606.21213) | Morgan-anchored quantum mixtures and activity-cliff audits are already studied. Repeated splits in that paper did not establish an overall mean-MCC improvement. |
| Quantum graph kernels | [Cao and Wang 2025](https://journals.aps.org/pra/abstract/10.1103/k2nx-d649) | Quantum walks on molecular graphs are prior art; our finite CPU summaries are a different, small implementation. |
| Quantum and molecular active learning | [Quantum active learning 2025](https://journals.aps.org/pra/abstract/10.1103/c8q9-6vy7); [molecular OOD evaluation 2026](https://pubmed.ncbi.nlm.nih.gov/41584114/) | Include random acquisition and strong classical acquisition policies; active learning can lose. |
| hERG calibration | [Physiology-informed conformal preprint 2026](https://scispace.com/papers/physiology-informed-calibration-of-herg-cardiotoxicity-ytmphfvlhsfp) | Calibration alone is not a novel hERG contribution or proof of improved ranking. |
| Experimental quantum-assisted generation | [KRAS study 2025](https://www.nature.com/articles/s41587-024-02526-3) | Synthesized biological hits are meaningful evidence, but do not by themselves establish computational quantum advantage. |

An 18-source matrix with publication status, access depth, implications and remaining checks is in `literature-study.json`. This is a targeted scoping review through November 26, 2026, not a systematic review or a certification that no overlapping paper exists. Abstract-only findings are marked. In particular, some quantum articles are preprints, and the scaffold-calibration paper in the matrix has an August 2026 online date but a February 2027 issue date. No results from different datasets or endpoints are combined into a leaderboard.

The [data-dependent learning analysis by Huang et al.](https://arxiv.org/abs/2011.01938) explains why a large quantum feature space is not sufficient evidence for advantage. Separately, [uncertainty/active-learning evaluation](https://pmc.ncbi.nlm.nih.gov/articles/PMC10633997/) and a [recent scaffold-calibration benchmark](https://pubmed.ncbi.nlm.nih.gov/42679554/) motivate measuring calibration and actual selection utility separately. Conformal coverage under exchangeability must not be presented as guaranteed under scaffold or assay shift.

## The candidate research gap

**Question:** At an equal experimental-label budget, does adding quantum-derived molecular similarity improve learning and assay prioritization for a consistently defined hERG endpoint on unseen scaffolds, beyond matched classical additions and classical acquisition strategies?

The bounded gap is the joint evaluation: assay-specific labels, genuinely new scaffolds, identical label accounting, a quantum component that can receive zero weight, matched classical alternatives, and end-to-end cost reporting. Our search did not establish an existing study with that exact combination; it did establish substantial adjacent work. Full-text review and citation tracing of the closest studies remain prerequisites to a publication novelty claim.

Our results motivate the design rather than validate it. At parent-clean/128, chem8 RBF scores 0.856 development AUROC, pure quantum walk 0.755, WL 0.760, and the quantum/chem8 concatenation 0.792. These reused validation results do not justify replacing the classical predictor. They motivate testing whether a limited quantum addition is useful for acquisition while allowing the model to fall back to classical features.

**Null hypothesis:** after matched tuning and label accounting, quantum augmentation does not improve the learning curve over the strongest classical acquisition pipeline. A null result is a valid outcome. Neither the old 655-row benchmark nor any of the 839 already inspected NCATS rows can supply an untouched confirmatory cohort.

## Proposed methodology

### 1 Define one biological endpoint

Primary task: binary human hERG inhibition, with positive label defined prospectively as IC50 <=10 micromolar and negative as IC50 >10 micromolar, using comparable functional patch-clamp measurements with explicit units and quality metadata. This is a proposed new task, not a relabeling of Wang or NCATS. Store continuous pIC50 as well, for a secondary regression analysis if data support it.

Select a pinned public source/release only after verifying assay identity, species, target confidence, measurement relation, concentration units and reuse terms. Preserve censored measurements; include them in binary analysis only if their bounds unambiguously determine the label, otherwise exclude with a reason. Do not turn missing potency into a negative label. Resolve repeat measurements within a comparable assay by a prespecified rule; quarantine contradictory labels and analyze their sensitivity separately. Flux assays and binding assays belong in separately declared transfer analyses, not an unmarked pooled endpoint.

Audit normalized molecular identity against **all 655 old benchmark rows and all 839 NCATS source rows**, including previously excluded external rows. Group salts, stereochemical equivalents and tautomers conservatively, recording normalization limits. Split parent groups and scaffold groups together. Record document date separately from database ingestion/release date when considering a temporal split.

### 2 Separate design, acquisition and confirmation

Use historical development data for engineering only. A new assay-compatible dataset needs a development partition, a fixed calibration partition, an acquisition pool and a sealed scaffold-disjoint test cohort. Test labels must not be visible to model selection, acquisition, checkpoint selection or calibration. Hold assay/document groups together where possible; otherwise report the shared-source limitation. No pretrained embedding with unknown source overlap should enter the confirmatory core.

The proposal uses 64 initial training labels, 32 fixed calibration labels, and two batches of 32 queried labels: **total label budgets 96, 128 and 160**, corresponding to training sizes 64, 96 and 128. Calibration labels are counted for every method, including methods that do not use them. No class balancing using unqueried pool labels is allowed. Single-class starts, insufficient calibration support and failed trajectories must be reported rather than silently redrawn.

Use five acquisition seeds with paired initial sets and identical starting pools. Develop policies on scaffold-grouped folds, then freeze the full algorithm and all checkpoint predictions before a single batch evaluation of the sealed test labels. Repeated seeds on one test set are not independent external replications.

### 3 Preserve a strong classical anchor

Retain chem8 RBF, Morgan/Tanimoto, Morgan RBF, RF/boosted-tree models and bond-aware WL. Add one fixed pretrained graph model only if its training-data provenance can be audited. Select the classical anchor using development-only grouped validation, not test scores or a small compressed representation imposed for the quantum model.

Let K_C be that normalized classical kernel and K_Q the quantum-derived kernel. Test

`K_mix = (1-alpha) K_C + alpha K_Q`, with alpha in [0,0.1,0.25,0.5,1].

Include alpha=0 explicitly. Select alpha, regularization and all feature scaling inside training-only grouped folds. Positive mixing weights and PSD base kernels preserve PSD. The same mixture must also be tested with a **classical diffusion kernel**, a classical descriptor kernel and a WL addition. Matching only the final classifier is insufficient if representations or tuning budgets differ.

Primary quantum candidate: the already specified continuous-time graph-walk summaries, with its existing fixed chemical channels and walk-time profile grid. Apply an RBF kernel to those summaries. No new Hamiltonian weights are fitted against external outcomes. This is a test of quantum-walk geometry, not a new graph-walk algorithm or a proven hard-to-simulate kernel. The earlier 8-qubit fidelity map can be an explicitly secondary comparison, not another outer-validation search for a winning circuit.

### 4 Isolate acquisition value from model value

Run a small factorial comparison:

| Predictor | Acquisition |
| --- | --- |
| Classical anchor | Uniform random |
| Classical anchor | Uncertainty plus fixed scaffold-diversity rule |
| Classical plus quantum mixture | Uniform random |
| Classical plus quantum mixture | The identical uncertainty/diversity rule |
| Classical plus diffusion mixture | The identical uncertainty/diversity rule |

Also retain a pure diversity-sampling baseline. Use exactly the same batch sizes, pool restrictions and query accounting. The primary contrast is quantum-mixture active learning versus the best classical active-learning policy frozen on development folds; quantum versus matched diffusion is a key attribution contrast. Comparing quantum active learning only with classical random sampling would confound the two effects.

Estimate uncertainty with a prespecified scaffold-bootstrap ensemble and probability calibration fitted on inner out-of-fold training predictions. The fixed calibration set is used for reporting probability quality and prediction-set diagnostics, not for choosing acquisition policies after seeing their outcomes. Choose the uncertainty/diversity trade-off on development data, then freeze it. Count every newly acquired experimental label, failed query, rerun and compute cost. Offline revealing of existing labels is retrospective replay, not a wet-lab discovery campaign.

### 5 Measure useful improvement

Proposed primary endpoint: normalized trapezoidal area under the **test average-precision versus total-label-budget curve** at budgets 96/128/160, evaluated once after all trajectories/checkpoints are frozen. Average precision suits an imbalanced blocker label but is not a clinical safety metric. No checkpoint may be selected on test performance.

Secondary: AUROC learning curves; Brier score/log loss; sensitivity at a threshold frozen from development; calibration and abstention coverage/error; acquired scaffold diversity; elapsed time and resource cost. With only 32 calibration labels, class-conditional coverage may be poorly supported or unavailable; report that directly. Do not promise distribution-free coverage under scaffold shift.

Use paired test-scaffold bootstrap resamples shared across all policies, budgets and seeds; report intervals conditional on the fixed trajectories. Aggregate seeds before testing the primary contrast. Also report the spread over acquisition seeds and development partitions, without treating them as independent test cohorts. Simulate power from development data and define feasibility requirements before the new test freeze. Two primary contrasts (best classical and matched diffusion) require a prespecified multiplicity adjustment. Data insufficiency is a reason to stop or label the study exploratory, not to choose a friendlier holdout.

### 6 Test whether quantum computation is actually necessary

For our current small graph walks, exact classical simulation is straightforward. A predictive gain would therefore support quantum-derived features, not quantum computational advantage. A hardware experiment should follow a useful development signal, not substitute for one.

For a fixed small molecule subset, separately compare exact simulation, finite-shot simulation, noisy simulation and QPU measurements if accessible. Report position-register size ceil(log2 atom count), state preparation for localized starts, padded states, Hamiltonian synthesis, two-qubit gates/depth, all initial states/times, shots, mitigation/calibration runs, queue time, circuit execution and postprocessing. Estimate features first, then use a classical kernel on those measured features. Log the total measurement cost; do not assume graph loading, exponentiation or readout is free. Re-estimate performance degradation rather than substituting ideal scores for noisy ones.

Predictive improvement, fewer assay labels, successful biological validation and computational speedup are four different claims. Each needs its own evidence. This study can succeed as a rigorous benchmark even when alpha=0 is selected or no quantum increment appears.

## Scope and execution order

The assay-source feasibility step is now completed at audit level: [ASSAY_DATASET_AUDIT.md](ASSAY_DATASET_AUDIT.md) documents the pinned ChEMBL 37 candidate pool and the version-2 description correction. There are 3,593 previously unseen, prior-scaffold-disjoint candidate parents; a fixed joint scaffold/document probe separates 680 and leaves 2,913. This is not a locked experimental protocol or completed source-condition review. The next stage is the original-methods review queue and group-respecting development/calibration/acquisition allocation.

The immediate deliverable is a reproducible methodology and literature matrix, not another result from the consumed holdout. Before running anything new:

1. Finish full-text/citation review of the closest quantum-mixture, hERG calibration and OOD acquisition studies; narrow the novelty statement accordingly.
2. Audit an assay-compatible source and its unseen-molecule counts without model predictions. Establish that a fresh cohort, calibration set and acquisition pool are feasible.
3. Convert `research_methodology_proposal.json` into a locked protocol, fixing data versions, acquisition rules, power/feasibility gates, hyperparameter budgets and success thresholds.
4. Run a development-only retrospective replay; stop the quantum branch if it cannot add repeatable value beyond the matched classical additions.
5. Only then release one untouched evaluation and, if justified, a resource-limited QPU pilot.

For the hackathon, this can support a transparent compound-review and next-assay recommendation demo, with existing negative/uncertain results visible. For a publication, it needs the new endpoint-compatible cohort and a justified novelty comparison. A later medicinal-chemistry phase would require measured on-target potency, multi-channel risk assessment and real assay validation. Quantum electronic-structure embedding is a separate longer-term route; it should not be added to this pipeline without a chemically meaningful active space and classical accuracy/cost references.
