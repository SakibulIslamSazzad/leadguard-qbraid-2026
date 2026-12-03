r"""Build the pitch figures for the LeadGuard hackathon slide deck.

Every figure is drawn from the frozen result files in results/ or data/,
except the two schematics (method loop, roadmap) which are diagrams.
Run with the project venv:
    .\.venv\Scripts\python.exe slides\make_pitch_figures.py
"""

import csv
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

# --- settings ---
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "slides", "figs")

SIM_CSV = os.path.join(ROOT, "data", "test_similarity.csv")
BASE_CSV = os.path.join(ROOT, "results", "baseline-summary.csv")
AL_DIR = os.path.join(ROOT, "results", "active-learning-v1", "evaluation")
CKPT_CSV = os.path.join(AL_DIR, "mean-checkpoint-metrics.csv")
AREA_CSV = os.path.join(AL_DIR, "mean-learning-curve-areas.csv")
CONTRAST_CSV = os.path.join(AL_DIR, "primary-contrasts.csv")
ZX_CSV = os.path.join(ROOT, "results", "zx-pilot-v1", "compilation-records.csv")

RED = "#C53645"
GREEN = "#16815B"
BLUE = "#2465B6"
GREY = "#8A8A8A"
DARK = "#222222"
LIGHT = "#E8E8E8"

plt.rcParams["font.family"] = "Times New Roman"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.titleweight"] = "bold"
plt.rcParams["axes.edgecolor"] = "#444444"
plt.rcParams["savefig.dpi"] = 300
plt.rcParams["savefig.facecolor"] = "white"

os.makedirs(OUT, exist_ok=True)

# --- figure 1: the commercial problem ---
sims = []
for row in csv.DictReader(open(SIM_CSV)):
    sims.append(float(row["max_trainval_tanimoto"]))

sims_sorted = sorted(sims)
sim_median = sims_sorted[len(sims_sorted) // 2]

base_rows = []
for row in csv.DictReader(open(BASE_CSV)):
    if row["regime"] == "official":
        base_rows.append(row)

best = base_rows[0]
for row in base_rows:
    if float(row["auroc_mean"]) > float(best["auroc_mean"]):
        best = row

flagged = float(best["flagged_fraction_mean"])
sens = float(best["sensitivity_mean"])
spec = float(best["specificity_mean"])

fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.1))

ax = axes[0]
ax.hist(sims, bins=22, color=BLUE, edgecolor="white", linewidth=0.7)
ax.axvline(sim_median, color=RED, linestyle="--", linewidth=1.8)
ax.annotate(
    "median " + format(sim_median, ".2f"),
    xy=(sim_median, 0),
    xytext=(sim_median + 0.03, ax.get_ylim()[1] * 0.82),
    color=RED,
    fontsize=11,
)
ax.set_xlabel("Nearest training-set Tanimoto similarity")
ax.set_ylabel("Test molecules")
ax.set_title("Half the test set is below 0.50 similarity\nto anything the model has seen", fontsize=12)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

ax = axes[1]
bars = ax.bar(
    ["Sent to\npatch-clamp", "Cleared\nwithout assay"],
    [flagged * 100.0, (1.0 - flagged) * 100.0],
    color=[RED, GREEN],
    width=0.55,
)
for bar in bars:
    height = bar.get_height()
    ax.text(
        bar.get_x() + bar.get_width() / 2.0,
        height + 1.5,
        format(height, ".0f") + "%",
        ha="center",
        fontsize=13,
        color=DARK,
    )
ax.set_ylim(0, 100)
ax.set_ylabel("Share of the screened library")
ax.set_title(
    "Best classical model at "
    + format(sens * 100.0, ".0f")
    + "% sensitivity\nstill flags "
    + format(flagged * 100.0, ".0f")
    + "% of compounds",
    fontsize=12,
)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

fig.suptitle(
    "The triage is not usable yet: unfamiliar chemistry in, almost everything out",
    fontsize=14.5,
    y=1.0,
)
fig.tight_layout(rect=(0, 0, 1, 0.93))
fig.savefig(os.path.join(OUT, "fig1-problem.png"), bbox_inches="tight")
plt.close(fig)
print("saved fig1-problem.png", "median", sim_median, "flagged", flagged, "spec", spec)

# --- figure 2: the method loop ---
fig, ax = plt.subplots(figsize=(11.0, 3.6))
ax.set_xlim(0, 100)
ax.set_ylim(2, 50)
ax.axis("off")

