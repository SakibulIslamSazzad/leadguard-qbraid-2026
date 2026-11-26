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

results = root / "results"
config = json.loads((root / "baseline_protocol.json").read_text(encoding="utf-8"))
audit = json.loads((results / "dataset-audit.json").read_text(encoding="utf-8"))
freeze = json.loads((results / "baseline-freeze.json").read_text(encoding="utf-8"))
assert hashlib.sha256((root / "baseline_protocol.json").read_bytes()).hexdigest() == freeze["protocol_sha256"]
assert hashlib.sha256((results / "frozen-model-choices.csv").read_bytes()).hexdigest() == freeze["choices_sha256"]
for filename, digest in freeze["source_hashes"].items():
    assert hashlib.sha256((root / filename).read_bytes()).hexdigest() == digest
summary = pd.read_csv(results / "baseline-summary.csv")
per_seed = pd.read_csv(results / "baseline-per-seed.csv")
predictions = pd.read_csv(root / "data/baseline-test-predictions.csv", keep_default_na=False)
models = config["models"]
seeds = config["seeds"]
intervals = []
for regime in config["regimes"]:
    subset = predictions[predictions.regime == regime]
    rows = subset.drop_duplicates("row_id").sort_values("row_id")
    y = rows.label.to_numpy()
    matrix_rows = []
    for name in models:
        for seed in seeds:
            selection = subset[(subset.model == name) & (subset.seed == seed)].set_index("row_id").loc[rows.row_id]
            assert np.array_equal(selection.label.to_numpy(), y)
            matrix_rows.append(selection.probability.to_numpy())
    scores = np.array(matrix_rows)
    positives, negatives = int(y.sum()), int((y == 0).sum())
    ranks = rankdata(scores, axis=1)
    aucs = (ranks[:, y == 1].sum(axis=1) - positives * (positives + 1) / 2) / (positives * negatives)
    for index in range(len(scores)):
        assert np.isclose(aucs[index], roc_auc_score(y, scores[index]))
    point = aucs.reshape(len(models), len(seeds)).mean(axis=1)
    clusters = []
    for scaffold in rows.scaffold.unique():
        clusters.append(np.flatnonzero(rows.scaffold.to_numpy() == scaffold))
    rng = np.random.default_rng(20261125)
    boot = []
    for iteration in range(1000):
        sampled_clusters = rng.integers(0, len(clusters), size=len(clusters))
        selected = np.concatenate([clusters[index] for index in sampled_clusters])
        target = y[selected]
        positives, negatives = int(target.sum()), int((target == 0).sum())
        if positives == 0 or negatives == 0:
            continue
        ranks = rankdata(scores[:, selected], axis=1)
        aucs = (ranks[:, target == 1].sum(axis=1) - positives * (positives + 1) / 2) / (positives * negatives)
        boot.append(aucs.reshape(len(models), len(seeds)).mean(axis=1))
    boot = np.array(boot)
    reference = models.index("morgan_tanimoto_svm")
    for index, name in enumerate(models):
        low, high = np.quantile(boot[:, index], [0.025, 0.975])
        difference_low, difference_high = np.quantile(boot[:, index] - boot[:, reference], [0.025, 0.975])
        intervals.append({"regime": regime, "model": name, "auroc_mean": point[index], "auroc_cluster_ci_low": low, "auroc_cluster_ci_high": high, "difference_vs_tanimoto": point[index] - point[reference], "difference_ci_low": difference_low, "difference_ci_high": difference_high, "bootstrap_resamples": len(boot), "test_scaffolds": len(clusters)})
intervals = pd.DataFrame(intervals)
intervals.to_csv(results / "baseline-uncertainty.csv", index=False)
summary = summary.merge(intervals.drop(columns="auroc_mean"), on=["regime", "model"], validate="one_to_one")
summary.to_csv(results / "baseline-summary-with-ci.csv", index=False)

