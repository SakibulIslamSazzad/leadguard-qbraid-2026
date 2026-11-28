"""Verify validation evidence and freeze code without running study fits."""
import hashlib
import json
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

root = Path(__file__).resolve().parent
folder = root / "results/active-learning-v1"
specification = json.loads((folder / "protocol-freeze.json").read_text())
membership = json.loads((root / "results/study-partitions-v1/freeze-manifest.json").read_text())
validation = json.loads((folder / "implementation-validation.json").read_text())
assert validation["status"] == "passed" and validation["synthetic_only"] is True
for line in (root / "requirements-lock.txt").read_text().splitlines():
    if "==" in line:
        package, expected_version = line.split("==", 1)
        assert version(package) == expected_version, "Installed version differs from lock: " + package
for manifest, field in [(specification, "sha256"), (membership, "sha256"), (validation, "script_sha256")]:
    for name, expected in manifest[field].items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
fixture = root / validation["fixture"]
assert hashlib.sha256((fixture / "run/predictions-freeze.json").read_bytes()).hexdigest() == validation["fixture_prediction_manifest_sha256"]
names = set(specification["sha256"]) | set(membership["sha256"]) | set(validation["script_sha256"])
names.update(["results/active-learning-v1/protocol-freeze.json", "results/active-learning-v1/implementation-validation.json", "ACTIVE_LEARNING_IMPLEMENTATION.md"])
hashes = {}
for name in sorted(names):
    hashes[name] = hashlib.sha256((root / name).read_bytes()).hexdigest()
manifest = {"utc": datetime.now(timezone.utc).isoformat(), "status": "IMPLEMENTATION_FROZEN_BEFORE_STUDY_FITTING", "style": "Top-to-bottom scripts; no custom functions, classes or lambdas", "validation": "synthetic only; one seed, all nine arms/full grids/three checkpoints, reduced RF trees and bootstrap replicates", "study_models_fitted": False, "study_predictions_generated": False, "study_test_scored": False, "sha256": hashes}
path = folder / "implementation-freeze.json"
if path.exists():
    previous = json.loads(path.read_text())
    assert previous["sha256"] == hashes, "Changed frozen implementation: explicit amendment required"
else:
    assert not (root / "data/active-learning-v1/run").exists(), "Study execution already started"
    path.write_text(json.dumps(manifest, indent=2))
print(json.dumps({"status": manifest["status"], "hashed_files": len(hashes), "study_models_fitted": False}, indent=2))