boxes = [
    (3.0, 26.0, 17.0, 10.0, "SMILES library", LIGHT, DARK),
    (23.0, 26.0, 17.0, 10.0, "Bond-weighted\nmolecular graph", LIGHT, DARK),
    (43.0, 36.0, 19.0, 9.0, "Quantum walk kernel\n(transfer + return)", BLUE, "white"),
    (43.0, 18.0, 19.0, 9.0, "chem8 descriptor\nanchor", GREEN, "white"),
    (65.0, 26.0, 15.0, 10.0, "Convex mixture\nkernel", DARK, "white"),
    (83.0, 26.0, 14.0, 10.0, "Ranked assay\nqueue", RED, "white"),
]
for x, y, w, h, label, face, text in boxes:
    patch = FancyBboxPatch(
        (x, y),
        w,
        h,
        boxstyle="round,pad=0.4,rounding_size=1.2",
        facecolor=face,
        edgecolor="#444444",
        linewidth=1.0,
    )
    ax.add_patch(patch)
    ax.text(x + w / 2.0, y + h / 2.0, label, ha="center", va="center", fontsize=10.5, color=text)

arrows = [
    (20.2, 31.0, 22.8, 31.0),
    (40.2, 32.5, 42.8, 40.0),
    (40.2, 29.5, 42.8, 22.5),
    (62.2, 40.0, 64.8, 33.0),
    (62.2, 22.5, 64.8, 29.0),
    (80.2, 31.0, 82.8, 31.0),
]
for x0, y0, x1, y1 in arrows:
    arrow = FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=13, color="#555555")
    ax.add_patch(arrow)

loop_box = FancyBboxPatch(
    (60.0, 7.0),
    25.0,
    9.0,
    boxstyle="round,pad=0.4,rounding_size=1.2",
    facecolor="white",
    edgecolor=RED,
    linewidth=1.6,
    linestyle="--",
)
ax.add_patch(loop_box)
ax.text(
    72.5,
    11.5,
    "Acquire 32 labels, refit\nbudgets 64 → 96 → 128 → 160",
    ha="center",
    va="center",
    fontsize=10,
    color=RED,
)
feedback_in = FancyArrowPatch(
    (89.5, 25.5),
    (84.0, 14.0),
    arrowstyle="-|>",
    mutation_scale=13,
    color=RED,
    linestyle="--",
    linewidth=1.4,
)
ax.add_patch(feedback_in)
feedback_out = FancyArrowPatch(
    (59.2, 11.5),
    (31.5, 25.2),
    arrowstyle="-|>",
    mutation_scale=13,
    color=RED,
    linestyle="--",
    linewidth=1.4,
)
ax.add_patch(feedback_out)
ax.text(
    50.0,
    3.0,
    "The mixture weight is allowed to reach zero, so the method can report that quantum adds nothing.",
    ha="center",
    fontsize=10.5,
    color=DARK,
    style="italic",
)
ax.set_title(
    "A quantum representation that has to earn its place against a classical anchor",
    fontsize=14.5,
    pad=12,
)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig2-approach.png"), bbox_inches="tight")
plt.close(fig)
print("saved fig2-approach.png")

# --- figure 3: the evidence pipeline and its gates ---
fig, ax = plt.subplots(figsize=(11.0, 4.1))
ax.set_xlim(0, 100)
ax.set_ylim(0, 40)
ax.axis("off")

stages = [
    (2.0, "Source audit", "3,689 unseen ChEMBL 37 parents\n3,593 scaffold-disjoint retained", BLUE),
    (26.0, "Partition freeze", "Joint scaffold + document split\n680 molecules sealed as test", GREEN),
    (50.0, "Protocol freeze", "9 arms × 5 seeds × 3 budgets\nhashed before any model fit", DARK),
    (74.0, "Single evaluation", "91,800 sealed probability rows\nscored once, hashes re-verified", RED),
]
for x, head, body, color in stages:
    patch = FancyBboxPatch(
        (x, 12.0),
        22.0,
        18.0,
        boxstyle="round,pad=0.5,rounding_size=1.4",
        facecolor="white",
        edgecolor=color,
        linewidth=2.0,
    )
    ax.add_patch(patch)
    ax.text(x + 11.0, 26.0, head, ha="center", va="center", fontsize=12, color=color, weight="bold")
    ax.text(x + 11.0, 18.5, body, ha="center", va="center", fontsize=10, color=DARK)

