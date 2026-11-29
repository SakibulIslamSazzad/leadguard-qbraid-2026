# Empirical interpretation for the article

This is a post-evaluation reporting audit. It reads existing aggregate outputs and adds no fitting, holdout access, rescoring, model selection, confidence interval or significance test. Historical development/transfer studies remain exploratory and are not pooled with the frozen study as independent replications.

## Primary result: use the whole frozen criterion

The quantum-mixture active arm has mean normalized AP learning-curve area 0.640465; WL has 0.660479, Chem8 0.633473 and matched diffusion 0.616878. These are means over five acquisition seeds sharing one test cohort, not five independent external campaigns. The primary score is (AP96+2AP128+AP160)/4, not AUROC or trapezoidal PR-AUC.

| Quantum minus comparator | Mean difference | Frozen 99% interval | Positive seeds | Individual criterion |
|---|---:|---:|---:|---|
| Chem8 active | +0.006992 | [−0.027952, +0.047753] | 3/5 | Fail |
| Morgan active | +0.143669 | [+0.082876, +0.199236] | 4/5 | Pass |
| WL active | −0.020014 | [−0.072008, +0.032054] | 2/5 | Fail |
| RF active | +0.096393 | [+0.043503, +0.143409] | 4/5 | Pass |
| Diffusion active | +0.023587 | [−0.006882, +0.051089] | 4/5 | Fail |

All five were co-primary. Joint success required each interval's lower limit >0, each mean difference ≥0.02 and ≥4/5 positive seeds. Two individual passes do not satisfy joint success. Intervals crossing zero neither establish equivalence nor prove absence of a useful effect; the WL comparison also does not establish quantum inferiority. Do not claim a powered null result.

## What the uncertainty does and does not cover

The saved intervals use 10,000 paired resamples of 162 joint scaffold/document components, shared across arms/checkpoints/seeds, with equal seed aggregation. All resamples were valid. Per-contrast 99% percentile intervals implement the frozen approximate Bonferroni familywise-95% scheme for five contrasts. They are conditional on the fitted trajectories and test composition; they do not resample full acquisition campaigns, assay protocols or future sites. Show seed points separately and label them as descriptive variation, never confidence intervals.

The quantum-active minus quantum-random seed differences include both signs. The existing descriptive policy contrasts should remain secondary, without new post-hoc significance claims or selection of a favorable seed/budget. The final-budget AP is not a replacement primary endpoint.

## Biological and data limitations

The test cohort has 680 parents (333 positives, 347 negatives). All 680 contain at least one tier-C contributing source; no fully verified-method test subset is available. The endpoint is an exploratory pooled patch-clamp hERG classification with incomplete assay-condition metadata. It is not a validated clinical cardiotoxicity model, a prospective wet-lab campaign, or an assay-harmonized confirmatory trial. Scaffold/document separation addresses recorded grouping, not all biological or provenance confounding.

Every method pays for 32 calibration labels plus 64/96/128 training labels, yielding 96/128/160 total. The calibrator is fitted on those 32 labels and participates in acquisition; those same labels cannot supply independent calibration validation. Tuning is not equal across every representation: quantum, diffusion and WL have 12 candidates, while Chem8, Morgan and RF have 3. Report this rather than claiming equal compute. There were 135 checkpoints and 2,970 model fits, with no recorded fallbacks.

## Compiler evidence is separate

The pilot planned 432 records from 24 source evolutions across eight fixed molecules, three pipelines, two targets and three seeds. It retained 336 verified records, 72 upstream failures and 24 final-fidelity failures. These are correlated workload conditions, not 432 independent molecules. Upstream failures are not evidence that ZX rewrites are mathematically invalid. Successful-case-only gate counts cannot replace the failed full-pipeline resource criterion.

The versioned follow-up passed 24 source imports and 108 synthetic import/rewrite checks. One fixed circuit's controls pass at levels 0/1 and fail at levels 2/3 under unchanged tolerances. This localizes a problem, but does not establish a universal repaired compiler or activate the new importer in the original benchmark. No QPU, finite-shot study, hardware fidelity or computational speedup was demonstrated. The Lean proofs certify exact contracts, not the importer, Qiskit or floating-point calculations.

## Article-ready result paragraph

In the frozen retrospective hERG acquisition study, quantum-mixture active learning achieved a mean normalized average-precision learning-curve area of 0.6405, compared with 0.6605 for the bond-aware WL arm. The quantum-minus-WL difference was −0.0200, with a conditional paired-component 99% interval of [−0.0720, 0.0321]. Although contrasts against Morgan and random-forest arms satisfied their individual criteria, three of five co-primary contrasts did not; the prespecified joint quantum-increment criterion was therefore not met. These results concern one incompletely assay-characterized test cohort and do not establish equivalence, quantum inferiority, biological benefit or computational advantage.

## What would strengthen the next study

Curate a genuinely new, assay-compatible cohort with adequate provenance, prespecify power/precision targets from development information, and freeze all changes before predictions. Investigate the unexpectedly weak classical arms using development data, implementation checks and appropriate broader baselines; do not retune them on the consumed test set. Reproduce a suitable graph predictor only after auditing its pretraining/data provenance. Keep any compiler repair symmetrically applied, versioned, validated and frozen before a new complete resource run. These are future studies, not edits to the completed evidence.
