# Candidate methods review and partition freeze

Prepared 27 November 2026. No model fitting, predictions or performance-based split selection occurred in this step.

## Methods evidence

The largest twelve retained source documents were reviewed through accessible primary manuscripts and supporting information. One manuscript provides a detailed hERG method: [Micheli et al., 2016](https://doi.org/10.1021/acs.jmedchem.6b00972), author-manuscript PDF pages 31–32 (printed 30–31). It describes inducible HEK293 hERG cells, Rapid ICE/QPatch HTX, tail-current inhibition and IC50 estimation. The holding potential is −80 mV; the sequence includes −50 mV for 200 ms, +20 mV for 4.8 s and −50 mV for 5 s. Standard combined compound exposure is five minutes. Test concentrations are 0.1, 1 and 10 µM in 0.1% DMSO. Assay temperature and explicit wild-type sequence verification remain unknown. Culture induction times are not compound exposure times.

The other eleven documents remain unresolved for detailed assay conditions. Accessible synthesis supplements and main-text discussion are not proof of a complete electrophysiology protocol. Missing access is not evidence of incompatibility. No additional exclusions were inferred from it. The machine-readable review records source URLs, hashes and unknown fields in `results/study-partitions-v1/assay-methods-review.json`; downloaded originals remain local under ignored `data/assay-methods-review/`.

This is a sentinel review, not verification of all contributing documents. The cohort is description-qualified functional patch-clamp data at a common 10 µM threshold; it must not be called condition-harmonized or a fully verified wild-type cohort. A source-methods admission decision remains a confirmatory release gate. Any later contradictory evidence requires an explicit cohort amendment, retaining original assignments for surviving molecules rather than rerolling the test set.

## Frozen candidate membership

The audit-v2 joint scaffold/document holdout is preserved exactly. Within the 3,593 fresh parents with no historical scaffold overlap:

| Partition | Molecules | Role |
|---|---:|---|
| Test | 680 | Shared untouched prediction holdout, 333 positive / 347 negative |
| Calibration | 32 | Shared across all seeds and policies; labels count in budget |
| Initial training | 64 per seed | Five fixed initial sets, identical across competing policies |
| Acquisition pool | 2,817 per seed | Labels queried only through the eventual frozen acquisition protocol |

Calibration and initial training were selected by fixed SHA256 ordering of entire joint components, without labels. Exact-size greedy selection favors smaller components; this selection bias is disclosed rather than hidden through label balancing. All five seeds contain both classes; no rerolls were made. Test, calibration, initial training and initial pool have no shared parents, scaffolds or source documents within a seed. Training and pool may share groups after acquisition, as expected; test and calibration remain separated.

Initial total label budget is 96, then 128 and 160 after two batches of 32. Historical development labels are additional research overhead. Local labels are quarantined in separate CSVs, but blinding is operational rather than cryptographic: dataset curation already examined labels and class counts.

Run `.venv\Scripts\python.exe freeze_study_partitions.py` to verify/reproduce. Membership files are local under `data/study-partitions-v1/`. Aggregate counts and SHA256 provenance are under `results/study-partitions-v1/`. Existing hashes must match on rerun; changed inputs require a new version.

## Next gate

Freeze the admissibility rule for unknown assay conditions and the full active-learning analysis protocol: models, acquisition policies, tuning, calibration use, primary metric, paired inference and power limitations. Only then run the matched classical, diffusion and quantum-assisted comparison. This membership freeze is not a preregistration, a completed methods audit or evidence of quantum advantage.
