import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

root = Path(__file__).resolve().parent
results = root / "results/walk-validation"
local = root / "data/walk-validation"
assert not (results / "validation-summary.csv").exists(), "Preserve the first summary"
freeze = json.loads((results / "protocol-freeze.json").read_text())
complete = json.loads((results / "run-complete.json").read_text())
for section in [freeze["input_sha256"], complete["output_sha256"]]:
    for name, expected in section.items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
table = pd.read_csv(results / "validation-per-seed.csv")
predictions = pd.read_csv(local / "validation-predictions.csv").fillna({"scaffold": ""})
assert len(table) == 160 and not predictions.duplicated(["regime", "budget", "seed", "model", "row_id"]).any()
summary = table.groupby(["regime", "budget", "model"], sort=False).agg(auroc_mean=("validation_auroc", "mean"), auroc_seed_sd=("validation_auroc", "std"), ap_mean=("validation_ap", "mean"), ap_seed_sd=("validation_ap", "std"), valid_rows_min=("valid_rows", "min"), valid_rows_max=("valid_rows", "max")).reset_index()
summary.to_csv(results / "validation-summary.csv", index=False)
pairs = [("quantum_walk_rbf", "diffusion_walk_rbf"), ("quantum_walk_rbf", "wl_subtree"), ("quantum_walk_rbf", "chem8_standardized_rbf"), ("quantum_walk_rbf", "morgan_rbf"), ("quantum_walk_rbf", "morgan_tanimoto"), ("quantum_walk_chem8_rbf", "diffusion_walk_chem8_rbf"), ("quantum_walk_chem8_rbf", "chem8_standardized_rbf"), ("quantum_walk_chem8_rbf", "wl_subtree"), ("quantum_walk_chem8_rbf", "quantum_walk_rbf"), ("diffusion_walk_chem8_rbf", "chem8_standardized_rbf"), ("wl_subtree", "chem8_standardized_rbf")]
rng = np.random.default_rng(20261127)
contrasts = []
bootstrap_checks = []
max_error = 0.0
for regime in ["official", "parent_clean"]:
    for budget in [64, 128]:
        subset = predictions[(predictions.regime == regime) & (predictions.budget == budget)]
        union = subset[["row_id", "scaffold", "label"]].drop_duplicates().set_index("row_id")
        assert union.index.is_unique
        scaffold_names = sorted(union.scaffold.unique())
        lookup = {name: index for index, name in enumerate(scaffold_names)}
        cluster_counts = rng.multinomial(len(scaffold_names), np.full(len(scaffold_names), 1 / len(scaffold_names)), size=2000)
        weights_by_seed = {}
        y_by_seed = {}
        ids_by_seed = {}
        valid = np.ones(2000, dtype=bool)
        for seed in [1, 2, 3, 4, 5]:
            rows = subset[(subset.seed == seed) & (subset.model == "quantum_walk_rbf")].set_index("row_id")
            weights = cluster_counts[:, [lookup[name] for name in rows.scaffold]].astype(float)
            y = rows.label.to_numpy(int)
            positive = weights @ y.astype(float)
            negative = weights @ (1 - y).astype(float)
            valid &= (positive > 0) & (negative > 0)
            weights_by_seed[seed] = weights
            y_by_seed[seed] = y
            ids_by_seed[seed] = rows.index
        assert valid.sum() >= 1900
        bootstrap_checks.append({"regime": regime, "budget": budget, "union_rows": len(union), "union_scaffolds": len(scaffold_names), "replicates": 2000, "valid_all_seeds": int(valid.sum()), "single_class_in_any_seed": int((~valid).sum())})
        boot_by_model = {}
        for model in table.model.unique():
            boot_seeds = []
            for seed in [1, 2, 3, 4, 5]:
                rows = subset[(subset.seed == seed) & (subset.model == model)].set_index("row_id").loc[ids_by_seed[seed]]
                y = y_by_seed[seed]
                assert np.array_equal(rows.label, y)
                weights = weights_by_seed[seed]
                scores = rows.score.to_numpy()
                order = np.argsort(scores, kind="stable")
                starts = np.r_[0, np.flatnonzero(np.diff(scores[order])) + 1]
                positives = np.add.reduceat(weights[:, order] * y[order][None, :], starts, axis=1)
                negatives = np.add.reduceat(weights[:, order] * (1 - y[order])[None, :], starts, axis=1)
                numerator = np.sum(positives * (np.cumsum(negatives, axis=1) - 0.5 * negatives), axis=1)
                denominator = positives.sum(axis=1) * negatives.sum(axis=1)
                boot_seeds.append(numerator[valid] / denominator[valid])
                for index in np.flatnonzero(valid)[:3]:
                    error = abs(roc_auc_score(y, scores, sample_weight=weights[index]) - numerator[index] / denominator[index])
                    max_error = max(max_error, error)
                    assert error < 1e-12
            boot_by_model[model] = np.mean(boot_seeds, axis=0)
        means = summary[(summary.regime == regime) & (summary.budget == budget)].set_index("model").auroc_mean
        for left, right in pairs:
            primary = regime == "parent_clean" and budget == 128 and left == "quantum_walk_rbf" and right in ["diffusion_walk_rbf", "wl_subtree", "chem8_standardized_rbf"]
            confidence = 1 - 0.05 / 3 if primary else 0.95
            tail = (1 - confidence) / 2
            low, high = np.quantile(boot_by_model[left] - boot_by_model[right], [tail, 1 - tail])
            contrasts.append({"regime": regime, "budget": budget, "left": left, "right": right, "mean_auroc_difference": means[left] - means[right], "ci_lower": low, "ci_upper": high, "interval_level": confidence, "primary": primary, "independent_confirmation": False})
