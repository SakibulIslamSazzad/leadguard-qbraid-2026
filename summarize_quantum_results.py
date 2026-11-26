import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata
from sklearn.metrics import roc_auc_score

root = Path(__file__).resolve().parent
results = root / "results/quantum-kernels"
config_bytes = (root / "quantum_kernel_protocol.json").read_bytes()
config = json.loads(config_bytes)
freeze = json.loads((results / "quantum-freeze.json").read_text(encoding="utf-8"))
assert hashlib.sha256(config_bytes).hexdigest() == freeze["protocol_sha256"]
assert hashlib.sha256((root / "run_quantum_kernels.py").read_bytes()).hexdigest() == freeze["source_sha256"]
assert hashlib.sha256((root / "requirements-lock.txt").read_bytes()).hexdigest() == freeze["requirements_sha256"]
assert hashlib.sha256((results / "frozen-model-choices.csv").read_bytes()).hexdigest() == freeze["choices_sha256"]
assert hashlib.sha256((root / "data/learning-curve-membership.csv").read_bytes()).hexdigest() == freeze["subset_membership_sha256"]
metrics = pd.read_csv(results / "quantum-per-seed.csv")
predictions = pd.read_csv(root / "data/quantum-test-predictions.csv", keep_default_na=False)
features = pd.read_csv(results / "kernel-diagnostics.csv")
resources = pd.read_csv(results / "circuit-resources.csv")
assert len(metrics) == 240 and len(predictions) == 31680
assert not metrics.duplicated(["regime", "budget", "seed", "model"]).any()
assert metrics.reference_reused.sum() == 80
assert np.isfinite(predictions.score).all() and predictions.probability.between(0, 1).all()
assert features.minimum_eigenvalue.min() >= -1e-8
assert len(features) == 640 and freeze["qiskit_statevector_checks"] == 640
assert resources.qpu_calls.sum() == 0

classical = pd.read_csv(root / "results/learning-curves/learning-curve-per-seed.csv", dtype={"budget": str})
classical = classical[classical.budget.isin(["64", "128"])].copy()
classical["budget"] = classical.budget.astype(int)
reference = metrics[metrics.reference_reused].merge(classical, on=["regime", "budget", "seed", "model"], suffixes=("_quantum", "_classical"), validate="one_to_one")
assert len(reference) == 80
for left, right in [("test_auroc_calibrated", "test_auroc"), ("test_brier", "test_brier"), ("test_sensitivity", "test_sensitivity"), ("test_specificity", "test_specificity")]:
    left_name = left + "_quantum" if left + "_quantum" in reference.columns else left
    right_name = right + "_classical" if right + "_classical" in reference.columns else right
    assert np.allclose(reference[left_name], reference[right_name], atol=1e-12, rtol=0)

summary = metrics.groupby(["regime", "budget", "model", "family", "dimensions"], sort=False).agg(auroc_mean=("test_auroc_raw", "mean"), auroc_seed_sd=("test_auroc_raw", "std"), calibrated_auroc_mean=("test_auroc_calibrated", "mean"), validation_auroc_mean=("validation_auroc_raw", "mean"), average_precision_mean=("test_average_precision_raw", "mean"), brier_mean=("test_brier", "mean"), sensitivity_mean=("test_sensitivity", "mean"), specificity_mean=("test_specificity", "mean"), flagged_fraction_mean=("test_flagged_fraction", "mean"), fit_seconds_mean=("fit_seconds", "mean"), test_seconds_mean=("test_seconds", "mean")).reset_index()
names = list(config["full_fingerprint_references"])
for dimensions in config["dimensions"]:
    for family in config["families"]:
        names.append(family + "_d" + str(dimensions))
