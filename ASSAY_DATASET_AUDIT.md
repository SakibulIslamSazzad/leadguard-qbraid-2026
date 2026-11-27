# Assay compatible hERG dataset audit

ChEMBL 37 provides a feasible candidate dataset for the proposed label-budget study after conservative assay, measurement and molecular-overlap filtering. The current version-2 audit retains **3,689 previously unseen normalized parents**, including **3,593 whose scaffolds are also absent from prior data**. This is a source-compatibility and feasibility result, not a model result or proof of experimental assay equivalence.

**Current outputs are in `results/assay-audit-v2/`.** Version 1 is superseded: description review caught a radioligand-displacement entry that also mentioned patch clamp. Version 2 excludes displacement/radiolabel descriptions and requires an explicit inhibition/current statement in addition to a patch method/platform. Both versions and their source history are preserved locally; no criteria were changed using model performance.

## Source and biological definition

The [ChEMBL REST service](https://chembl.gitbook.io/chembl-interface-documentation/web-services/chembl-data-web-services) reported ChEMBL_37, released May 1, 2026, before and after the download. Target CHEMBL240 is the human KCNH2/hERG single protein, with UniProt Q12809. The snapshot includes all 19,130 target IC50 activities and 4,829 target assay records, with exact queries and hashes for 28 downloaded pages/metadata files. This pins returned bytes; the live API itself is not a version-specific endpoint.

The new endpoint defines positive as IC50 <=10 micromolar and negative as IC50 >10 micromolar for candidate human hERG current-inhibition patch-clamp assays. It does not reuse Wang's or NCATS's different threshold labels. Numeric values are converted only from recognized molar units. Missing, approximate and boundary-ambiguous measurements do not become negative labels. Censored-only records can support definite classification but never an invented exact IC50 or pIC50.

Assay evidence requires a direct human target assignment with confidence 9, an explicit patch-clamp method/recognized platform, an inhibition/current statement, and no annotated variant/mutation. Generic electrophysiology descriptions, flux/fluorescence, displacement/radioligand evidence and ambiguous platform-only descriptions stay outside the core candidate pool. Absence of a mutation annotation is not independent confirmation of a wild-type construct; original methods still need review.

The database's broad B/F/T assay categories are not sufficient to establish method identity. We retained source descriptions and IDs instead. Human target species also differs from assay host species: human hERG may be expressed in CHO or HEK cells. [ChEMBL's target-confidence guidance](https://chembl.gitbook.io/chembl-interface-documentation/frequently-asked-questions/chembl-data-questions) and [host-species guidance](https://chembl.gitbook.io/chembl-data-deposition-guide/common-data-issues) explain those distinctions.

## Curation results

| Stage | Count |
| --- | ---: |
| Downloaded hERG IC50 activity records | 19,130 |
| Quality-eligible explicit-patch/inhibition records | 4,164 |
| Their assay groups / documents | 902 / 875 |
| Records remaining after conflict, normalization and old-identity exclusions | 3,933 |
| Unique unseen parents after aggregation | 3,689 |
| Also scaffold-disjoint from all prior structures | 3,593 |

Record counts and parent counts are different. Same-label repeats are aggregated into a single parent; contradictory definite labels quarantine the entire normalized-parent group. In version 2, 30 conflicting parent groups account for 88 removed measurements. Another 50 measurements have incomplete normalization and 93 otherwise eligible measurements overlap previously seen parents. Sequential exclusions and their precedence are saved, so their counts reconcile to the source total.

| Candidate cohort | Parents | Positive | Negative | Scaffolds | With exact potency summary |
| --- | ---: | ---: | ---: | ---: | ---: |
| Unseen parent | 3,689 | 1,740 | 1,949 | 2,196 | 2,526 |
| Unseen parent and prior-scaffold disjoint | **3,593** | **1,704** | **1,889** | **2,163** | **2,465** |

The broader cohort includes 1,163 censored-only parents. They are usable only for the definite binary labels established by their bounds. Exact potency summaries use the median of within-assay median log10 nM measurements, then convert to pIC50; these summaries do not make conditions identical across different assays.

Identity checks cover all **1,494 prior source rows**: 655 benchmark structures and all 839 NCATS structures, including rows excluded in the previous external preparation. Their outcomes were not read. Grouping uses neutral nonstereo parents and canonical tautomers; raw structures remain available locally. All retained candidate enumerations completed within the fixed limits. Twenty-three seen rows reached enumeration limits, so exhaustive tautomer-equivalence exclusion is not guaranteed.

## Partition feasibility

Scaffold and document relationships were combined into connected components, so a document linking multiple scaffolds cannot leak across a joint split. Components were assigned by one fixed, structure-based hash rule at approximately 20% test allocation. The rule was not rerolled based on class counts.

| Cohort | Grouping | Probe held out | Positive / negative | Remaining |
| --- | --- | ---: | ---: | ---: |
| Unseen parent | Scaffold | 706 | 330 / 376 | 2,983 |
| Unseen parent | Scaffold and document | 692 | 335 / 357 | 2,997 |
| Prior-scaffold disjoint | Scaffold | 688 | 325 / 363 | 2,905 |
| Prior-scaffold disjoint | **Scaffold and document** | **680** | **333 / 347** | **2,913** |

The stricter cohort has 774 joint components; the largest contains 114 parents. Thus document/scaffold grouping does not collapse the dataset into a single dominant component. All four fixed probes pass the declared descriptive count gates. These are feasibility probes, not final sealed-test memberships or a power calculation.

The candidate pool has ample counts for the proposed 64 initial training labels, 32 calibration labels and two batches of 32 acquired labels. Total budgets remain 96/128/160. An actual group-respecting development/calibration/pool allocation, acquisition-start support and a development-only power analysis must still precede the final protocol freeze. No individual test outcomes have been joined to model predictions, because no predictions exist in this audit.

## Remaining assay limitations

Among 870 assay groups contributing retained unseen measurements, only 127 descriptions explicitly mention voltage, five mention exposure time, and none match the temperature-description rule. Structured cell-type metadata are present for 447. These are description-coverage counts, not evidence that temperature or exposure was uncontrolled or absent in the experiments. All eligible records have document IDs and years; retained source years span 2006–2025, not measurement dates.

Twelve largest retained assay groups were inspected at description level. Their original document IDs, DOI links and bibliographic metadata are in `original-methods-review-queue.json`. This is a review queue, not a completed full-methods audit. Review human construct/variant status, temperature, voltage protocol, exposure, fit quality and platform for those source blocks, then extend condition strata or quarantine incompatible blocks before confirmation. Do not pool them under a claim of identical experimental conditions.

**Recommendation:** use the 3,593-parent prior-scaffold-disjoint cohort as the candidate pool for the next design stage, with joint scaffold/document grouping. Complete the source-methods review and the development/calibration/acquisition allocation before freezing the new study. Keep flux/binding assays and the consumed NCATS cohort outside the primary endpoint. No model has been trained or evaluated, and no confirmatory holdout has been released.

## Reproduction and artifacts

Use the project environment and retain the raw snapshot locally:

```powershell
.\.venv\Scripts\python.exe fetch_chembl_assay_audit.py
.\.venv\Scripts\python.exe initialize_assay_audit.py
.\.venv\Scripts\python.exe audit_chembl_assays.py
.\.venv\Scripts\python.exe verify_chembl_assay_audit.py
.\.venv\Scripts\python.exe fetch_assay_review_sources.py
```

Use a fresh output copy: the audit refuses to overwrite completion files. An existing normalization cache is hashed and reused with the same normalization rules. On a fresh machine, initialization creates an empty cache and the audit computes every required structure from scratch; cache choice can change input hashes but must not change retained results under the pinned environment/source. The version-1 source/cache and outputs are preserved locally for traceability; version 2 removes 99 quality-eligible measurements and 94 previously unseen parents after the description-based correction.

Shared aggregate outputs in `results/assay-audit-v2/` include `assay-audit.json`, `method-counts.csv`, `record-exclusions.csv`, `split-feasibility.csv`, `retained-relations.csv`, source-metadata and verification records. Forty-eight input/output/raw-snapshot hash checks passed, alongside parent uniqueness, censoring, source-count reconciliation and structure/label alignment checks. Code and protocol are in the repository; raw structures, row-level measurements, labels and candidate memberships remain in ignored `data/` folders.

ChEMBL 37 is the source of the derived audit counts and tables. Its database is [CC BY-SA 3.0](https://chembl.gitbook.io/chembl-interface-documentation/frequently-asked-questions/general-questions); retain attribution and applicable share-alike terms when redistributing adapted data. ChEMBL-derived aggregate audit data are provided under those terms. This does not change the license of unrelated project code or establish permissions for the older source datasets.
