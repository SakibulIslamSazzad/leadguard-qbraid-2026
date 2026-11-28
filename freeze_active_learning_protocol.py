import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

root = Path(__file__).resolve().parent
output = root / "results/active-learning-v1"
output.mkdir(exist_ok=True)
protocol = json.loads((root / "active_learning_protocol.json").read_text())
admission = json.loads((root / "assay_admission_rules.json").read_text())
membership = json.loads((root / "results/study-partitions-v1/freeze-manifest.json").read_text())
assert admission["decision"] == "ADMIT_FOR_EXPLORATORY_POOLED_PATCH_CLAMP_REPLAY"
assert not admission["confirmatory_condition_harmonized_release"]
for name, expected in membership["sha256"].items():
    assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
assert protocol["data"]["total_label_budgets"] == [96, 128, 160]
assert protocol["data"]["training_sizes"] == [64, 96, 128]
assert np.array_equal(np.array(protocol["data"]["training_sizes"]) + 32, [96, 128, 160])
assert len(protocol["arms"]) == 9
arm_ids = [arm["id"] for arm in protocol["arms"]]
assert len(set(arm_ids)) == 9
assert len(protocol["evaluation"]["primary_comparators"]) == 5
assert set(protocol["evaluation"]["primary_comparators"]).issubset(arm_ids)
assert protocol["models"]["quantum_mix"]["alpha"] == protocol["models"]["diffusion_mix"]["alpha"]
assert 0 in protocol["models"]["quantum_mix"]["alpha"]
test_ids = None
calibration_ids = None
for seed in protocol["data"]["seeds"]:
    frame = pd.read_csv(root / f"data/study-partitions-v1/seed-{seed}-structures.csv", keep_default_na=False)
    assert len(frame) == 3593 and frame.candidate_id.is_unique
    assert frame.partition.value_counts().to_dict() == {"pool": 2817, "test": 680, "initial_train": 64, "calibration": 32}
    assert frame.groupby("component").partition.nunique().max() == 1
    assert frame.groupby("scaffold").partition.nunique().max() == 1
    docs = frame[["document_ids", "partition"]].copy()
    docs["document_ids"] = docs.document_ids.str.split("|")
    assert docs.explode("document_ids").groupby("document_ids").partition.nunique().max() == 1
    current_test = set(frame.loc[frame.partition == "test", "candidate_id"])
    current_calibration = set(frame.loc[frame.partition == "calibration", "candidate_id"])
    if test_ids is not None:
        assert test_ids == current_test and calibration_ids == current_calibration
    test_ids = current_test
    calibration_ids = current_calibration
    assert frame.loc[frame.partition == "test", "component"].nunique() == 162

# Synthetic checks only: no current-cohort model fit or performance evaluation.
ap = np.array([0.2, 0.4, 0.8])
assert np.isclose(np.trapezoid(ap, [96, 128, 160]) / 64, (ap[0] + 2 * ap[1] + ap[2]) / 4)
assert average_precision_score([0, 1, 0, 1], [0.1, 0.9, 0.2, 0.8]) == 1
assert np.isclose(average_precision_score([0, 1, 0, 1], [0.5] * 4), 0.5)
assert 9 * 5 * 3 * 680 == 91800
names = ["assay_admission_rules.json", "active_learning_protocol.json", "ACTIVE_LEARNING_PROTOCOL.md", "freeze_active_learning_protocol.py", "requirements-lock.txt", "walk_validation_protocol.json", "build_walk_features.py", "assay_audit_protocol.json", "results/study-partitions-v1/freeze-manifest.json", "results/study-partitions-v1/assay-methods-review.json", "results/study-partitions-v1/partition-counts.csv"]
hashes = {}
for name in names:
    hashes[name] = hashlib.sha256((root / name).read_bytes()).hexdigest()
manifest = {"utc": datetime.now(timezone.utc).isoformat(), "status": protocol["status"], "study_date": "2026-11-27", "externally_preregistered": False, "current_cohort_models_fitted": False, "current_cohort_predictions_generated": False, "test_labels_read_for_metrics": False, "implementation_freeze_required": True, "checks": ["all prior membership hashes unchanged", "3593 parents and fixed partition sizes across five seeds", "shared test/calibration IDs", "component/scaffold/document separation", "96/128/160 total label accounting", "nine unique arms", "five primary contrasts", "matched quantum/diffusion grids include alpha zero", "synthetic AP and normalized learning-curve area", "91800 required prediction rows"], "sha256": hashes}
path = output / "protocol-freeze.json"
if path.exists():
    previous = json.loads(path.read_text())
    assert previous["sha256"] == hashes, "Frozen specification changed: create an explicit versioned amendment"
else:
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"status": "verified", "checks": len(manifest["checks"]), "models_run": False, "manifest": str(path)}, indent=2))
