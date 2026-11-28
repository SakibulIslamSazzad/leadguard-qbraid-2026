"""Postprocess only a completed frozen benchmark; never compile or tune circuits."""
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

os.environ["MPLCONFIGDIR"] = str(Path(__file__).resolve().parent / "data/zx-pilot-v1/matplotlib-cache")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd

root = Path(__file__).resolve().parent
reports = root / "results/zx-pilot-v1"
local = root / "data/zx-pilot-v1"
assert (reports / "benchmark-complete.json").exists(), "Benchmark must finish before postprocessing"
assert not (reports / "benchmark-output-manifest.json").exists(), "Preserve completed summary"
freeze = json.loads((reports / "implementation-freeze.json").read_text())
for name, expected in freeze["sha256"].items():
    assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
complete = json.loads((reports / "benchmark-complete.json").read_text())
table = pd.read_csv(reports / "compilation-records.csv")
planned = pd.read_csv(local / "planned-compilations.csv")
keys = ["candidate_id", "time", "pipeline", "target", "seed"]
assert len(table) == len(planned) == complete["records"] == 432
assert not table.duplicated(keys).any()
assert set(map(tuple, table[keys].to_numpy())) == set(map(tuple, planned[keys].to_numpy()))
assert int((table.status != "ok").sum()) == complete["failed_records"]
stage_rows = []
verified = 0
for row in table.itertuples():
    if row.status != "ok":
        continue
    key = row.candidate_id.replace(":", "-") + f"-t{row.time}-{row.pipeline}-{row.target}-{row.seed}"
    folder = local / "benchmark" / key
    result = json.loads((folder / "result.json").read_text())
    resources = json.loads((folder / "resource-counts.json").read_text())
    supervisor = json.loads((folder / "supervisor.json").read_text())
    assert result["status"] == supervisor["status"] == "ok"
    assert resources["operations"].get("cx", 0) == row.cx
    assert resources["two_qubit_depth"] == row.two_qubit_depth
    checks = result["verification"]
    assert checks["normalized_frobenius"] <= 1e-8 and checks["spectral"] <= 1e-7
    assert checks["maximum_start_tv"] <= 1e-7 and checks["maximum_padding_leakage"] <= 1e-10
    assert checks["maximum_feature_error"] <= 1e-6
    verified += 1

# Retain timing and failures for common sources, cached rewrites and final compiles.
for parent in [local / "references", local / "benchmark"]:
    for path in sorted(parent.glob("*-request.json")):
        request = json.loads(path.read_text())
        folder = Path(request["output"])
        supervisor_path = folder / "supervisor.json"
        assert supervisor_path.exists(), "Missing stage outcome"
        supervisor = json.loads(supervisor_path.read_text())
        record = {"stage": request["stage"], "job": path.stem, "status": supervisor["status"], "supervised_seconds": supervisor["seconds"], "peak_tree_rss_sampled_bytes": supervisor["peak_tree_rss_sampled_bytes"]}
        result_path = folder / "result.json"
        if result_path.exists():
            result = json.loads(result_path.read_text())
            record.update(result["timing"])
            record["maximum_feature_error"] = result["verification"]["maximum_feature_error"]
        record["artifact_bytes"] = sum(p.stat().st_size for p in folder.iterdir() if p.is_file())
        if supervisor["status"] != "ok":
            log_path = folder / "worker.log"
            log = log_path.read_text(encoding="utf-8") if log_path.exists() else ""
            record["failure_category"] = supervisor["status"]
            if "Phase expression" in log and "unbound variables" in log:
                record["failure_category"] = "qasm_phase_parser_unbound_variable"
            elif "zx_verify_matrix.py" in log and "AssertionError:" in log:
                record["failure_category"] = "matrix_or_feature_verification_failure"
            record["last_log_line"] = log.strip().splitlines()[-1] if log.strip() else ""
        stage_rows.append(record)
timing = pd.DataFrame(stage_rows)
timing.to_csv(reports / "all-stage-resources.csv", index=False)
timing[timing.status != "ok"].to_csv(reports / "failed-stages.csv", index=False)
timing.groupby(["stage", "status"]).agg(jobs=("job", "count"), supervised_seconds=("supervised_seconds", "sum"), maximum_sampled_rss_bytes=("peak_tree_rss_sampled_bytes", "max"), artifact_bytes=("artifact_bytes", "sum")).to_csv(reports / "stage-resource-summary.csv")
status_counts = table.groupby(["pipeline", "target", "status"]).size().rename("records")
status_counts.to_csv(reports / "status-counts.csv")

