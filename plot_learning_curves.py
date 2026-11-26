import os
from pathlib import Path

root = Path(__file__).resolve().parent
os.environ["MPLCONFIGDIR"] = str(root / "data/matplotlib-cache")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

results = root / "results/learning-curves"
summary = pd.read_csv(results / "learning-curve-summary-with-ci.csv", dtype={"budget": str})
budgets = ["64", "128", "256", "full"]
models = ["morgan_random_forest", "morgan_logistic", "morgan_rbf_svm", "morgan_tanimoto_svm", "pca8_rbf_svm", "pca4_rbf_svm"]
names = ["Random forest", "Logistic regression", "RBF SVM", "Tanimoto SVM", "PCA 8 + RBF", "PCA 4 + RBF"]
colors = ["#C53645", "#C53645", "#16815B", "#16815B", "#2465B6", "#2465B6"]
styles = ["-", "--", "-", "--", "-", "--"]
markers = ["o", "s", "o", "s", "o", "s"]
plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42, "svg.fonttype": "none"})
figure = plt.figure(figsize=(14, 8.4), facecolor="white")
grid = figure.add_gridspec(2, 6, height_ratios=[4, 1.13], hspace=0.65, wspace=0.55)
axes = [figure.add_subplot(grid[0, :3]), figure.add_subplot(grid[0, 3:])]
for panel, regime in enumerate(["official", "parent_clean"]):
    axis = axes[panel]
    axis.axvspan(60, 132, color="#EAF0F6", alpha=0.65, zorder=0)
    for index, model in enumerate(models):
        values = summary[(summary.regime == regime) & (summary.model == model)].set_index("budget").loc[budgets]
        width = 2.7 if model == "morgan_random_forest" else 1.8
        axis.plot(values.train_rows_mean, values.auroc_mean, color=colors[index], linestyle=styles[index], marker=markers[index], markersize=5, linewidth=width, label=names[index], zorder=4 if index == 0 else 3)
        if model in ["morgan_random_forest", "pca8_rbf_svm"]:
            axis.fill_between(values.train_rows_mean, values.auroc_mean - values.auroc_seed_sd, values.auroc_mean + values.auroc_seed_sd, color=colors[index], alpha=0.075, linewidth=0)
    full = summary[(summary.regime == regime) & (summary.budget == "full")].iloc[0]
    axis.set_xticks([64, 128, 256, full.train_rows_mean], ["64", "128", "256", "457\n(full)" if regime == "official" else "388–394\n(full)"])
    axis.set_ylim(0.48, 0.90)
    axis.set_xlim(48, full.train_rows_mean + 20)
    axis.set_yticks(np.arange(0.5, 0.91, 0.1))
    axis.axhline(0.5, color="#87919C", linestyle=":", linewidth=1)
    axis.grid(axis="y", color="#DFE4E9", linewidth=0.7)
    axis.set_axisbelow(True)
    axis.set_xlabel("Labeled training examples", labelpad=9)
    axis.set_title("A   Original benchmark" if panel == 0 else "B   Parent-clean sensitivity", loc="left", fontsize=13, fontweight="bold", pad=18)
    axis.text(0.02, 0.98, "64–128: quantum comparison", transform=axis.transAxes, va="top", fontsize=9, color="#596674")
    forest = summary[(summary.regime == regime) & (summary.model == "morgan_random_forest")].set_index("budget")
    for budget in ["64", "full"]:
        point = forest.loc[budget]
        axis.scatter(point.train_rows_mean, point.auroc_mean, s=105, facecolors="white", edgecolors="#C53645", linewidths=2, zorder=5)
        axis.scatter(point.train_rows_mean, point.auroc_mean, s=25, color="#C53645", zorder=6)
        if panel == 1:
            axis.annotate(f"{point.auroc_mean:.3f}", (point.train_rows_mean, point.auroc_mean), xytext=(8, -22) if budget == "64" else (-42, 13), textcoords="offset points", color="#A72838", fontsize=10, fontweight="bold", bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.9, "pad": 1.5})
axes[0].set_ylabel("Test AUROC", labelpad=9)
handles, labels = axes[0].get_legend_handles_labels()
figure.legend(handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.16), ncol=3, frameon=False, fontsize=10, columnspacing=2.6, handlelength=2.8)

rf64 = summary[(summary.regime == "parent_clean") & (summary.model == "morgan_random_forest") & (summary.budget == "64")].iloc[0]
rf128 = summary[(summary.regime == "official") & (summary.model == "morgan_random_forest") & (summary.budget == "128")].iloc[0]
cards = [
    ("Low-data gap is visible", f"Parent-clean RF: 64 minus full = {rf64.delta_vs_full:+.3f}\nPaired 95% CI [{rf64.delta_cluster_ci_low:+.3f}, {rf64.delta_cluster_ci_high:+.3f}]", "#C53645", "#FCF0F1"),
    ("128 examples are competitive", f"Original RF: AUROC {rf128.auroc_mean:.3f} vs 0.794 full\nUncertainty does not establish equivalence", "#16815B", "#EDF7F2"),
    ("Keep strong classical controls", "Compressed PCA models remain weaker\nA quantum gain must clear both comparisons", "#2465B6", "#EEF3FB"),
]
for index, (title, body, color, background) in enumerate(cards):
    axis = figure.add_subplot(grid[1, index * 2:index * 2 + 2])
    axis.set_facecolor(background)
    axis.set_xticks([])
    axis.set_yticks([])
    for spine in axis.spines.values():
        spine.set_visible(False)
    axis.text(0.055, 0.77, title, color=color, fontweight="bold", fontsize=11, transform=axis.transAxes)
    axis.text(0.055, 0.31, body, color="#303A45", fontsize=9, linespacing=1.7, transform=axis.transAxes)
figure.suptitle("How much labeled data does hERG prediction need?", x=0.075, y=0.975, ha="left", fontsize=20, fontweight="bold", color="#172330")
figure.text(0.075, 0.925, "Six classical models • five split seeds • shared nested training subsets", fontsize=11, color="#586574")
figure.text(0.075, 0.028, "Means shown; light bands = ±1 seed SD for RF and PCA 8. Validation labels are additional. Same 132 previously evaluated test rows; exploratory results.", fontsize=9, color="#626E7B")
figure.subplots_adjust(top=0.83, bottom=0.23, left=0.075, right=0.98)
for extension in ["png", "pdf", "svg"]:
    figure.savefig(results / ("learning-curves." + extension), dpi=300, bbox_inches="tight", facecolor="white")
plt.close(figure)
print("RGB learning-curve figure exported as PNG, PDF and SVG.")
