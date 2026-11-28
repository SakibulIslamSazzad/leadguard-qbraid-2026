import argparse
import hashlib
import json
import runpy
from pathlib import Path

import pandas as pd

parser = argparse.ArgumentParser()
parser.add_argument("--execute", action="store_true")
args = parser.parse_args()
assert args.execute, "Explicit --execute required; default does not benchmark"
root = Path(__file__).resolve().parent
local = root / "data/zx-pilot-v1"
reports = root / "results/zx-pilot-v1"
freeze = json.loads((reports / "implementation-freeze.json").read_text())
for name, expected in freeze["sha256"].items():
    assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
destination = local / "benchmark"
assert not destination.exists(), "Preserve pilot comparison; do not retry with changed settings"
destination.mkdir()
selected = pd.read_csv(local / "selected-structures.csv")
records = []
for row in selected.itertuples():
    for t in [1, 2, 4]:
        key = row.candidate_id.replace(":", "-") + f"-t{t}"
        reference = local / "references" / key
        for pipeline in ["standard", "zx_full", "zx_teleport"]:
            circuit_input = reference
            rewrite_status = "not_applicable"
            if pipeline != "standard":
                circuit_input = destination / (key + "-" + pipeline)
                request = {"stage": "rewrite", "reference": str(reference), "pipeline": pipeline, "output": str(circuit_input)}
                path = destination / (key + "-" + pipeline + "-request.json")
                path.write_text(json.dumps(request, indent=2))
                rewrite = runpy.run_path(str(root / "zx_supervise.py"), init_globals={"request_path": path})["outcome"]
                rewrite_status = rewrite["status"]
            for target in ["line", "all_to_all"]:
                for seed in [1, 2, 3]:
                    record = {"candidate_id": row.candidate_id, "time": t, "pipeline": pipeline, "target": target, "seed": seed, "rewrite_status": rewrite_status}
                    if rewrite_status not in ["ok", "not_applicable"]:
                        record["status"] = "upstream_rewrite_" + rewrite_status
                    else:
                        output = destination / f"{key}-{pipeline}-{target}-{seed}"
                        request = {"stage": "compile", "reference": str(reference), "circuit_input": str(circuit_input), "pipeline": pipeline, "target": target, "seed": seed, "output": str(output)}
                        path = destination / f"{key}-{pipeline}-{target}-{seed}-request.json"
                        path.write_text(json.dumps(request, indent=2))
                        outcome = runpy.run_path(str(root / "zx_supervise.py"), init_globals={"request_path": path})["outcome"]
                        record.update(status=outcome["status"], supervised_seconds=outcome["seconds"], peak_tree_rss_sampled_bytes=outcome["peak_tree_rss_sampled_bytes"])
                        if outcome["status"] == "ok":
                            resources = json.loads((output / "resource-counts.json").read_text())
                            record.update(cx=resources["operations"].get("cx", 0), total_depth=resources["total_depth"], two_qubit_depth=resources["two_qubit_depth"])
                    records.append(record)
                    pd.DataFrame(records).to_csv(reports / "compilation-records.csv", index=False)
            print(key, pipeline, "records complete", flush=True)
assert len(records) == 432
table = pd.DataFrame(records)
primary = table[(table.target == "line") & table.pipeline.isin(["standard", "zx_full"])]
all_valid = primary.status.eq("ok").all()
summary = {"status": "BENCHMARK_COMPLETE", "records": len(table), "failed_records": int((table.status != "ok").sum()), "primary_all_correct": bool(all_valid), "primary_success": False}
if all_valid:
    baseline = primary[primary.pipeline == "standard"].set_index(["candidate_id", "time", "seed"])
    zx_full = primary[primary.pipeline == "zx_full"].set_index(["candidate_id", "time", "seed"])
    paired = pd.DataFrame({"cx_reduction": (baseline.cx - zx_full.cx) / baseline.cx.clip(lower=1), "depth_ratio": zx_full.two_qubit_depth / baseline.two_qubit_depth.clip(lower=1), "zero_baseline": baseline.cx.eq(0)})
    per_source = paired.groupby(["candidate_id", "time"])[["cx_reduction", "depth_ratio"]].median()
    per_molecule = per_source.groupby("candidate_id").mean()
    paired.to_csv(reports / "primary-paired.csv")
    per_source.to_csv(reports / "primary-per-source.csv")
    per_molecule.to_csv(reports / "primary-per-molecule.csv")
    reduction = float(per_molecule.cx_reduction.median())
    depth = float(per_molecule.depth_ratio.median())
    positive = int((per_molecule.cx_reduction > 0).sum())
    summary.update(median_cx_reduction=reduction, median_depth_ratio=depth, positive_molecules=positive, primary_success=bool(reduction >= 0.20 and depth <= 1.05 and positive >= 6))
summary["claims"] = "Compiler resource feasibility only; no predictive, hardware fidelity or quantum speedup claim"
(reports / "benchmark-complete.json").write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))
