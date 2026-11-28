# Active-learning implementation

The seven new Python scripts use direct top-to-bottom execution without custom functions, classes or lambdas, following the simple-executable-python skill. Small scripts are composed with `runpy` and explicit inputs rather than user-defined callable APIs.

| Script | Responsibility |
|---|---|
| `al_features.py` | Label-free chem8, Morgan, WL, quantum and diffusion features |
| `al_fit_step.py` | One training fold/refit; receives only explicit training labels; no data-file access |
| `al_label_broker.py` | Read a persisted request, reject test IDs, return allowed labels with request hash |
| `run_active_learning.py` | Grouped tuning, fixed calibration, acquisition and complete prediction freeze |
| `evaluate_active_learning.py` | Verify frozen predictions/logs, then join test labels and evaluate once |
| `validate_active_learning.py` | Synthetic unit checks and end-to-end comparison |
| `freeze_active_learning_implementation.py` | Verify prior freezes and validation evidence, hash implementation |

The scientific specification remains in `active_learning_protocol.json`; no grids, cohorts or success criteria were changed for production implementation. Synthetic validation uses one seed, 40 test rows, ten RF trees and 100 bootstrap replicates while retaining all nine arms, full candidate grids, calibration32 and train64/96/128. Synthetic group IDs are artificial and do not assert chemical independence. Synthetic outcomes are software evidence only.

The implementation freezer also verifies installed package versions against every pinned entry in `requirements-lock.txt`. Changes to code, membership, scientific specification, validation evidence or the dependency lock invalidate the freeze and require a documented amendment.

Validation checks analytic two-node walks against matrix exponentiation, atom-order invariance, WL PSD and normalization, exact alpha-zero recovery, training-only scaling, default execution refusal, forbidden test-label requests, full pipeline completion, fixed budgets, paired random acquisitions, weighted/tied-score AP against sklearn, bootstrap outputs and evaluation overwrite refusal. Actual-cohort file hashes and memberships are checked again by the implementation freeze. No actual-cohort models are fitted during this stage.

Label isolation is operational. The broker can access a vault containing all labels; it validates IDs/partitions before returning only permitted labels. This is not an operating-system sandbox or cryptographic blind. The runner never opens the label CSVs and receives no test labels. The separate evaluator opens labels only after prediction, request, membership and budget checks. Test structures may be transformed label-free, but scaling and model selection use training folds only; the acquisition reference never includes test structures.

Requests are persisted before acquisition labels are revealed. An interrupted runner may replay deterministic work and reuse an identical saved request; a changed request is rejected. A completed prediction batch or evaluation cannot be overwritten. Fit failures stop execution; the specified calibration/CV fallbacks are logged. No result-based retry, seed replacement or cohort changes are permitted.

Run validation and freeze from the project directory:

```powershell
.\.venv\Scripts\python.exe validate_active_learning.py
.\.venv\Scripts\python.exe freeze_active_learning_implementation.py
```

After implementation freeze, the explicit study commands are:

```powershell
.\.venv\Scripts\python.exe run_active_learning.py --execute
.\.venv\Scripts\python.exe evaluate_active_learning.py --execute
```

Those study commands are documented, not executed as part of implementation validation. They have no default fitting/scoring behavior. Production runner checks all frozen code/input hashes; predictions are saved under ignored `data/active-learning-v1/run/`. The evaluator requires 91,800 unique test probabilities, complete budgets/acquisition logs and valid hashes before one batch evaluation. Aggregate evaluation results would go under `results/active-learning-v1/evaluation/`.

The evaluator uses vectorized weighted AP with exact score-tie handling and component-resampling weights, verified against sklearn weighted AP. The 99% contrast intervals are conditional exploratory intervals, not independent-campaign or power guarantees. All synthetic data, labels, requests, row predictions and raw logs remain under ignored `data/`; share only aggregate validation and frozen hashes.

Resource logs record model-fit counts, checkpoint wall times, feature generation time, largest graph and memory occupied by resident feature arrays and sparse WL matrices. This memory measure excludes solver temporaries, Python object overhead and process RSS, so it must not be presented as peak process memory. Negative validation also changes test labels to verify broker-response invariance, disguises forbidden test IDs as an acquisition request, alters prediction bytes to require hash rejection before scoring, and attempts to rerun completed predictions.