plt.rcParams.update({"font.family": "Times New Roman", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42, "svg.fonttype": "none"})
figure, axes = plt.subplots(1, 2, figsize=(12, 5), gridspec_kw={"width_ratios": [1.25, 1]})
display_names = ["Morgan logistic", "Morgan random forest", "Morgan RBF SVM", "Morgan Tanimoto SVM", "PCA 4 + RBF SVM", "PCA 8 + RBF SVM"]
for regime, color, offset, label in [("official", "#2465B6", -0.12, "Official partitions"), ("parent_clean", "#C53645", 0.12, "Parent-clean sensitivity")]:
    values = summary[summary.regime == regime].set_index("model").loc[models]
    y_positions = np.arange(len(models)) + offset
    axes[0].errorbar(values.auroc_mean, y_positions, xerr=np.array([values.auroc_mean - values.auroc_cluster_ci_low, values.auroc_cluster_ci_high - values.auroc_mean]), fmt="o", capsize=3, color=color, label=label)
    axes[1].scatter(values.specificity_mean, y_positions, color=color, label=label, s=42)
    for index, row in enumerate(values.itertuples()):
        axes[1].annotate(f"sensitivity {row.sensitivity_mean:.0%}", (row.specificity_mean, y_positions[index]), xytext=(7, -3), textcoords="offset points", fontsize=8, color=color)
axes[0].set_yticks(np.arange(len(models)), display_names)
axes[0].invert_yaxis()
axes[0].axvline(0.5, linestyle=":", color="#777777")
axes[0].set_xlim(0.35, 1)
axes[0].set_xlabel("Test AUROC; 95% scaffold-cluster bootstrap interval")
axes[0].set_title("Ranking performance on 132 held-out rows")
axes[0].legend(loc="upper left", bbox_to_anchor=(0, -0.15), fontsize=8, frameon=False)
axes[1].set_xlim(0, 1)
axes[1].set_ylim(len(models) - 0.5, -0.5)
axes[1].set_yticks(np.arange(len(models)), [""] * len(models))
axes[1].set_xlabel("Test specificity")
axes[1].set_ylabel("")
axes[1].set_title("Threshold chosen for 90% validation sensitivity")
figure.suptitle("LeadGuard: initial classical hERG baselines", fontsize=14, fontweight="bold")
figure.tight_layout()
figure.savefig(results / "classical-baselines.png", dpi=180, bbox_inches="tight")
figure.savefig(results / "classical-baselines.pdf", bbox_inches="tight")
figure.savefig(results / "classical-baselines.svg", bbox_inches="tight")
plt.close(figure)

lines = ["# Initial hERG audit and classical baselines", "", "Run date: November 25, 2026. These are local exploratory results, not a TDC leaderboard submission or a quantum advantage result.", "", "## Dataset audit", "", "- Official archive: **655 rows**, including **648 distinct isomeric structures**, rather than 648 rows advertised on the task webpage.", "- Official split: **523 train/validation rows** and **132 test rows**. Each prescribed seed gives 457 training and 66 validation rows before sensitivity cleaning.", "- No invalid SMILES or missing binary labels. Positive label means hERG blocker.", "- Seven exact-structure duplicate groups; three have conflicting labels. No exact-isomeric or raw Murcko-scaffold overlap across official train/validation/test partitions.", "- Six neutralized fragment-parent identities overlap train/validation versus test when stereochemistry is ignored. This is a broader identity test, not proof that every parent variant is biologically equivalent.", "- Test set: 97 blockers and 35 non-blockers across 69 raw scaffolds. Positive prevalence is 0.735, so high average precision alone is not strong evidence of usefulness.", "- Median nearest-training Morgan Tanimoto similarity is 0.500; maximum is 0.857.", "- License statement on TDC's task page is ambiguous. Raw structures, row-level predictions and trained models remain local under ignored `data/`.", "", "## Frozen evaluation protocol", "", "Six model families, three hyperparameter candidates each, five official training/validation seeds. All candidates use class balancing. Morgan fingerprints use radius 2, 2048 bits and no chirality. The two compressed baselines fit 4- or 8-component PCA and scaling inside training folds. These are intended as matched-feature controls for later quantum experiments, not final selected quantum encodings.", "", "Select parameters by validation AUROC. Then calibrate on three training-only scaffold folds and choose a validation threshold targeting at least 90% sensitivity. Train/validation rows are not combined after selection. All 60 models and thresholds were frozen before any test predictions. Both regimes use the same untouched official test rows. See `baseline_protocol.json`, `results/baseline-freeze.json`, and `results/validation-candidates.csv`.", "", "**Official** preserves all benchmark rows. **Parent-clean sensitivity** removes parent overlap from training, excludes validation parents found in test, removes within-partition conflicting parent labels, and retains one row per remaining parent. Selection uses no test labels; matching test structures is an audit-informed sensitivity procedure and is not the official leaderboard protocol. It intentionally changes the effective training sample size and class balance, so score changes cannot be attributed only to leakage removal. Test duplicate rows remain and contribute to official metrics.", "", "## Test results", "", "AUROC is mean ± sample standard deviation across five seeds; the same test set is reused, so these are not five independent test samples. AP is average precision, a stepwise summary of the precision–recall curve. All remaining columns are five-seed means.", "", "| Regime | Model | AUROC ± seed SD | AP | Brier ↓ | Sensitivity | Specificity | Flagged |", "|---|---|---:|---:|---:|---:|---:|---:|"]
for row in summary.itertuples():
    lines.append(f"| {row.regime} | {row.model} | {row.auroc_mean:.3f} ± {row.auroc_seed_sd:.3f} | {row.average_precision_mean:.3f} | {row.brier_mean:.3f} | {row.sensitivity_mean:.3f} | {row.specificity_mean:.3f} | {row.flagged_fraction_mean:.3f} |")
