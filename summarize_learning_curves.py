import hashlib
import json
import os
from pathlib import Path

root = Path(__file__).resolve().parent
os.environ["MPLCONFIGDIR"] = str(root / "data/matplotlib-cache")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import rankdata
from sklearn.metrics import roc_auc_score

results = root / "results/learning-curves"
config_bytes = (root / "learning_curve_protocol.json").read_bytes()
config = json.loads(config_bytes)
freeze = json.loads((results / "learning-curve-freeze.json").read_text(encoding="utf-8"))
assert hashlib.sha256(config_bytes).hexdigest() == freeze["protocol_sha256"]
assert hashlib.sha256((results / "frozen-model-choices.csv").read_bytes()).hexdigest() == freeze["choices_sha256"]
assert hashlib.sha256((root / "data/learning-curve-membership.csv").read_bytes()).hexdigest() == freeze["subset_membership_sha256"]
for filename, digest in freeze["source_hashes"].items():
    assert hashlib.sha256((root / filename).read_bytes()).hexdigest() == digest
metrics = pd.read_csv(results / "learning-curve-per-seed.csv", dtype={"budget": str})
predictions = pd.read_csv(root / "data/learning-curve-test-predictions.csv", dtype={"budget": str}, keep_default_na=False)
membership = pd.read_csv(root / "data/learning-curve-membership.csv", dtype={"budget": str})
baseline = pd.read_csv(root / "results/baseline-per-seed.csv")
budgets = [str(value) for value in config["training_budgets"]]
models = config["models"]
seeds = config["seeds"]
expected_count = len(config["regimes"]) * len(budgets) * len(models) * len(seeds)
assert len(metrics) == expected_count == 240
assert not metrics.duplicated(["regime", "seed", "budget", "model"]).any()
assert len(predictions) == expected_count * 132
assert np.isfinite(predictions.probability).all() and predictions.probability.between(0, 1).all()

# Independently check the shared nested subsets and fixed validation labels.
for regime in config["regimes"]:
    for seed in seeds:
        selected = membership[(membership.regime == regime) & (membership.seed == seed)]
        previous = set()
        valid_reference = None
        for budget in budgets:
            train_ids = set(selected[(selected.budget == budget) & (selected.partition == "train")].row_id)
            valid_ids = set(selected[(selected.budget == budget) & (selected.partition == "valid")].row_id)
            assert previous.issubset(train_ids)
            assert not (train_ids & valid_ids)
            if budget != "full":
                assert len(train_ids) == int(budget)
            if valid_reference is None:
                valid_reference = valid_ids
            assert valid_ids == valid_reference
            previous = train_ids

# Ensure reused full-data references reproduce the original recorded metrics.
reference = metrics[metrics.budget == "full"].merge(baseline, on=["regime", "seed", "model"], suffixes=("_curve", "_baseline"), validate="one_to_one")
assert len(reference) == 60
for column in ["test_auroc", "test_average_precision", "test_brier", "test_sensitivity", "test_specificity"]:
    assert np.allclose(reference[column + "_curve"], reference[column + "_baseline"], atol=1e-12, rtol=0)

summary = metrics.groupby(["regime", "budget", "model"], sort=False).agg(train_rows_mean=("train_rows", "mean"), train_rows_min=("train_rows", "min"), train_rows_max=("train_rows", "max"), valid_rows_mean=("valid_rows", "mean"), validation_auroc_mean=("validation_auroc_calibrated", "mean"), auroc_mean=("test_auroc", "mean"), auroc_seed_sd=("test_auroc", "std"), average_precision_mean=("test_average_precision", "mean"), brier_mean=("test_brier", "mean"), sensitivity_mean=("test_sensitivity", "mean"), specificity_mean=("test_specificity", "mean"), flagged_fraction_mean=("test_flagged_fraction", "mean"), fit_seconds_mean=("fit_seconds", "mean")).reset_index()

