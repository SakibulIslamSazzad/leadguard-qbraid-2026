import ast
import hashlib
import json
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

root = Path(__file__).resolve().parent
folder = root / "results/zx-followup-v2"
local = root / "data/zx-followup-v2"
folder.mkdir(exist_ok=True)
local.mkdir(exist_ok=True)
names = ["zx_followup_v2_protocol.json", "investigate_zx_v2.py", "validate_zx_importer_v2.py", "freeze_zx_followup_v2.py", "zx_exact_import_proposal.py", "zx_verify_matrix.py", "zx-pilot-requirements-lock.txt", "results/zx-pilot-v1/implementation-freeze.json", "results/zx-pilot-v1/benchmark-output-manifest.json", "results/zx-pilot-v1/compilation-records.csv", "data/zx-pilot-v1/benchmark-artifact-manifest.json"]
for line in (root / "zx-pilot-requirements-lock.txt").read_text().splitlines():
    if "==" in line:
        package, expected = line.split("==", 1)
        assert version(package) == expected, package
hashes = {}
for name in names:
    hashes[name] = hashlib.sha256((root / name).read_bytes()).hexdigest()
original = json.loads((root / "results/zx-pilot-v1/implementation-freeze.json").read_text())
raw = json.loads((root / "data/zx-pilot-v1/benchmark-artifact-manifest.json").read_text())
for manifest in [original["sha256"], raw]:
    for name, expected in manifest.items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
        hashes[name] = expected
for name in ["investigate_zx_v2.py", "validate_zx_importer_v2.py", "freeze_zx_followup_v2.py"]:
    tree = ast.parse((root / name).read_text())
    assert not any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)) for node in ast.walk(tree))
manifest = {"utc": datetime.now(timezone.utc).isoformat(), "status": "POST_V1_DIAGNOSTIC_SPECIFICATION_FROZEN_BEFORE_FOLLOWUP", "prior_outcomes_inspected": True, "resource_benchmark_authorized": False, "tolerances_unchanged": True, "sha256": hashes}
path = folder / "diagnostic-freeze.json"
if path.exists():
    assert json.loads(path.read_text())["sha256"] == hashes
else:
    path.write_text(json.dumps(manifest, indent=2))
print(json.dumps({"status": manifest["status"], "hashed_files": len(hashes)}, indent=2))
