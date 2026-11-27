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

font_manager.findfont("Times New Roman", fallback_to_default=False)
plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11, "axes.spines.top": False, "axes.spines.right": False, "pdf.fonttype": 42, "svg.fonttype": "none"})
results = root / "results/external-validation"
summary = pd.read_csv(results / "external-summary.csv")
per_seed = pd.read_csv(results / "external-per-seed.csv")
contrasts = pd.read_csv(results / "external-contrasts.csv")
names = ["chem8_standardized_rbf", "chem8_angle_rbf", "chem8_quantum_product", "chem8_quantum_entangled"]
labels = ["Standardized RBF", "Angle RBF", "Quantum product", "Quantum entangled"]
colors = ["#2465B6", "#2465B6", "#16815B", "#C53645"]
selected = summary[(summary.cohort == "primary") & (summary.regime == "parent_clean") & (summary.budget == 128)].set_index("model").loc[names]
figure, axes = plt.subplots(1, 3, figsize=(15, 5.5), gridspec_kw={"width_ratios": [1, 1, 1.2]})
for axis, metric, title in [(axes[0], "auroc", "AUROC"), (axes[1], "average_precision", "Average precision")]:
    for index, name in enumerate(names):
        values = per_seed[(per_seed.cohort == "primary") & (per_seed.regime == "parent_clean") & (per_seed.budget == 128) & (per_seed.model == name)][metric].to_numpy()
        axis.scatter(index + np.linspace(-0.10, 0.10, len(values)), values, color=colors[index], s=22, alpha=0.6)
        mean = float(values.mean())
        axis.plot([index - 0.24, index + 0.24], [mean, mean], color=colors[index], linewidth=3)
        axis.annotate(f"{mean:.3f}", (index, mean), xytext=(0, 12), textcoords="offset points", ha="center", fontweight="bold", color=colors[index])
    axis.set_xticks(range(4), labels, rotation=32, ha="right")
    axis.set_title(title, loc="left", fontweight="bold")
    axis.set_ylim(0, 1.04)
    axis.grid(axis="y", alpha=0.2)
axes[0].axhline(0.5, color="#87919C", linestyle=":", linewidth=1)
axes[1].axhline(float(selected.prevalence.iloc[0]), color="#87919C", linestyle=":", linewidth=1)
axes[1].text(0, float(selected.prevalence.iloc[0]) + 0.018, "Prevalence baseline: " + f"{selected.prevalence.iloc[0]:.3f}", fontsize=9, color="#586574")
planned = contrasts[contrasts.originally_primary_comparison].set_index("right").loc[["chem8_angle_rbf", "chem8_standardized_rbf"]]
for index, row in enumerate(planned.itertuples()):
    axes[2].plot([row.ci_lower, row.ci_upper], [index, index], color="#C53645", linewidth=2)
    axes[2].scatter(row.mean_auroc_difference, index, color="#C53645", s=45, zorder=3)
    axes[2].annotate(f"{row.mean_auroc_difference:+.3f}\n[{row.ci_lower:+.3f}, {row.ci_upper:+.3f}]", (row.mean_auroc_difference, index), xytext=(0, 17), textcoords="offset points", ha="center", fontsize=10)
axes[2].axvline(0, color="#586574", linestyle="--", linewidth=1)
axes[2].set_yticks([0, 1], ["vs angle RBF", "vs standardized RBF"])
axes[2].set_ylim(1.6, -0.7)
axes[2].set_title("Entangled minus classical", loc="left", fontweight="bold")
axes[2].set_xlabel("Mean AUROC difference\n97.5% paired scaffold-bootstrap intervals")
axes[2].grid(axis="x", alpha=0.2)
figure.suptitle("External assay transfer: exploratory comparison", x=0.04, ha="left", fontsize=19, fontweight="bold")
figure.text(0.04, 0.88, "754 scaffold-disjoint molecules · 37 positives / 717 negatives · parent-clean training, 128 examples · five frozen seeds", color="#586574")
figure.text(0.04, 0.035, "Dots: individual fixed seeds; bars: means. Same external molecules across seeds. Original endpoint-verification gate remains unmet.", fontsize=10, color="#586574")
figure.subplots_adjust(left=0.055, right=0.985, top=0.80, bottom=0.28, wspace=0.63)
for extension in ["png", "pdf", "svg"]:
    figure.savefig(results / ("exploratory-external-comparison." + extension), dpi=300, bbox_inches="tight", facecolor="white")
plt.close(figure)
print("Saved RGB / Times New Roman external comparison: PNG, PDF, SVG")
