import ast
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from rdkit import Chem

root = Path(__file__).resolve().parent
protocol_path = root / "zx_pilot_protocol.json"
config = json.loads(protocol_path.read_text())
source = root / config["selection"]["source"]
local = root / "data/zx-pilot-v1"
reports = root / "results/zx-pilot-v1"
local.mkdir(exist_ok=True)
reports.mkdir(exist_ok=True)
manifest_path = reports / "protocol-freeze.json"
names = ["zx_pilot_protocol.json", "ZX_PILOT_PROTOCOL.md", "freeze_zx_pilot_protocol.py", config["selection"]["source"], "requirements-lock.txt", "walk_validation_protocol.json", "al_features.py", "results/active-learning-v1/evaluation/evaluation-output-manifest.json"]
input_hashes = {}
for name in names:
    input_hashes[name] = hashlib.sha256((root / name).read_bytes()).hexdigest()
if manifest_path.exists():
    previous = json.loads(manifest_path.read_text())
    assert previous["input_sha256"] == input_hashes, "Inputs changed: versioned amendment required"
    for name, expected in previous["output_sha256"].items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
    print("Existing ZX protocol freeze verified; no files rewritten.")
    raise SystemExit(0)
tree = ast.parse(Path(__file__).read_text())
assert not any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)) for node in ast.walk(tree))
frame = pd.read_csv(source, keep_default_na=False)
assert frame.candidate_id.is_unique and "label" not in frame.columns and "p" not in frame.columns
frame = frame[frame.partition.isin(config["selection"]["eligible_partitions"])].copy()
atoms, ranks = [], []
for row in frame.itertuples():
    mol = Chem.MolFromSmiles(row.smiles)
    assert mol is not None and mol.GetNumAtoms() > 0
    atoms.append(mol.GetNumAtoms())
    ranks.append(hashlib.sha256(("zx-pilot-v1|" + row.candidate_id).encode()).hexdigest())
frame["atoms"] = atoms
frame["selection_rank"] = ranks
selected, summaries = [], []
for low, high in config["selection"]["strata_inclusive_atoms"]:
    group = frame[frame.atoms.between(low, high)].sort_values(["selection_rank", "candidate_id"])
    assert len(group) >= 2, f"Insufficient candidates in atom stratum{low}-{high}; amend before selection"
    chosen = group.head(2).copy()
    chosen["stratum"] = f"{low}-{high}"
    chosen["qubits"] = [max(1, (int(n) - 1).bit_length()) for n in chosen.atoms]
    selected.append(chosen)
    summaries.append({"stratum": f"{low}-{high}", "eligible": len(group), "selected": 2, "selected_atom_counts": ";".join(str(n) for n in chosen.atoms), "selected_qubits": ";".join(str(n) for n in chosen.qubits)})
selection = pd.concat(selected, ignore_index=True)
assert len(selection) == 8 and selection.candidate_id.is_unique
assert not selection.partition.isin(["test", "calibration"]).any()
selection.to_csv(local / "selected-structures.csv", index=False)
pd.DataFrame(summaries).to_csv(reports / "selection-audit.csv", index=False)
jobs = []
for row in selection.itertuples():
    for t in [1, 2, 4]:
        for pipeline in ["standard", "zx_full", "zx_teleport"]:
            for target in ["line", "all_to_all"]:
                for seed in [1, 2, 3]:
                    jobs.append({"candidate_id": row.candidate_id, "time": t, "pipeline": pipeline, "target": target, "seed": seed, "atoms": row.atoms, "qubits": row.qubits, "status": "planned_not_executed"})
assert len(jobs) == 432
pd.DataFrame(jobs).to_csv(local / "planned-compilations.csv", index=False)
manifest = {"utc": datetime.now(timezone.utc).isoformat(), "study_date": "2026-11-27", "status": config["status"], "molecules": 8, "reference_matrices_planned": 24, "final_compilations_planned": 432, "position_qubits_max": int(selection.qubits.max()), "localized_start_time_settings_per_pipeline_target_seed": int(selection.atoms.sum()) * 3, "projected_shots_per_pipeline_target_seed": int(selection.atoms.sum()) * 3 * 8192, "labels_read": False, "prediction_files_read": False, "circuit_compilation_executed": False, "environment_modified": False, "implementation_freeze_pending": True, "input_sha256": input_hashes, "output_sha256": {}}
for path in [local / "selected-structures.csv", local / "planned-compilations.csv", reports / "selection-audit.csv"]:
    manifest["output_sha256"][path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
manifest_path.write_text(json.dumps(manifest, indent=2))
print(pd.DataFrame(summaries).to_string(index=False))
print(json.dumps({key: value for key, value in manifest.items() if not key.endswith("sha256")}, indent=2))
