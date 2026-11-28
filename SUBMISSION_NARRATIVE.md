# LeadGuard seven slide submission narrative draft

Working narrative for the drug-discovery challenge. This is an outline, not the submitted slide deck. Startup eligibility is unresolved pending the organizers' response to the user's Discord message. Replace the pilot-results section only from the completed frozen benchmark, including failures.

## Slide 1 Lead selection needs auditable liability evidence

LeadGuard evaluates early-discovery hERG liability prediction and the feasibility of its proposed quantum graph features. The intended decision is prioritizing compounds for further safety assays; outputs are not clinical safety determinations. Show a simple workflow: molecular structures → endpoint and provenance audit → classical/quantum comparison → assay-prioritization research decision.

Speaker note: The prototype is a reproducible analysis pipeline. Do not claim a deployed clinical tool, experimentally discovered drug or validated wet-lab savings.

## Slide 2 Define the task before comparing models

The new task is human hERG patch-clamp IC50 at a 10 µM cutoff. The audited cohort has 3,593 fresh normalized parents without historical scaffold overlap. Fixed joint scaffold/document grouping reserves 680 test molecules; each of five seeds starts with 64 training and 32 calibration labels. Two acquisitions of 32 yield total budgets96/128/160. Unknown assay conditions are retained explicitly in an exploratory pooled analysis.

Speaker note: All test molecules have at least one source whose original methods remain unresolved. Broad endpoint compatibility does not establish condition-harmonized data. Group-based separation and provenance are features of the evaluation, not proof of biological transportability.

## Slide 3 Test a defined quantum contribution

The quantum representation uses continuous-time walks on a bond-weighted molecular graph, localized atom starts and permutation-invariant channel-transfer/return summaries. Mix its RBF kernel with a chemical-descriptor anchor, allowing zero quantum weight. Compare against chem8, Morgan, WL, random forest and matched diffusion under the same label budgets and acquisition rule. Freeze predictions before one test evaluation.

Speaker note: The Hamiltonian is a graph Laplacian, not molecular electronic structure. The current implementation is an exact CPU simulation, and these small walks are classically tractable. No claim of computational speedup.

## Slide 4 The predictive comparison did not support an increment

Primary mean normalized AP learning-curve area: WL0.6605, quantum mixture0.6405, chem80.6335, diffusion0.6169. The quantum mixture did not meet the prespecified joint success rule. Its adjusted intervals against WL, chem8 and diffusion included zero. Report all nine arms in supporting material and retain the strongest classical control.

Speaker note: Do not replace the primary learning-curve result with a favorable final checkpoint, seed or weaker comparator. The test holdout is now consumed. This result motivates a bounded feasibility investigation, not a post hoc predictive success claim.

## Slide 5 Can the same quantum computation be cheaper to implement

The separate label-free compiler pilot selects eight molecules by size and fixed hash, uses five or six position qubits, and freezes24 shared unitaries at times1/2/4. Compare standard Qiskit compilation with ZX full and ZX teleport on line/all-to-all targets and three compiler seeds:432 planned final records. Every compiled unitary, physical-start distribution and molecular summary must agree with its reference.

Completed pilot result: all432 planned records retained;336 valid,72 blocked by twelve phase-parser failures,24 rejected after final compilation. Standard132/144 valid; ZX full105/144; ZX teleport99/144. The all-cases-correct primary gate failed, so no overall CX-reduction success claim is made. Show results/zx-pilot-v1/pilot-status.png and retain timing/resource costs. Final-verification failures affect the standard baseline too; their cause remains unresolved. A separately versioned interoperability/verification followup is proposed, not executed.

Speaker note: Gate reduction, if observed, is a compiler resource result. It does not imply improved property prediction or measured hardware fidelity. No QPU or noisy-shot experiment is included in this pilot.

## Slide 6 A realistic route to an application advantage

Use the classical graph model as a serious baseline. Any new predictive quantum representation requires a separate development study and fresh compatible holdout. Before hardware claims, measure preparation, all-start feature readout, shots, compilation, noise sensitivity and classical simulation cost. Only continue a quantum branch when it clears both a useful application-effect criterion and a defensible resource case.

Speaker note: This is a proposed path to establish or reject a useful quantum contribution. The existing evidence has not established an advantage over classical molecular-property prediction. Explain why that unresolved hypothesis is worth testing rather than presenting it as a completed result.

## Slide 7 Deliverables and requested collaboration

Private repository prototype: dataset audit, frozen protocols, standalone scripts, validation checks, complete comparison records and reproducibility hashes. Request an eligible startup-led collaboration and assay-domain expertise. The judges' access, final slides and Discord submission instructions must be confirmed before submission.

Speaker note: The user reports contacting the organizers; no positive eligibility response has been received in this conversation. A team post is not a legal-entity qualification. Do not name a startup as lead without its agreement and organizers' registration guidance.

## Evidence to use when assembling the deck

- `results/active-learning-v1/evaluation/RESULTS.txt`: completed predictive results and limitations.
- `results/zx-pilot-v1/implementation-status.json`: validated/frozen pilot implementation.
- `results/zx-pilot-v1/benchmark-complete.json`: use only after the current run finishes.
- `zx_pilot_protocol.json`: prespecified primary metric, correctness and failure rules.
- `HACKATHON_ALIGNMENT.md`: official-page requirements and project interpretation.

Use Times New Roman for plots; standard compilation blue, ZX full red and ZX teleport green. Add compiler results only after final artifact verification. Organizer instructions and eligibility remain separate from technical readiness.