# Paired scaffold-cluster bootstrap, preserving model/budget/seed alignment.
intervals = []
for regime in config["regimes"]:
    subset = predictions[predictions.regime == regime]
    rows = subset.drop_duplicates("row_id").sort_values("row_id")
    y = rows.label.to_numpy()
    matrix = []
    for budget in budgets:
        for name in models:
            for seed in seeds:
                selection = subset[(subset.budget == budget) & (subset.model == name) & (subset.seed == seed)].set_index("row_id").loc[rows.row_id]
                assert np.array_equal(selection.label.to_numpy(), y)
                matrix.append(selection.probability.to_numpy())
    scores = np.array(matrix)
    positives, negatives = int(y.sum()), int((y == 0).sum())
    ranks = rankdata(scores, axis=1)
    aucs = (ranks[:, y == 1].sum(axis=1) - positives * (positives + 1) / 2) / (positives * negatives)
    for index in range(len(scores)):
        assert np.isclose(aucs[index], roc_auc_score(y, scores[index]))
    point = aucs.reshape(len(budgets), len(models), len(seeds)).mean(axis=2)
    clusters = []
    for scaffold in rows.scaffold.unique():
        clusters.append(np.flatnonzero(rows.scaffold.to_numpy() == scaffold))
    rng = np.random.default_rng(20261125)
    boot = []
    for iteration in range(1000):
        chosen = rng.integers(0, len(clusters), size=len(clusters))
        indices = np.concatenate([clusters[index] for index in chosen])
        target = y[indices]
        positives, negatives = int(target.sum()), int((target == 0).sum())
        if positives == 0 or negatives == 0:
            continue
        ranks = rankdata(scores[:, indices], axis=1)
        aucs = (ranks[:, target == 1].sum(axis=1) - positives * (positives + 1) / 2) / (positives * negatives)
        boot.append(aucs.reshape(len(budgets), len(models), len(seeds)).mean(axis=2))
    boot = np.array(boot)
    full_index = budgets.index("full")
    for budget_index, budget in enumerate(budgets):
        for model_index, name in enumerate(models):
            low, high = np.quantile(boot[:, budget_index, model_index], [0.025, 0.975])
            paired = boot[:, budget_index, model_index] - boot[:, full_index, model_index]
            delta_low, delta_high = np.quantile(paired, [0.025, 0.975])
            intervals.append({"regime": regime, "budget": budget, "model": name, "auroc_cluster_ci_low": low, "auroc_cluster_ci_high": high, "delta_vs_full": point[budget_index, model_index] - point[full_index, model_index], "delta_cluster_ci_low": delta_low, "delta_cluster_ci_high": delta_high, "bootstrap_resamples": len(boot), "test_scaffolds": len(clusters)})
intervals = pd.DataFrame(intervals)
summary = summary.merge(intervals, on=["regime", "budget", "model"], validate="one_to_one")
summary.to_csv(results / "learning-curve-summary-with-ci.csv", index=False)

display_names = ["Morgan logistic", "Morgan random forest", "Morgan RBF SVM", "Morgan Tanimoto SVM", "PCA 4 + RBF SVM", "PCA 8 + RBF SVM"]
colors = ["#2a6f97", "#d76a24", "#3a8a59", "#95529c", "#91913c", "#cd5076"]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
figure, axes = plt.subplots(1, 2, figsize=(12, 5.8), sharey=True)
for panel, regime in enumerate(config["regimes"]):
    for index, name in enumerate(models):
        values = summary[(summary.regime == regime) & (summary.model == name)].set_index("budget").loc[budgets]
        axes[panel].plot(values.train_rows_mean, values.auroc_mean, marker="o", markersize=4, color=colors[index], label=display_names[index], linewidth=1.8)
        axes[panel].fill_between(values.train_rows_mean, values.auroc_mean - values.auroc_seed_sd, values.auroc_mean + values.auroc_seed_sd, color=colors[index], alpha=0.08)
    full = summary[(summary.regime == regime) & (summary.budget == "full")].iloc[0]
    axes[panel].set_xticks([64, 128, 256, full.train_rows_mean], ["64", "128", "256", "Full"])
    axes[panel].set_ylim(0.4, 0.95)
    axes[panel].axhline(0.5, color="#888888", linestyle=":", linewidth=1)
    axes[panel].set_xlabel("Labeled training rows (validation labels additional)")
    axes[panel].set_title("Official partitions" if regime == "official" else "Parent-clean sensitivity")
    axes[panel].grid(axis="y", alpha=0.15)