contrast_table = pd.DataFrame(contrasts)
contrast_table.to_csv(results / "paired-contrasts.csv", index=False)
pd.DataFrame(bootstrap_checks).to_csv(results / "bootstrap-checks.csv", index=False)
selection = table.loc[~table.reused_control].groupby(["model", "option"], sort=False).size().reset_index(name="settings")
selection.to_csv(results / "training-selected-options.csv", index=False)
verification = {"passed": True, "study_type": "development_only_exploratory", "model_settings": len(table), "summary_rows": len(summary), "paired_contrasts": len(contrast_table), "bootstrap_library_crosschecks": 480, "bootstrap_max_absolute_error": max_error, "external_data_access": False, "original_test_data_access": False, "validation_reuse": True, "qpu_calls": 0, "claims": "Conditional development comparisons only; no independent quantum advantage or speedup claim"}
(results / "verification.json").write_text(json.dumps(verification, indent=2), encoding="utf-8")

# Scientific figures: RGB and Times New Roman, no generative image tools.
os.environ["MPLCONFIGDIR"] = str(root / "data/matplotlib-cache")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
font_manager.findfont("Times New Roman", fallback_to_default=False)
plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42, "svg.fonttype": "none"})
names = ["quantum_walk_rbf", "diffusion_walk_rbf", "quantum_walk_chem8_rbf", "diffusion_walk_chem8_rbf", "wl_subtree", "chem8_standardized_rbf", "morgan_rbf", "morgan_tanimoto"]
labels = ["Quantum walk", "Classical diffusion", "Quantum walk + chem8", "Diffusion + chem8", "WL subtree", "Chem8 standardized RBF", "Morgan RBF", "Morgan Tanimoto"]
colors = ["#C53645", "#16815B", "#C53645", "#16815B", "#16815B", "#2465B6", "#2465B6", "#2465B6"]
figure, axes = plt.subplots(2, 2, figsize=(14, 11), sharex=True)
for row, regime in enumerate(["official", "parent_clean"]):
    for column, budget in enumerate([64, 128]):
        axis = axes[row, column]
        values = summary[(summary.regime == regime) & (summary.budget == budget)].set_index("model").loc[names]
        axis.axhspan(-0.42, 0.42, color="#FCF0F1")
        for index, item in enumerate(values.itertuples()):
            axis.errorbar(item.auroc_mean, index, xerr=item.auroc_seed_sd, fmt="o", color=colors[index], markerfacecolor="white" if index in [1, 3, 7] else colors[index], capsize=3, markersize=6)
            axis.text(1.005, index, f"{item.auroc_mean:.3f}", ha="right", va="center", color=colors[index], fontsize=10, bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})
        axis.set_yticks(range(8), labels if column == 0 else [""] * 8)
        axis.set_ylim(7.65, -0.7)
        axis.set_xlim(0.25, 1.025)
        axis.axvline(0.5, color="#87919C", linestyle=":", linewidth=1)
        axis.grid(axis="x", color="#E6EAEE")
        axis.set_axisbelow(True)
        axis.set_title(("Original" if regime == "official" else "Parent-clean") + " · " + str(budget) + " training examples", loc="left", fontweight="bold")
        if row == 1:
            axis.set_xlabel("Development validation AUROC · mean ± seed SD")