lines.extend(["", "![Classical baseline comparison](results/classical-baselines.png)", "", "## Uncertainty and interpretation", "", "Intervals below use 1,000 paired test-scaffold cluster bootstrap resamples of mean per-seed AUROC. This retains rows within a scaffold and uses the same resamples across models. Intervals are conditional on this small test set and fitted models; they do not include dataset-selection uncertainty, additional model searches, or an independent external validation. Seed SD and bootstrap intervals answer different questions. Deltas compare each model with the Tanimoto SVM in its own regime.", "", "| Regime | Model | AUROC 95% cluster CI | Delta vs Tanimoto | Delta 95% CI |", "|---|---|---:|---:|---:|"])
for row in summary.itertuples():
    lines.append(f"| {row.regime} | {row.model} | [{row.auroc_cluster_ci_low:.3f}, {row.auroc_cluster_ci_high:.3f}] | {row.difference_vs_tanimoto:+.3f} | [{row.difference_ci_low:+.3f}, {row.difference_ci_high:+.3f}] |")
lines.extend(["", "A validation sensitivity target is not a test sensitivity guarantee. False negatives remain material; these estimates support assay prioritization research and do not establish clinical safety. With 35 negative test rows, one additional false positive changes specificity by about 2.9 percentage points.", "", "The next quantum comparison should reuse these memberships and identical training-only features, with classical RBF/Tanimoto and random-feature controls. Test performance is now visible, so subsequent architecture selection must remain validation-driven; confirm any apparent improvement on an independent external or prospective holdout before making strong claims. Low-label learning curves (64/128/256) and quantum models have not been run in this initial baseline experiment.", "", "## Reproduction and provenance", "", "Run `fetch_benchmark.py`, `audit_dataset.py`, `run_baselines.py`, then `summarize_results.py` in a fresh copy without prior results. The baseline script refuses to overwrite an existing frozen experiment. `requirements-lock.txt` captures the environment. Full per-seed results, validation search, retained training sizes and bootstrap intervals are in `results/`. Dataset SHA-256 hashes and TDC source version are in `results/dataset-audit.json`.", "", "Primary references:", "- Dataset protocol: https://tdcommons.ai/benchmark/overview/", "- Dataset and label descriptions: https://tdcommons.ai/single_pred_tasks/tox/", "- Benchmark summary: https://tdcommons.ai/benchmark/admet_group/overview/", "- Original dataset paper linked by TDC: https://doi.org/10.1021/acs.molpharmaceut.6b00471", ""])
report_text = "\n".join(lines)
report_text = report_text.replace("## Uncertainty and interpretation", "Random forest has the highest observed mean AUROC in both regimes. Its official mean test sensitivity is 95.3%, specificity 46.3%, and flagged fraction 84.2%. The official AUROC cluster interval is approximately [0.675, 0.908]; the paired random-forest-versus-Tanimoto interval includes zero. Parent cleaning changes data quantity and class balance, so its higher AUROC is not evidence that cleaning necessarily improves generalization. Four- and eight-feature PCA models are weaker in this run, emphasizing the need to compare quantum models with both matched-feature controls and strong full-feature baselines.\n\n## Uncertainty and interpretation")
(root / "RESULTS.md").write_text(report_text, encoding="utf-8")
print(summary[["regime", "model", "auroc_mean", "auroc_seed_sd", "auroc_cluster_ci_low", "auroc_cluster_ci_high", "sensitivity_mean", "specificity_mean"]].to_string(index=False))
print("Protocol hashes verified; RESULTS.md and figures written.")