axes[0].set_ylabel("Test AUROC, five-seed mean ± seed SD")
handles, labels = axes[0].get_legend_handles_labels()
figure.legend(handles, labels, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 0.0))
figure.suptitle("LeadGuard: low-data classical learning curves", fontsize=15, fontweight="bold")
figure.text(0.5, 0.895, "Same 132 previously evaluated test rows · exploratory comparison · full-data models reused", ha="center", fontsize=9, color="#555555")
figure.tight_layout(rect=[0, 0.13, 1, 0.9])
figure.savefig(results / "learning-curves.png", dpi=180, bbox_inches="tight")
figure.savefig(results / "learning-curves.pdf", bbox_inches="tight")
plt.close(figure)

lines = ["# Low-data classical learning curves", "", "Run date: November 25, 2026. This experiment extends the original hERG baseline study. No quantum model has been evaluated.", "", "## What was run", "", "- Six classical model families at 64, 128, 256 and full available training sizes, across five prescribed split seeds and both original regimes.", "- **180 new fitted models**, plus **60 reused frozen full-data models**. Each new fit selects from three hyperparameter candidates using the fixed validation set, then uses training-only scaffold-fold probability calibration.", "- Shared, nested, approximately class-stratified subsets are generated once per regime/seed. All model families see the same rows. PCA and scaling are refit inside every training/calibration fold.", "- Official full training size is 457 rows. Parent-clean full training size varies from 388 to 394 rows (mean 389.6). Cleaned regimes alter the available data, so their scores are sensitivity analyses, not the official benchmark protocol.", "- Validation is held fixed across training budgets: 66 rows for official and 51–59 rows for parent-clean. **These labels are additional to the displayed training budget.** A 64-training-row model therefore uses 115–130 labeled development examples in total.", "- Subsampling stratifies rows, not entire training scaffolds. Outer validation/test scaffolds remain excluded, and inner calibration folds group scaffolds. The official regime retains the previously disclosed duplicate/conflicting records; the parent-clean regime uses one consistent-label parent per training row.", "- All new model choices and operating thresholds were frozen before additional test predictions. The test set was already evaluated during the original baseline study: this is an **exploratory comparison**, not new independent confirmation.", "", "![Low-data learning curves](results/learning-curves/learning-curves.png)", "", "## AUROC results", "", "Mean ± sample SD over five seeds. These seeds share the same test set and overlapping development data; they are not five independent test samples. Shaded plot bands show seed SD, not confidence intervals.", ""]
for regime in config["regimes"]:
    lines.extend(["### " + regime, "", "| Model | 64 train | 128 train | 256 train | Full train |", "|---|---:|---:|---:|---:|"])
    for name, label in zip(models, display_names):
        values = summary[(summary.regime == regime) & (summary.model == name)].set_index("budget").loc[budgets]
        cells = []
        for row in values.itertuples():
            cells.append(f"{row.auroc_mean:.3f} ± {row.auroc_seed_sd:.3f}")
        lines.append("| " + label + " | " + " | ".join(cells) + " |")
    lines.append("")

lines.extend(["## Paired uncertainty", "", "The CSV includes 95% intervals from 1,000 paired test-scaffold cluster bootstrap resamples, conditional on fitted models and the 69 test scaffolds. Resamples are shared across every model, budget and seed. The change below is low-budget mean AUROC minus the same model's full-data mean AUROC. Intervals do not include dataset-selection or hyperparameter-search uncertainty and are not adjusted for multiple comparisons. An interval containing zero does not establish equivalence or a plateau.", "", "| Regime | Model | Budget | Change vs full | 95% paired interval |", "|---|---|---:|---:|---:|"])
for row in summary[summary.budget != "full"].itertuples():
    lines.append(f"| {row.regime} | {row.model} | {row.budget} | {row.delta_vs_full:+.3f} | [{row.delta_cluster_ci_low:+.3f}, {row.delta_cluster_ci_high:+.3f}] |")
