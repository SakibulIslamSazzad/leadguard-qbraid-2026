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
results = root / "results/quantum-kernels"
summary = pd.read_csv(results / "quantum-summary.csv")
contrasts = pd.read_csv(results / "paired-contrasts.csv")
plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42, "svg.fonttype": "none"})
red, green, blue = "#C53645", "#16815B", "#2465B6"

for dimensions in [4, 8]:
    models = ["morgan_random_forest", "morgan_rbf_svm", "matched_rbf_d" + str(dimensions), "matched_rff_d" + str(dimensions), "quantum_product_d" + str(dimensions), "quantum_entangled_d" + str(dimensions)]
    labels = ["Full Morgan · random forest", "Full Morgan · RBF SVM", "Matched angles · RBF", "Matched angles · Fourier", "Quantum · product map", "Quantum · entangled map"]
    colors = [green, green, blue, blue, red, red]
    figure, axes = plt.subplots(2, 2, figsize=(13, 9), sharex=True, sharey=True)
    for row, regime in enumerate(["official", "parent_clean"]):
        for column, budget in enumerate([64, 128]):
            axis = axes[row, column]
            values = summary[(summary.regime == regime) & (summary.budget == budget)].set_index("model").loc[models]
            axis.axhspan(4.5, 5.5, color="#FCF0F1", zorder=0)
            for index, value in enumerate(values.itertuples()):
                filled = index in [0, 2, 5]
                axis.errorbar(value.auroc_mean, index, xerr=[[value.auroc_mean - value.auroc_cluster_ci_low], [value.auroc_cluster_ci_high - value.auroc_mean]], fmt="o", color=colors[index], markerfacecolor=colors[index] if filled else "white", markeredgewidth=1.5, markersize=6, linewidth=1.6, capsize=3, zorder=3)
                axis.text(0.985, index, f"{value.auroc_mean:.3f}", ha="right", va="center", fontsize=10, color=colors[index], fontweight="bold" if index == 5 else "normal", bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.5})
            axis.axvline(0.5, color="#87919C", linestyle=":", linewidth=1)
            axis.set_yticks(range(6), labels)
            axis.set_ylim(5.6, -0.6)
            axis.set_xlim(0.35, 1.01)
            axis.set_xticks([0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
            title = ("Original benchmark" if regime == "official" else "Parent-clean sensitivity") + " · " + str(budget) + " training examples"
            axis.set_title(title, loc="left", fontweight="bold", fontsize=12, pad=12)
            axis.grid(axis="x", color="#E6EAEE", linewidth=0.65)
            axis.set_axisbelow(True)
            if row == 1:
                axis.set_xlabel("Test AUROC · 95% scaffold-cluster bootstrap interval")
            if column == 1:
                axis.tick_params(axis="y", left=False, labelleft=False)
    figure.suptitle("Quantum kernels versus classical controls", x=0.055, ha="left", fontsize=21, fontweight="bold", y=0.975, color="#172330")
    figure.text(0.055, 0.925, f"{dimensions}-qubit maps · identical matched features · five split seeds · raw decision-score AUROC", color="#586574", fontsize=12)
    figure.text(0.055, 0.065, "Red: quantum maps     Blue: matched classical kernels     Green: full-fingerprint baselines", fontsize=11, color="#303A45")
    figure.text(0.055, 0.029, "Exact local simulation; no QPU calls. Validation labels are additional. Previously evaluated 132-row test set; exploratory evidence.", fontsize=10, color="#626E7B")
    figure.subplots_adjust(left=0.25, right=0.98, top=0.85, bottom=0.15, hspace=0.32, wspace=0.19)
    for extension in ["png", "pdf", "svg"]:
        figure.savefig(results / ("quantum-comparison-d" + str(dimensions) + "." + extension), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(figure)

primary = contrasts[contrasts.primary].copy()
figure, axis = plt.subplots(figsize=(12, 6.3))
positions = np.arange(4)
setting_labels = []
for setting_index, (regime, budget) in enumerate([("official", 64), ("official", 128), ("parent_clean", 64), ("parent_clean", 128)]):
    setting_labels.append(("Original" if regime == "official" else "Parent-clean") + " · " + str(budget) + " training")
    for control, color, offset, label in [("matched_rbf_d8", blue, -0.12, "Entangled minus matched RBF"), ("quantum_product_d8", red, 0.12, "Entangled minus product map")]:
        value = primary[(primary.regime == regime) & (primary.budget == budget) & (primary.control == control)].iloc[0]
        axis.errorbar(value.auroc_delta, setting_index + offset, xerr=[[value.auroc_delta - value.paired_ci_low], [value.paired_ci_high - value.auroc_delta]], fmt="o", color=color, linewidth=1.8, markersize=6, capsize=4, label=label if setting_index == 0 else None)
axis.axvline(0, color=green, linewidth=1.5)
axis.set_yticks(positions, setting_labels)
axis.set_ylim(3.6, -0.65)
axis.set_xlim(-0.115, 0.095)
axis.set_xlabel("Change in test AUROC · paired 95% scaffold-cluster interval", labelpad=10)
axis.grid(axis="x", color="#E6EAEE", linewidth=0.65)
axis.set_axisbelow(True)
axis.legend(loc="upper center", bbox_to_anchor=(0.5, -0.23), ncol=2, frameon=False)
figure.suptitle("Entanglement has not established a predictive gain", x=0.07, ha="left", y=0.98, fontsize=20, fontweight="bold", color="#172330")
figure.text(0.07, 0.90, "Predeclared 8-qubit contrasts · zero marks equal observed AUROC", fontsize=12, color="#586574")
figure.text(0.07, 0.085, "The small original / 64-row gain includes zero; matched RBF is stronger at 128 rows in this experiment.", fontsize=11, color="#303A45")
figure.text(0.07, 0.035, "1,000 paired scaffold resamples; intervals unadjusted and conditional on fitted models. No independent test or hardware advantage claim.", fontsize=9.5, color="#626E7B")
figure.subplots_adjust(left=0.25, right=0.97, top=0.80, bottom=0.31)
for extension in ["png", "pdf", "svg"]:
    figure.savefig(results / ("quantum-paired-differences." + extension), dpi=300, bbox_inches="tight", facecolor="white")
plt.close(figure)
print("Quantum figures exported in Times New Roman:", font_path)