for x in [24.2, 48.2, 72.2]:
    arrow = FancyArrowPatch((x, 21.0), (x + 1.6, 21.0), arrowstyle="-|>", mutation_scale=14, color="#555555")
    ax.add_patch(arrow)

ax.text(
    50.0,
    5.0,
    "Every gate is a file in the repository: protocol JSON, input hashes, prediction hashes, run manifests.\n"
    "The scripts refuse to overwrite a frozen experiment, so a judge can re-run the conclusion, not just read it.",
    ha="center",
    fontsize=10.5,
    color=DARK,
)
ax.set_title(
    "The product is an auditable evidence pipeline, not a notebook result",
    fontsize=14.5,
    pad=12,
)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig3-pipeline.png"), bbox_inches="tight")
plt.close(fig)
print("saved fig3-pipeline.png")

# --- figure 4: the predictive result ---
ckpt = {}
for row in csv.DictReader(open(CKPT_CSV)):
    ckpt.setdefault(row["arm"], {})[int(row["budget"])] = float(row["ap"])

areas = {}
for row in csv.DictReader(open(AREA_CSV)):
    areas[row["arm"]] = float(row["mean"])

contrasts = []
for row in csv.DictReader(open(CONTRAST_CSV)):
    contrasts.append(row)

budgets = [96, 128, 160]
show_arms = [
    ("wl_AL", "Weisfeiler–Leman (classical)", GREEN, "-", "s"),
    ("quantum_AL", "Quantum-walk mixture", RED, "-", "o"),
    ("chem8_AL", "chem8 descriptors", BLUE, "--", "^"),
    ("diffusion_AL", "Classical diffusion walk", GREY, ":", "v"),
]

fig, axes = plt.subplots(1, 2, figsize=(11.4, 4.3))

ax = axes[0]
for arm, label, color, style, marker in show_arms:
    values = []
    for budget in budgets:
        values.append(ckpt[arm][budget])
    width = 2.4 if arm == "quantum_AL" else 1.5
    fill = color if arm in ("quantum_AL", "wl_AL") else "white"
    ax.plot(
        budgets,
        values,
        color=color,
        linestyle=style,
        linewidth=width,
        marker=marker,
        markersize=7,
        markerfacecolor=fill,
        markeredgecolor=color,
        label=label + "  (area " + format(areas[arm], ".3f") + ")",
    )
ax.set_xticks(budgets)
ax.set_xlabel("Total labels acquired")
ax.set_ylabel("Average precision on sealed holdout")
ax.set_title("Label-efficiency curves: no quantum separation", fontsize=12)
ax.legend(fontsize=8.6, loc="lower right", frameon=False)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

ax = axes[1]
names = {
    "wl_AL": "vs Weisfeiler–Leman",
    "chem8_AL": "vs chem8",
    "diffusion_AL": "vs diffusion walk",
    "rf_AL": "vs random forest",
    "morgan_AL": "vs Morgan",
}
order = ["wl_AL", "chem8_AL", "diffusion_AL", "rf_AL", "morgan_AL"]
ypos = 0
for key in order:
    item = None
    for row in contrasts:
        if row["comparator"] == key:
            item = row
    mean = float(item["mean_difference"])
    low = float(item["lower_99"])
    high = float(item["upper_99"])
    passes = item["passes"] == "True"
    color = GREEN if passes else RED
    ax.plot([low, high], [ypos, ypos], color=color, linewidth=2.2)
    ax.plot([mean], [ypos], marker="o", markersize=8, color=color)
    tag = "clears" if passes else "crosses zero"
    ax.text(0.225, ypos, tag, fontsize=9.5, color=color, va="center")
    ypos = ypos + 1
ax.axvline(0.0, color=DARK, linewidth=1.2)
ax.set_yticks(range(len(order)))
ax.set_yticklabels([names[k] for k in order], fontsize=10)
ax.set_xlim(-0.11, 0.32)
ax.set_xlabel("Quantum-walk mixture minus comparator (99% interval)")
ax.set_title("Three of five co-primary contrasts failed", fontsize=12)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

fig.suptitle(
    "We ran the experiment that could have embarrassed us, and reported what it said",
    fontsize=14.5,
    y=1.0,
)
fig.tight_layout(rect=(0, 0, 1, 0.93))
fig.savefig(os.path.join(OUT, "fig4-evidence.png"), bbox_inches="tight")
plt.close(fig)
print("saved fig4-evidence.png")