lines.extend(["", "## Limits and next experiment", "", "Only one nested subset is sampled within each of five outer split seeds. Curves mix variation from splits, selected rows, tuning and calibration. They need not be monotonic, especially with few labels. Probability calibration can also change ranking when its estimated direction is unstable; AUROC here uses calibrated probabilities, matching the original baseline study.", "", "Use validation performance to design the next quantum comparison. Reuse the saved subset membership and identical training-only molecular features. Compare against matched 4/8-feature classical models and strong full-fingerprint models. A gap between compressed and full-feature classical models is not evidence for quantum advantage.", "", "The assay threshold targets at least 90% validation sensitivity, but does not guarantee 90% test sensitivity. Average precision, Brier score, sensitivity, specificity, flagged fraction, runtime, selected parameters and retained training sizes are available in the per-seed and summary CSVs. Predictions remain research estimates and are not clinical safety assessments.", "", "## Reproduce", "", "Use Python 3.12 and `requirements-lock.txt`, fetch and audit the data, and first reproduce `run_baselines.py` to recreate ignored full-data model artifacts. In a copy without existing learning-curve outputs, run:", "", "```powershell", ".\\.venv\\Scripts\\python.exe run_learning_curves.py", ".\\.venv\\Scripts\\python.exe summarize_learning_curves.py", "```", "", "The runner refuses to overwrite its freeze file. Input checksums, exact nested subset membership, choices and source hashes are preserved. Raw structures, row-level test predictions and fitted models stay in ignored `data/`; aggregate outputs are in `results/learning-curves/`.", "", "Verification: all 240 evaluation records and 31,680 row predictions present; nested subsets and fixed validation membership checked; all 60 reused full-data metric records match the original results; source/protocol hashes verified; vectorized AUROC independently checked against scikit-learn.", ""])
report_text = "\n".join(lines)
interpretation = "## What the curves suggest\n\n- Official random forest test AUROC is 0.759 / 0.787 / 0.781 / 0.794 at 64 / 128 / 256 / full training rows. Its paired low-budget-minus-full intervals all include zero; this does not prove equal performance or a plateau.\n- Parent-clean random forest scores 0.727 / 0.780 / 0.827 / 0.820. The 64-minus-full AUROC change is -0.093, with an unadjusted 95% paired scaffold interval approximately [-0.150, -0.021]. Differences at 128 and 256 are inconclusive.\n- Matched 4/8-feature PCA models generally remain weaker than full-fingerprint baselines. Their nonmonotonic curves can reflect shifting PCA representations, subset composition, tuning and calibration. More training labels do not guarantee an observed increase on this particular test set.\n- Probability calibration needs attention at small sample sizes: the official 64-row Tanimoto model has mean Brier score 0.258. Ranking quality alone is insufficient for an assay decision tool.\n- A reasonable next experiment is a pre-specified quantum comparison at 64 and 128 training rows, with the same fixed additional validation labels and both cleaning regimes. Select circuit details using validation only. Require comparison against full-fingerprint RBF/random-forest models as well as matched-feature controls.\n\n## Paired uncertainty"
report_text = report_text.replace("## Paired uncertainty", interpretation)
(root / "LEARNING_CURVES.md").write_text(report_text, encoding="utf-8")
verification = {"status": "passed", "evaluated_models": len(metrics), "row_predictions": len(predictions), "full_reference_records_verified": len(reference), "nested_subsets_verified": True, "fixed_validation_verified": True, "protocol_sha256": freeze["protocol_sha256"]}
(results / "verification.json").write_text(json.dumps(verification, indent=2), encoding="utf-8")
print(summary[["regime", "budget", "model", "validation_auroc_mean", "auroc_mean", "auroc_seed_sd", "delta_vs_full"]].to_string(index=False))
print(json.dumps(verification, indent=2))
