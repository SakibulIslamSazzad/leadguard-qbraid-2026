"""Operational label gate, invoked only with a persisted explicit ID request."""
import hashlib
import json
import sys
from pathlib import Path

import pandas as pd

root = Path(sys.argv[1]).resolve()
request_path = Path(sys.argv[2]).resolve()
request = json.loads(request_path.read_text())
seed = int(request["seed"])
frame = pd.read_csv(root / f"seed-{seed}-structures.csv")
vault = pd.read_csv(root / f"seed-{seed}-labels-QUARANTINE.csv")
assert vault.candidate_id.is_unique
assert set(vault.candidate_id) == set(frame.candidate_id)
merged = frame[["candidate_id", "partition"]].merge(vault, on="candidate_id", suffixes=("", "_vault"), validate="one_to_one")
assert (merged.partition == merged.partition_vault).all()
ids = request["candidate_ids"]
assert len(ids) == len(set(ids))
allowed = ["initial_train", "calibration"] if request["role"] == "initial" else ["pool"]
assert request["role"] in ["initial", "acquisition"]
if request["role"] == "acquisition":
    assert len(ids) == 32 and request["batch"] in [1, 2]
selected = merged.set_index("candidate_id").loc[ids]
assert selected.partition.isin(allowed).all(), "Test or disallowed label request rejected"
assert selected.label.isin([0, 1]).all()
print(json.dumps({"request_sha256": hashlib.sha256(request_path.read_bytes()).hexdigest(), "labels": dict(zip(ids, selected.label.astype(int)))}))