# --- figure 5: the compiler resource pilot ---
zx_rows = []
for row in csv.DictReader(open(ZX_CSV)):
    zx_rows.append(row)

pipelines = ["standard", "zx_full", "zx_teleport"]
labels = {"standard": "Standard\nQiskit", "zx_full": "ZX full", "zx_teleport": "ZX teleport"}
counts = {}
for name in pipelines:
    counts[name] = {"ok": 0, "parser": 0, "other": 0}
for row in zx_rows:
    name = row["pipeline"]
    if name not in counts:
        continue
    if row["status"] == "ok":
        counts[name]["ok"] = counts[name]["ok"] + 1
    elif row["status"].startswith("upstream_rewrite"):
        counts[name]["parser"] = counts[name]["parser"] + 1
    else:
        counts[name]["other"] = counts[name]["other"] + 1

paired = {}
for row in zx_rows:
    if row["status"] != "ok" or not row["cx"]:
        continue
    key = (row["candidate_id"], row["time"], row["target"], row["seed"])
    paired.setdefault(key, {})[row["pipeline"]] = float(row["cx"])

ratios = {"zx_full": [], "zx_teleport": []}
for key in paired:
    group = paired[key]
    if "standard" not in group:
        continue
    for name in ratios:
        if name in group:
            ratios[name].append(group[name] / group["standard"])

fig, axes = plt.subplots(1, 2, figsize=(11.4, 4.3))

ax = axes[0]
xs = range(len(pipelines))
ok_vals = [counts[p]["ok"] for p in pipelines]
parser_vals = [counts[p]["parser"] for p in pipelines]
other_vals = [counts[p]["other"] for p in pipelines]
bottom2 = [ok_vals[i] + parser_vals[i] for i in range(len(pipelines))]
ax.bar(xs, ok_vals, color=GREEN, width=0.55, label="verified")
ax.bar(xs, parser_vals, bottom=ok_vals, color=GREY, width=0.55, label="blocked upstream (ZX parser)")
ax.bar(xs, other_vals, bottom=bottom2, color=RED, width=0.55, label="failed final compilation")
for i in range(len(pipelines)):
    ax.text(i, ok_vals[i] / 2.0, str(ok_vals[i]), ha="center", va="center", color="white", fontsize=12)
ax.set_xticks(list(xs))
ax.set_xticklabels([labels[p] for p in pipelines])
ax.set_ylabel("Compilation records (144 planned each)")
ax.set_title("Every planned record accounted for", fontsize=12)
ax.legend(fontsize=9, frameon=False, loc="lower right")
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

ax = axes[1]
positions = [1, 2]
data = [ratios["zx_full"], ratios["zx_teleport"]]
box = ax.boxplot(data, positions=positions, widths=0.45, patch_artist=True, showfliers=False)
for patch, color in zip(box["boxes"], [RED, BLUE]):
    patch.set_facecolor(color)
    patch.set_alpha(0.35)
    patch.set_edgecolor(color)
for element in ["medians", "whiskers", "caps"]:
    for item in box[element]:
        item.set_color(DARK)
ax.axhline(1.0, color=GREEN, linestyle="--", linewidth=1.6)
ax.text(2.45, 1.02, "no change", color=GREEN, fontsize=10, va="bottom", ha="right")
for i, name in enumerate(["zx_full", "zx_teleport"]):
    values = sorted(ratios[name])
    median = values[len(values) // 2]
    ax.text(positions[i], median + 0.12, format(median, ".2f") + "×", ha="center", fontsize=12, color=DARK)
ax.set_xticks(positions)
ax.set_xticklabels(["ZX full", "ZX teleport"])
ax.set_ylabel("Two-qubit gates relative to standard Qiskit")
ax.set_title("ZX rewriting made the circuits worse or equal", fontsize=12)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)

fig.suptitle(
    "The cheap-hardware shortcut does not exist yet — we measured it instead of assuming it",
    fontsize=14.5,
    y=1.0,
)
fig.tight_layout(rect=(0, 0, 1, 0.93))
fig.savefig(os.path.join(OUT, "fig5-zx.png"), bbox_inches="tight")
plt.close(fig)
print("saved fig5-zx.png", counts, {k: len(v) for k, v in ratios.items()})

