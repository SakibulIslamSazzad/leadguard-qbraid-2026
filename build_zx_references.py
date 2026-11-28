import argparse
import hashlib
import json
import runpy
from pathlib import Path

import pandas as pd

parser = argparse.ArgumentParser()
parser.add_argument("--prepare", action="store_true")
args = parser.parse_args()
assert args.prepare, "Explicit --prepare required; default creates no source circuits"
root = Path(__file__).resolve().parent
local = root / "data/zx-pilot-v1"
reports = root / "results/zx-pilot-v1"
freeze = json.loads((reports / "protocol-freeze.json").read_text())
for section in ["input_sha256", "output_sha256"]:
    for name, expected in freeze[section].items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
assert not (reports / "implementation-freeze.json").exists()
validation = json.loads((reports / "implementation-validation.json").read_text())
assert validation["status"] == "passed"
for name, expected in validation["script_sha256"].items():
    assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
references = local / "references"
assert not references.exists(), "Preserve reference preparation; interruptions require an explicit audited resume"
references.mkdir()
selected = pd.read_csv(local / "selected-structures.csv")
rows = []
for row in selected.itertuples():
    for t in [1, 2, 4]:
        key = row.candidate_id.replace(":", "-") + f"-t{t}"
        output = references / key
        request = {"stage": "reference", "candidate_id": row.candidate_id, "smiles": row.smiles, "time": t, "output": str(output)}
        path = references / (key + "-request.json")
        path.write_text(json.dumps(request, indent=2))
        outcome = runpy.run_path(str(root / "zx_supervise.py"), init_globals={"request_path": path})["outcome"]
        rows.append({"candidate_id": row.candidate_id, "time": t, "status": outcome["status"], "seconds": outcome["seconds"], "peak_tree_rss_sampled_bytes": outcome["peak_tree_rss_sampled_bytes"]})
        print(key, outcome["status"], flush=True)
pd.DataFrame(rows).to_csv(reports / "reference-preparation.csv", index=False)
assert len(rows) == 24 and all(row["status"] == "ok" for row in rows), "Reference failure recorded; no implementation release"
hashes = {}
for path in sorted(references.rglob("*")):
    if path.is_file():
        hashes[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
manifest = {"status": "24_COMMON_SOURCES_PREPARED_NO_COMPARISON", "reference_count": 24, "comparative_compilations_executed": False, "sha256": hashes}
(reports / "reference-freeze.json").write_text(json.dumps(manifest, indent=2))
print("All24 shared sources verified and hashed; comparison not executed.")