figure.suptitle("Molecular graph walks: quantum versus classical controls", x=0.035, ha="left", fontsize=20, fontweight="bold", y=0.98)
figure.text(0.035, 0.935, "Training-only profile/C selection · fixed scaffold validation splits · CPU simulation", color="#586574", fontsize=12)
figure.text(0.035, 0.065, "Red: quantum walks     Green: classical graph controls     Blue: retained chemical/fingerprint controls", fontsize=11)
figure.text(0.035, 0.025, "Reused development validation: exploratory, not independent confirmation. Five overlapping seeds; SD is not a confidence interval.", fontsize=10, color="#586574")
figure.subplots_adjust(left=0.23, right=0.98, top=0.875, bottom=0.13, hspace=0.28, wspace=0.12)
for extension in ["png", "pdf", "svg"]:
    figure.savefig(results / ("walk-comparison." + extension), dpi=300, bbox_inches="tight", facecolor="white")
plt.close(figure)
primary = contrast_table[contrast_table.primary]
figure, axis = plt.subplots(figsize=(10.5, 4.8))
for index, item in enumerate(primary.itertuples()):
    axis.plot([item.ci_lower, item.ci_upper], [index, index], color="#C53645", linewidth=2)
    axis.scatter(item.mean_auroc_difference, index, color="#C53645", s=50)
    axis.annotate(f"{item.mean_auroc_difference:+.3f} [{item.ci_lower:+.3f}, {item.ci_upper:+.3f}]", (item.mean_auroc_difference, index), xytext=(0, 15), textcoords="offset points", ha="center", fontsize=11)
axis.set_yticks(range(3), ["vs classical diffusion", "vs WL subtree", "vs chem8 standardized RBF"])
axis.set_ylim(2.65, -0.75)
axis.axvline(0, color="#586574", linestyle="--", linewidth=1)
axis.grid(axis="x", alpha=0.2)
axis.set_xlabel("Quantum-walk minus comparator: mean validation AUROC difference")
figure.suptitle("Planned quantum-walk contrasts", x=0.03, ha="left", fontsize=19, fontweight="bold")
figure.text(0.03, 0.855, "Parent-clean · 128 training examples · equal-seed means · 98.33% paired scaffold-bootstrap intervals", color="#586574", fontsize=11)
figure.text(0.03, 0.035, "2,000 shared scaffold reweightings; conditional on tuned fits. Development reuse prevents an independent advantage claim.", fontsize=10, color="#586574")
figure.subplots_adjust(left=0.30, right=0.97, top=0.77, bottom=0.19)
for extension in ["png", "pdf", "svg"]:
    figure.savefig(results / ("walk-paired-contrasts." + extension), dpi=300, bbox_inches="tight", facecolor="white")
plt.close(figure)
print(summary[(summary.regime == "parent_clean") & (summary.budget == 128)].to_string(index=False))
print(primary.to_string(index=False))
print(json.dumps(verification, indent=2))
