import hashlib
import json
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

root = Path(__file__).resolve().parent
folder = root / "results/zx-pilot-v1"
protocol = json.loads((folder / "protocol-freeze.json").read_text())
validation = json.loads((folder / "implementation-validation.json").read_text())
references = json.loads((folder / "reference-freeze.json").read_text())
assert validation["status"] == "passed" and validation["synthetic_only"]
assert references["reference_count"] == 24
for line in (root / "zx-pilot-requirements-lock.txt").read_text().splitlines():
    if "==" in line:
        package, expected = line.split("==", 1)
        assert version(package) == expected, package
names = set()
for manifest, field in [(protocol, "input_sha256"), (protocol, "output_sha256"), (validation, "script_sha256"), (references, "sha256")]:
    for name, expected in manifest[field].items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
        names.add(name)
names.update(["zx-pilot-requirements-lock.txt", "ZX_PILOT_IMPLEMENTATION.md", "results/zx-pilot-v1/protocol-freeze.json", "results/zx-pilot-v1/implementation-validation.json", "results/zx-pilot-v1/reference-freeze.json", "results/zx-pilot-v1/reference-preparation.csv"])
hashes = {}
for name in sorted(names):
    hashes[name] = hashlib.sha256((root / name).read_bytes()).hexdigest()
manifest = {"utc": datetime.now(timezone.utc).isoformat(), "status": "ZX_IMPLEMENTATION_AND24_SOURCES_FROZEN_BEFORE_COMPARISON", "selected_molecule_comparisons_executed": False, "labels_or_predictions_read": False, "synthetic_compiler_validation_completed": True, "sha256": hashes}
path = folder / "implementation-freeze.json"
if path.exists():
    assert json.loads(path.read_text())["sha256"] == hashes, "Frozen files changed; explicit amendment required"
else:
    assert not (root / "data/zx-pilot-v1/benchmark").exists()
    path.write_text(json.dumps(manifest, indent=2))
print(json.dumps({"status": manifest["status"], "frozen_files": len(hashes)}, indent=2))