# --- figure 6: where the signal actually came from ---
ladder = [
    (1, "morgan_AL", "Morgan\nfingerprint", GREY),
    (2, "rf_AL", "Morgan +\nrandom forest", GREY),
    (3, "diffusion_AL", "Classical\ndiffusion walk", BLUE),
    (4, "chem8_AL", "chem8\ndescriptors", BLUE),
    (5, "quantum_AL", "Quantum-walk\nmixture", RED),
    (6, "wl_AL", "Weisfeiler–Leman\ngraph kernel", GREEN),
]

fig, ax = plt.subplots(figsize=(11.0, 4.5))
xs = []
ys = []
for pos, arm, label, color in ladder:
    xs.append(pos)
    ys.append(areas[arm])
ax.plot(xs, ys, color="#BBBBBB", linewidth=1.2, zorder=1)
for pos, arm, label, color in ladder:
    ax.scatter([pos], [areas[arm]], s=190, color=color, zorder=3, edgecolor="white", linewidth=1.4)
    ax.text(pos, areas[arm] + 0.016, format(areas[arm], ".3f"), ha="center", fontsize=10.5, color=DARK)

ax.scatter([7.3], [0.70], s=230, facecolor="white", edgecolor=GREEN, linewidth=2.4, zorder=3, marker="o")
ax.text(7.3, 0.70, "?", ha="center", va="center", fontsize=14, color=GREEN, weight="bold")
ax.annotate(
    "Simulated electronic-structure\ndescriptors — not yet tested",
    xy=(7.3, 0.683),
    xytext=(5.55, 0.545),
    fontsize=10.5,
    color=GREEN,
    arrowprops=dict(arrowstyle="->", color=GREEN, linewidth=1.3),
)

ax.axvspan(6.6, 8.0, color=GREEN, alpha=0.06)
ax.set_xticks([item[0] for item in ladder] + [7.3])
ax.set_xticklabels([item[2] for item in ladder] + ["electronic\nstructure"], fontsize=9.5)
ax.set_xlim(0.4, 8.0)
ax.set_ylim(0.44, 0.74)
ax.set_ylabel("Mean AP learning-curve area")
ax.set_xlabel("Increasing structural and physical content of the representation →")
ax.set_title(
    "Performance tracks how much structure the representation encodes, not how quantum it is",
    fontsize=14,
    pad=12,
)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig6-strategy.png"), bbox_inches="tight")
plt.close(fig)
print("saved fig6-strategy.png")

# --- figure 7: roadmap with gates ---
phases = [
    ("Condition-harmonized holdout", 0, 4, BLUE, "Gate: single-protocol\nsources only"),
    ("Electronic-structure descriptors", 4, 8, GREEN, "Gate: beats DFT\ncontrol at 128 labels"),
    ("Resource and readout accounting", 4, 12, GREY, "Gate: readout cost\nbelow classical sim"),
    ("qBraid hardware pilot", 12, 8, RED, "Gate: survives\nnoisy shots"),
    ("Prospective blinded assay panel", 20, 10, DARK, "Gate: fewer assays per\ntrue liability found"),
]

fig, ax = plt.subplots(figsize=(11.2, 4.4))
ypos = len(phases)
ticks = []
names_y = []
for label, start, length, color, gate in phases:
    ax.barh(ypos, length, left=start, height=0.5, color=color, alpha=0.9)
    ax.plot([start + length], [ypos], marker="D", markersize=10, color=color, markeredgecolor="white")
    ax.text(start + length + 0.9, ypos, gate, va="center", ha="left", fontsize=9.5, color=color)
    ticks.append(ypos)
    names_y.append(label)
    ypos = ypos - 1

ax.set_yticks(ticks)
ax.set_yticklabels(names_y, fontsize=11)
ax.set_ylim(0.3, len(phases) + 0.8)
ax.set_xlim(0, 42)
ax.set_xticks([0, 4, 8, 12, 16, 20, 24, 28])
ax.set_xlabel("Weeks from award")
ax.set_title(
    "Four kill gates before any quantum claim, and a classical ship route if they fail",
    fontsize=14,
    pad=12,
)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_visible(False)
fig.tight_layout()
fig.savefig(os.path.join(OUT, "fig7-roadmap.png"), bbox_inches="tight")
plt.close(fig)
print("saved fig7-roadmap.png")

print("all figures written to", OUT)
