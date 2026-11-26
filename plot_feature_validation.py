import json
import os
from pathlib import Path

root = Path(__file__).resolve().parent
os.environ["MPLCONFIGDIR"] = str(root / "data/matplotlib-cache")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd

font_path = font_manager.findfont("Times New Roman", fallback_to_default=False)
results = root / "results/feature-validation"
summary = pd.read_csv(results / "validation-summary.csv")
selection = json.loads((results / "classical-selection-freeze.json").read_text(encoding="utf-8"))
selected = selection["selected_representation"]
plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42, "svg.fonttype": "none"})
red, green, blue = "#C53645", "#16815B", "#2465B6"
names = ["pca4_angle_rbf", "pca8_angle_rbf", "chem4_angle_rbf", "chem8_angle_rbf", "morgan_rbf", "morgan_tanimoto"]
labels = ["PCA 4 · angle RBF", "PCA 8 · angle RBF", "Chem 4 · angle RBF", "Chem 8 · angle RBF", "Full Morgan · RBF", "Full Morgan · Tanimoto"]
colors = [blue, blue, red, red, green, green]
figure, axes = plt.subplots(2, 2, figsize=(13, 8.8), sharex=True, sharey=True)
for row, regime in enumerate(["official", "parent_clean"]):
    for column, budget in enumerate([64, 128]):
        axis = axes[row, column]
        values = summary[(summary.regime == regime) & (summary.budget == budget)].set_index("model").loc[names]
        chosen_row = names.index(selected + "_angle_rbf")
        axis.axhspan(chosen_row - 0.45, chosen_row + 0.45, color="#FCF0F1", zorder=0)
        for index, value in enumerate(values.itertuples()):
            axis.errorbar(value.validation_auroc_mean, index, xerr=value.validation_auroc_seed_sd, fmt="o", color=colors[index], markerfacecolor=colors[index] if index in [1, 3, 4] else "white", markeredgewidth=1.4, markersize=6, linewidth=1.5, capsize=3)
            axis.text(1.005, index, f"{value.validation_auroc_mean:.3f}", ha="right", va="center", color=colors[index], fontsize=10, fontweight="bold" if index == chosen_row else "normal", bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})
        axis.set_yticks(range(6), labels)
        axis.set_ylim(5.6, -0.6)
        axis.set_xlim(0.3, 1.02)
        axis.axvline(0.5, color="#87919C", linestyle=":", linewidth=1)
        axis.grid(axis="x", color="#E6EAEE", linewidth=0.65)
        axis.set_axisbelow(True)
        axis.set_title(("Original" if regime == "official" else "Parent-clean") + " · " + str(budget) + " training examples", loc="left", fontweight="bold", fontsize=12, pad=12)
        if column == 1:
            axis.tick_params(axis="y", labelleft=False, left=False)
        if row == 1:
            axis.set_xlabel("Outer validation AUROC · mean ± seed SD")
figure.suptitle("Chemically informed features preserve more validation signal", x=0.045, ha="left", y=0.975, fontsize=20, fontweight="bold", color="#172330")
figure.text(0.045, 0.925, "Training-only inner-CV tuning · fixed outer validation rows · selected representation: " + selected, fontsize=12, color="#586574")
figure.text(0.045, 0.065, "Red: chemical descriptors     Blue: PCA compression     Green: full-fingerprint controls", fontsize=11, color="#303A45")
figure.text(0.045, 0.029, "Five overlapping split seeds; SD is not a confidence interval. Validation labels are additional. Development selection, not independent confirmation.", fontsize=9.5, color="#626E7B")
figure.subplots_adjust(left=0.22, right=0.98, top=0.85, bottom=0.15, hspace=0.32, wspace=0.18)
for extension in ["png", "pdf", "svg"]:
    figure.savefig(results / ("feature-comparison." + extension), dpi=300, bbox_inches="tight", facecolor="white")
plt.close(figure)

figure, axes = plt.subplots(2, 2, figsize=(12.5, 8.8), sharex=True, sharey=True)
for row, regime in enumerate(["official", "parent_clean"]):
    for column, budget in enumerate([64, 128]):
        axis = axes[row, column]
        for representation, color, label in [(selected, red, "Selected: " + selected), ("pca8", blue, "PCA 8 reference")]:
            if representation == "pca8" and selected == "pca8" and color == blue:
                continue
            model_names = [representation + "_angle_rbf", representation + "_quantum_product", representation + "_quantum_entangled"]
            values = summary[(summary.regime == regime) & (summary.budget == budget)].set_index("model").loc[model_names]
            axis.errorbar(np.arange(3), values.validation_auroc_mean, yerr=values.validation_auroc_seed_sd, color=color, marker="o", markersize=6, linewidth=2, capsize=4, label=label)
        full = summary[(summary.regime == regime) & (summary.budget == budget) & (summary.model == "morgan_rbf")].iloc[0]
        axis.axhline(full.validation_auroc_mean, color=green, linestyle="--", linewidth=1.8, label="Full Morgan RBF")
        axis.axhspan(full.validation_auroc_mean - full.validation_auroc_seed_sd, full.validation_auroc_mean + full.validation_auroc_seed_sd, color=green, alpha=0.055)
        axis.set_xticks([0, 1, 2], ["Matched RBF", "Product map", "Entangled map"])
        axis.set_ylim(0.3, 1)
        axis.set_xlim(-0.2, 2.2)
        axis.axhline(0.5, color="#87919C", linestyle=":", linewidth=1)
        axis.grid(axis="y", color="#E6EAEE", linewidth=0.65)
        axis.set_axisbelow(True)
        axis.set_title(("Original" if regime == "official" else "Parent-clean") + " · " + str(budget) + " training examples", loc="left", fontsize=12, fontweight="bold", pad=10)
        if column == 0:
            axis.set_ylabel("Outer validation AUROC")
figure.suptitle("Fixed quantum maps on the selected chemical representation", x=0.065, y=0.975, ha="left", fontsize=20, fontweight="bold", color="#172330")
figure.text(0.065, 0.925, "Feature choice locked from classical validation first; circuit and inner-CV C grid unchanged", fontsize=12, color="#586574")
handles, legend_labels = axes[0, 0].get_legend_handles_labels()
figure.legend(handles, legend_labels, loc="lower center", bbox_to_anchor=(0.5, 0.065), ncol=3, frameon=False)
figure.text(0.065, 0.025, "Means ± seed SD; five overlapping validation splits. Post-selection development comparisons only. No test evaluation or QPU jobs.", fontsize=10, color="#626E7B")
figure.subplots_adjust(left=0.095, right=0.98, top=0.85, bottom=0.17, hspace=0.30, wspace=0.16)
for extension in ["png", "pdf", "svg"]:
    figure.savefig(results / ("selected-feature-quantum." + extension), dpi=300, bbox_inches="tight", facecolor="white")
plt.close(figure)
print("Feature-study figures exported in Times New Roman:", font_path)