intervals = []
contrasts = []
rank_checks = 0
for regime in config["regimes"]:
    for budget in config["training_budgets"]:
        subset = predictions[(predictions.regime == regime) & (predictions.budget == budget)]
        rows = subset.drop_duplicates("row_id").sort_values("row_id")
        y = rows.label.to_numpy()
        matrix = []
        for name in names:
            for seed in config["seeds"]:
                selection = subset[(subset.model == name) & (subset.seed == seed)].set_index("row_id").loc[rows.row_id]
                assert np.array_equal(selection.label.to_numpy(), y)
                matrix.append(selection.score.to_numpy())
        scores = np.array(matrix)
        positives, negatives = int(y.sum()), int((y == 0).sum())
        ranks = rankdata(scores, axis=1)
        auc = (ranks[:, y == 1].sum(axis=1) - positives * (positives + 1) / 2) / (positives * negatives)
        for index in range(len(scores)):
            assert np.isclose(auc[index], roc_auc_score(y, scores[index]))
            rank_checks += 1
        point = auc.reshape(len(names), 5).mean(axis=1)
        clusters = []
        for scaffold in rows.scaffold.unique():
            clusters.append(np.flatnonzero(rows.scaffold.to_numpy() == scaffold))
        assert len(clusters) == 69
        rng = np.random.default_rng(20261125)
        bootstrap = []
        for iteration in range(1000):
            chosen = rng.integers(0, len(clusters), size=len(clusters))
            indices = np.concatenate([clusters[index] for index in chosen])
            target = y[indices]
            positives, negatives = int(target.sum()), int((target == 0).sum())
            if positives == 0 or negatives == 0:
                continue
            ranks = rankdata(scores[:, indices], axis=1)
            auc = (ranks[:, target == 1].sum(axis=1) - positives * (positives + 1) / 2) / (positives * negatives)
            bootstrap.append(auc.reshape(len(names), 5).mean(axis=1))
        bootstrap = np.array(bootstrap)
        for index, name in enumerate(names):
            low, high = np.quantile(bootstrap[:, index], [0.025, 0.975])
            intervals.append({"regime": regime, "budget": budget, "model": name, "auroc_cluster_ci_low": low, "auroc_cluster_ci_high": high, "bootstrap_resamples": len(bootstrap)})
        for dimensions in config["dimensions"]:
            quantum_name = "quantum_entangled_d" + str(dimensions)
            quantum_index = names.index(quantum_name)
            controls = ["matched_rbf_d" + str(dimensions), "quantum_product_d" + str(dimensions), "matched_rff_d" + str(dimensions), "morgan_random_forest", "morgan_rbf_svm"]
            for control in controls:
                control_index = names.index(control)
                deltas = bootstrap[:, quantum_index] - bootstrap[:, control_index]
                low, high = np.quantile(deltas, [0.025, 0.975])
                primary = dimensions == 8 and control in ["matched_rbf_d8", "quantum_product_d8"]
                contrasts.append({"regime": regime, "budget": budget, "dimensions": dimensions, "model": quantum_name, "control": control, "primary": primary, "auroc_delta": point[quantum_index] - point[control_index], "paired_ci_low": low, "paired_ci_high": high, "positive_interval": bool(low > 0), "negative_interval": bool(high < 0)})
summary = summary.merge(pd.DataFrame(intervals), on=["regime", "budget", "model"], validate="one_to_one")
summary.to_csv(results / "quantum-summary.csv", index=False)
contrasts = pd.DataFrame(contrasts)
contrasts.to_csv(results / "paired-contrasts.csv", index=False)
new_metrics = metrics[~metrics.reference_reused]
negative_slopes = int((new_metrics.sigmoid_slope < 0).sum())
verification = {"status": "passed", "evaluated_models": len(metrics), "new_models": len(new_metrics), "reused_references_verified": len(reference), "row_predictions": len(predictions), "qiskit_statevector_checks": 640, "positive_semidefinite_kernel_blocks": len(features), "independent_auroc_checks": rank_checks, "negative_new_calibration_slopes": negative_slopes, "qpu_calls": 0}
(results / "verification.json").write_text(json.dumps(verification, indent=2), encoding="utf-8")

lines = ["# First quantum-kernel comparison: 64 and 128 training examples", "", "Run date: November 25, 2026. Exact local simulation, no QPU jobs or hardware advantage claim. All plots use Times New Roman and red/green/blue groupings.", "", "## Outcome", "", "The current fixed quantum circuits do not establish a predictive advantage. The 8-qubit entangled model has a small positive mean difference against matched RBF in the original 64-row setting, but this is not consistent across sizes or cleaning regimes. Full-fingerprint classical models remain stronger in the observed means. This finding applies to these circuits and encodings; it is not a conclusion about all quantum methods.", "", "![Eight-qubit comparison](results/quantum-kernels/quantum-comparison-d8.png)", "", "![Paired effects](results/quantum-kernels/quantum-paired-differences.png)", "", "## Protocol and fairness", "", "Reuse the exact saved low-data memberships for two regimes, two training budgets and five seeds. Each new kernel family uses the same training-only 4/8-component PCA, standardization and arctan angle mapping. PCA/scaling are refit inside each of the three scaffold-grouped calibration folds. Validation labels remain additional: 66 original or 51–59 parent-clean rows.", "", "Matched RBF uses gamma=1/(d*training-angle variance). Its Fourier control uses 256 fixed-seed random features. Both quantum kernels use H initialization and two RZ/RY encoding rounds. The entangled map inserts a directed CNOT ring between rounds; the product map omits the ring. A final common unitary would cancel in a fidelity kernel, so the entangler is deliberately between encoding rounds. The kernel is squared state overlap.", "", "Select C from 0.1/1/10 by raw validation AUROC with the same candidate budget for all new families. Fit a training-OOF sigmoid using a fixed high-C logistic regression, then set an operating threshold for at least 90% validation sensitivity. New kernels share this calibration procedure. Existing full-fingerprint references retain their original frozen scikit-learn calibration; they are broader performance controls, not identical-preprocessing ablations.", "", "**Primary AUROC here uses raw decision scores for every model**, including reused controls. Calibrated AUROC is stored separately. Earlier classical reports used calibrated probabilities; the stored calibrated metrics of all 80 reused references match those reports exactly. New matched controls use bounded angles, whereas the earlier PCA baselines used standardized, unbounded PCA features: they should not be silently equated.", "", "All 160 new model choices were frozen before test feature construction or predictions; 80 full-fingerprint models were reused. The same 132 test rows had already been evaluated in earlier studies. The entire comparison is exploratory and needs external confirmation. The primary contrasts were predeclared as 8-qubit entangled minus matched RBF and minus product kernel. Four-qubit and remaining contrasts are secondary. Circuit dimension was not selected on test outcomes.", "", "## Test AUROC", "", "Mean ± sample SD over five seeds; seeds share the same test set and overlapping development data. Q=quantum circuit feature map. RFF=random Fourier features. No model was chosen as a winner using these test tables.", ""]
for regime in config["regimes"]:
    lines.extend(["### " + regime, "", "| Model | 64 training rows | 128 training rows |", "|---|---:|---:|"])
    for name in names:
        cells = []
        for budget in config["training_budgets"]:
            row = summary[(summary.regime == regime) & (summary.budget == budget) & (summary.model == name)].iloc[0]
            cells.append(f"{row.auroc_mean:.3f} ± {row.auroc_seed_sd:.3f}")
        lines.append("| " + name + " | " + " | ".join(cells) + " |")
    lines.append("")