# Independently reconcile the prespecified primary aggregation and decision.
primary = table[(table.target == "line") & table.pipeline.isin(["standard", "zx_full"])]
assert bool(primary.status.eq("ok").all()) == complete["primary_all_correct"]
if complete["primary_all_correct"]:
    baseline = primary[primary.pipeline == "standard"].set_index(["candidate_id", "time", "seed"])
    intervention = primary[primary.pipeline == "zx_full"].set_index(["candidate_id", "time", "seed"])
    paired = pd.DataFrame({"cx_reduction": (baseline.cx - intervention.cx) / baseline.cx.clip(lower=1), "depth_ratio": intervention.two_qubit_depth / baseline.two_qubit_depth.clip(lower=1)})
    molecules = paired.groupby(["candidate_id", "time"]).median().groupby("candidate_id").mean()
    assert len(molecules) == 8
    assert np.isclose(molecules.cx_reduction.median(), complete["median_cx_reduction"])
    assert np.isclose(molecules.depth_ratio.median(), complete["median_depth_ratio"])
    expected = molecules.cx_reduction.median() >= 0.20 and molecules.depth_ratio.median() <= 1.05 and (molecules.cx_reduction > 0).sum() >= 6
    assert bool(expected) == complete["primary_success"]
else:
    assert not complete["primary_success"]

font_manager.findfont("Times New Roman", fallback_to_default=False)
plt.rcParams.update({"font.family": "Times New Roman", "font.size": 11, "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none"})
colors = {"standard": "#2465B6", "zx_full": "#C53645", "zx_teleport": "#16815B"}
fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw={"width_ratios": [1.4, 1]})
if complete["primary_all_correct"]:
    positions = np.arange(8)
    axes[0].bar(positions, 100 * molecules.cx_reduction, color=colors["zx_full"], width=0.65)
    axes[0].axhline(20, color=colors["standard"], linestyle="--", label="Prespecified 20% target")
    axes[0].axhline(0, color="black", linewidth=0.8)
    axes[0].set_xticks(positions, [f"M{i + 1}" for i in positions])
    axes[0].set_ylabel("CX reduction versus standard (%)")
    axes[0].set_xlabel("Fixed molecules (ID order)")
    axes[0].set_title("Primary ZX full comparison on line topology")
    axes[0].legend(frameon=False)
else:
    axes[0].axis("off")
    axes[0].text(0.05, 0.6, "Primary comparison invalid/incomplete\nFailed cases retained; no success claim", transform=axes[0].transAxes, color=colors["zx_full"], fontsize=14)
labels = ["Standard", "ZX full", "ZX teleport"]
ok_counts, failed_counts = [], []
for pipeline in ["standard", "zx_full", "zx_teleport"]:
    group = table[table.pipeline == pipeline]
    ok_counts.append(int(group.status.eq("ok").sum()))
    failed_counts.append(int(group.status.ne("ok").sum()))
axes[1].bar(labels, ok_counts, color=[colors[p] for p in ["standard", "zx_full", "zx_teleport"]], label="Correct/completed")
axes[1].bar(labels, failed_counts, bottom=ok_counts, color="white", edgecolor="black", hatch="///", label="Failed/upstream failed")
axes[1].set_ylim(0, 165)
axes[1].set_ylabel("Final compilation records")
axes[1].set_title("All 432 planned cases retained")
axes[1].legend(frameon=False)
for index, count in enumerate(ok_counts):
    axes[1].text(index, 148, f"{count}/144 valid", ha="center")
verdict = "Engineering criterion met" if complete["primary_success"] else "Engineering criterion not met"
fig.suptitle("ZX molecular-walk resource pilot — " + verdict, fontsize=15)
fig.text(0.5, 0.015, "Compiler resources only; no predictive, hardware-fidelity or quantum-speedup claim. No inferential error bars.", ha="center", fontsize=10)
fig.tight_layout(rect=[0, 0.06, 1, 0.93])
for extension in ["png", "pdf", "svg"]:
    fig.savefig(reports / ("pilot-overview." + extension), dpi=300, bbox_inches="tight")
plt.close(fig)

lines = ["ZX resource pilot results", "", verdict + ".", "", json.dumps(complete, indent=2), "", "All432 planned records reconciled against the frozen job plan.", f"Successful compiled artifacts independently verified: {verified}.", "Common-source and cached-rewrite costs are listed separately from final compilation.", "RSS is process-tree memory sampled every50ms, not an OS hard cap or guaranteed true peak.", "Inspect failed-stages.csv for parser/conversion failures versus numerical verification failures. An upstream parser failure is not evidence that the intended ZX rewrite changes the physics or cannot reduce resources.", "An incomplete primary pipeline cannot support a resource-success claim; successful-case-only gains are not substituted for the frozen criterion.", "Quantum compiler changes preserve the computation; gate reductions do not imply better hERG prediction.", "No QPU/noisy-shot run was performed. Measurement counts and shot budgets remain projections.", "The completed predictive study remains negative under its frozen joint criterion.", "Startup eligibility remains unconfirmed in this conversation; user reports contacting the organizers."]
(reports / "BENCHMARK_RESULTS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
hashes = {}
for path in sorted(reports.iterdir()):
    if path.is_file():
        hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
manifest = {"utc": datetime.now(timezone.utc).isoformat(), "status": "COMPLETE_FROZEN_PILOT_VERIFIED", "planned_and_observed_records": 432, "successful_artifacts_verified": verified, "primary_success": complete["primary_success"], "implementation_manifest_sha256": hashlib.sha256((reports / "implementation-freeze.json").read_bytes()).hexdigest(), "summary_code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "sha256": hashes}
(reports / "benchmark-output-manifest.json").write_text(json.dumps(manifest, indent=2))
print(json.dumps(complete, indent=2))
