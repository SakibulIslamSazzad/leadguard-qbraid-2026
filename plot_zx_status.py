"""Presentation figure only; preserve the original benchmark summary and its hashes."""
import hashlib
import json
import os
from pathlib import Path

root = Path(__file__).resolve().parent
os.environ["MPLCONFIGDIR"] = str(root / "data/zx-pilot-v1/matplotlib-cache")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd

folder = root / "results/zx-pilot-v1"
assert not (folder / "status-figure-manifest.json").exists()
original = json.loads((folder / "benchmark-output-manifest.json").read_text())
for name, expected in original["sha256"].items():
    assert hashlib.sha256((folder / name).read_bytes()).hexdigest() == expected, name
table = pd.read_csv(folder / "compilation-records.csv")
pipelines = ["standard", "zx_full", "zx_teleport"]
valid, upstream, rejected = [], [], []
for pipeline in pipelines:
    group = table[table.pipeline == pipeline]
    assert len(group) == 144
    valid.append(int(group.status.eq("ok").sum()))
    upstream.append(int(group.status.str.startswith("upstream").sum()))
    rejected.append(int(group.status.eq("worker_error").sum()))
assert sum(valid) == 336 and sum(upstream) == 72 and sum(rejected) == 24
font_manager.findfont("Times New Roman", fallback_to_default=False)
plt.rcParams.update({"font.family": "Times New Roman", "font.size": 12, "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none"})
fig, ax = plt.subplots(figsize=(8.8, 5.8))
x = np.arange(3)
ax.bar(x, valid, width=0.62, color=["#2465B6", "#C53645", "#16815B"], label="Valid")
ax.bar(x, upstream, width=0.62, bottom=valid, color="#dddddd", edgecolor="black", hatch="///", linewidth=0.8, label="Blocked by parser failure")
ax.bar(x, rejected, width=0.62, bottom=np.array(valid) + upstream, color="white", edgecolor="black", hatch="xxx", linewidth=0.8, label="Rejected by verifier")
for i in range(3):
    ax.text(i, valid[i] / 2, f"{valid[i]} valid", color="white", ha="center", va="center", weight="bold", fontsize=13)
    ax.text(i, 148, "144 planned", ha="center", fontsize=11)
    if upstream[i]:
        ax.text(i, valid[i] + upstream[i] / 2, str(upstream[i]), ha="center", va="center", bbox={"facecolor": "#eeeeee", "edgecolor": "none", "pad": 1.5}, fontsize=11)
    ax.text(i, valid[i] + upstream[i] + rejected[i] / 2, str(rejected[i]), ha="center", va="center", bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.5}, fontsize=10)
ax.set_xticks(x, ["Standard", "ZX full", "ZX teleport"])
ax.set_ylabel("Planned final compilation cases")
ax.set_ylim(0, 161)
ax.spines[["top", "right"]].set_visible(False)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=3, frameon=False, fontsize=10)
fig.suptitle("ZX pilot: all 432 planned cases accounted for", fontsize=16, y=0.98)
ax.set_title("Correctness/completion criterion not met", fontsize=12, pad=23, color="#C53645")
fig.text(0.5, 0.015, "336 valid | 72 blocked | 24 verification failures\nNo overall gate-reduction or quantum-advantage claim is supported by this run.", ha="center", fontsize=11)
fig.tight_layout(rect=[0, 0.11, 1, 0.93])
hashes = {}
for extension in ["png", "pdf", "svg"]:
    path = folder / ("pilot-status." + extension)
    fig.savefig(path, dpi=300, bbox_inches="tight")
    hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
plt.close(fig)
manifest = {"purpose": "Presentation-only figure revision; original benchmark outputs unchanged", "original_output_manifest_sha256": hashlib.sha256((folder / "benchmark-output-manifest.json").read_bytes()).hexdigest(), "code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "sha256": hashes}
(folder / "status-figure-manifest.json").write_text(json.dumps(manifest, indent=2))
print("Presentation figure saved; original benchmark and summary preserved.")
