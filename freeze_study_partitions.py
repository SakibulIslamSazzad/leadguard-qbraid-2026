import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

root = Path(__file__).resolve().parent
source = root / "data/assay-audit-chembl37-v2"
output = root / "data/study-partitions-v1"
reports = root / "results/study-partitions-v1"
protocol_path = root / "study_partition_protocol.json"
protocol = json.loads(protocol_path.read_text(encoding="utf-8"))
output.mkdir(exist_ok=True)
reports.mkdir(exist_ok=True)
parents_path = source / "candidate-parents.csv"
split_path = source / "unseen_parent_and_old_scaffold_joint_scaffold_document_feasibility.csv"
parents = pd.read_csv(parents_path, keep_default_na=False)
split = pd.read_csv(split_path)
cohort = split.merge(parents, on="candidate_id", validate="one_to_one")
assert len(cohort) == 3593
test = cohort[cohort.feasibility_held_out].copy()
remaining = cohort[~cohort.feasibility_held_out].copy()
assert len(test) == 680
components = []
for component, group in remaining.groupby("component"):
    identity = "|".join(sorted(group.candidate_id))
    components.append({"component": int(component), "size": len(group), "identity": identity})

# Pick components without inspecting labels. Calibration is shared across all arms and seeds.
selections = {}
for role, seed, target in [("calibration", 0, 32)] + [("initial", n, 64) for n in protocol["seeds"]]:
    ranked = []
    for item in components:
        if role == "initial" and item["component"] in selections["calibration"]:
            continue
        token = f"partition-v1|{role}|{seed}|{item['identity']}"
        ranked.append((hashlib.sha256(token.encode()).hexdigest(), item["component"], item["size"]))
    chosen = []
    count = 0
    for rank, component, size in sorted(ranked):
        if count + size <= target:
            chosen.append(component)
            count += size
        if count == target:
            break
    assert count == target, "Cannot fill exact quota without splitting components"
    selections["calibration" if role == "calibration" else str(seed)] = chosen

summaries = []
for seed in protocol["seeds"]:
    table = cohort.copy()
    table["partition"] = "pool"
    table.loc[table.feasibility_held_out, "partition"] = "test"
    table.loc[table.component.isin(selections["calibration"]), "partition"] = "calibration"
    table.loc[table.component.isin(selections[str(seed)]), "partition"] = "initial_train"
    assert table.groupby("component").partition.nunique().max() == 1
    assert table.groupby("scaffold").partition.nunique().max() == 1
    assert table.parent.is_unique and table.base_parent.is_unique
    docs = table[["document_ids", "partition"]].copy()
    docs["document_ids"] = docs.document_ids.str.split("|")
    assert docs.explode("document_ids").groupby("document_ids").partition.nunique().max() == 1
    counts = table.partition.value_counts().to_dict()
    assert counts == {"pool": 2817, "test": 680, "initial_train": 64, "calibration": 32}
    public = table[["candidate_id", "component", "partition", "smiles", "scaffold", "document_ids"]]
    public.to_csv(output / f"seed-{seed}-structures.csv", index=False)
    table[["candidate_id", "label", "partition"]].to_csv(output / f"seed-{seed}-labels-QUARANTINE.csv", index=False)
    for partition, group in table.groupby("partition"):
        summaries.append({"seed": seed, "partition": partition, "n": len(group), "positive": int(group.label.sum()), "negative": int((group.label == 0).sum()), "components": group.component.nunique()})
summary = pd.DataFrame(summaries)
summary.to_csv(reports / "partition-counts.csv", index=False)
hashes = {}
for path in [protocol_path, Path(__file__).resolve(), parents_path, split_path] + sorted(output.glob("*.csv")):
    hashes[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
manifest = {"utc": datetime.now(timezone.utc).isoformat(), "status": protocol["status"], "models_run": False, "checks": ["fixed holdout preserved", "3593 unique parents", "whole-component assignments", "pairwise scaffold/document separation", "exact partition sizes", "no label-based selection"], "sha256": hashes}
manifest_path = reports / "freeze-manifest.json"
if manifest_path.exists():
    previous = json.loads(manifest_path.read_text())
    assert previous["sha256"] == hashes, "Frozen inputs changed; create a new version instead"
else:
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print(summary.to_string(index=False))
print("Verified candidate membership; confirmatory release gates remain open.")