lines.extend(["## Predeclared primary contrasts", "", "Delta is entangled minus control mean AUROC. Percentile 95% intervals use 1,000 paired resamples of the 69 raw test-scaffold clusters, holding fitted models fixed. They do not include training-resampling, search, dataset-selection or external-validation uncertainty. Intervals are unadjusted for multiple comparisons; these exploratory intervals cannot establish a general advantage. All secondary contrasts are in `results/quantum-kernels/paired-contrasts.csv`.", "", "| Regime | Training rows | Control | AUROC delta | Paired 95% interval |", "|---|---:|---|---:|---:|"])
for row in contrasts[contrasts.primary].itertuples():
    lines.append(f"| {row.regime} | {row.budget} | {row.control} | {row.auroc_delta:+.3f} | [{row.paired_ci_low:+.3f}, {row.paired_ci_high:+.3f}] |")
lines.extend(["", "## Verification and resources", "", "- 240 evaluated models, 31,680 row predictions, 480 validation candidates, all source/protocol/subset hashes checked.", "- Batched complex128 statevector evolution independently matched 640 Qiskit circuit statevectors at tolerance 1e-11. All 640 training kernel blocks are symmetric and positive semidefinite within numerical tolerance. No kernel-matrix repair was needed.", "- Four/eight qubits use 16/256 amplitudes per state. The product feature map has 20/40 single-qubit gates and depth 5; the entangled map adds 4/8 CNOTs and depth 9/13. These are logical feature-state preparation counts, not compiled hardware or full overlap-circuit resources.", "- Kernel construction is quadratic in sample count, and this simulation's overlap calculation additionally scales with 2^d. These small circuits are straightforward to simulate classically. Product-map overlaps also factorize into single-qubit contributions.", "- No finite-shot or hardware-noise evaluation was performed. Circuit pair counts are resource estimates, not QPU jobs. Feature-preparation timing is shared across four kernels and should not be summed as four independent preparations.", f"- Negative training-OOF sigmoid slopes occurred in {negative_slopes} of 160 new models. Raw and calibrated ranking metrics are kept distinct; low-data probability calibration remains a separate risk.", "- Kernel concentration/effective rank and PCA explained variance are recorded per fold in `kernel-diagnostics.csv`; runtime, Brier score, sensitivity and specificity are in per-seed/summary CSVs. Do not interpret predicted liability as clinical safety.", "", "## What to do next", "", "Do not tune the circuit repeatedly against these test results. First investigate feature compression and encoding on validation folds, retaining exact matched-feature and strong classical controls. Any new positive result needs an external scaffold holdout or prospective confirmation. An application demo can already present the honest classical-versus-quantum comparison; the research roadmap should explain what evidence would justify a larger quantum experiment.", "", "## Reproduction", "", "In a fresh reproduction copy, fetch and audit the dataset, then reproduce the original baselines and low-data curves to recreate ignored model artifacts. Run `run_quantum_kernels.py`, `summarize_quantum_results.py`, and `plot_quantum_results.py`. Existing quantum freeze files are intentionally protected from overwrite. Exact environment: `requirements-lock.txt`. Protocol: `quantum_kernel_protocol.json`.", "", "Raw structures, fitted models and row predictions remain in ignored `data/`. Only code, aggregate results and diagrams are shared. Times New Roman must be installed to reproduce the requested typography; font files are not redistributed. Qiskit circuit diagrams are human-readable text, not executable OpenQASM despite the legacy `.qasm.txt` suffix.", "", "Primary implementation reference for the Fourier control: https://scikit-learn.org/stable/modules/generated/sklearn.kernel_approximation.RBFSampler.html", ""])
(root / "QUANTUM_RESULTS.md").write_text("\n".join(lines), encoding="utf-8")
print(contrasts[contrasts.primary].to_string(index=False))
print(json.dumps(verification, indent=2))
