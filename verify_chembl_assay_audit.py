import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

root = Path(__file__).resolve().parent
config = json.loads((root / "assay_audit_protocol.json").read_text())
local = root / config["local_directory"]
raw = root / config["raw_directory"]
results = root / config["results_directory"]
freeze = json.loads((results / "audit-freeze.json").read_text())
complete = json.loads((results / "audit-complete.json").read_text())
manifest = json.loads((raw / "download-manifest.json").read_text())
checks = 0
for section in [freeze["input_sha256"], complete["output_sha256"]]:
    for name, expected in section.items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
        checks += 1
for item in manifest["files"]:
    assert hashlib.sha256((raw / item["file"]).read_bytes()).hexdigest() == item["sha256"]
    checks += 1
report = json.loads((results / "assay-audit.json").read_text())
measurements = pd.read_csv(local / "measurement-audit.csv")
parents = pd.read_csv(local / "candidate-parents.csv").fillna({"scaffold": ""})
structures = pd.read_csv(local / "candidate-structures.csv")
labels = pd.read_csv(local / "quarantine/candidate-labels.csv")
assert len(measurements) == report["quality_core_records"]
assert sum(report["record_exclusions"].values()) == report["activity_records"]
assert sum(report["structure_record_exclusions"].values()) == len(measurements)
assert measurements.activity_id.is_unique and parents.parent.is_unique and parents.base_parent.is_unique
assert parents.parent.ne("").all() and parents.base_parent.ne("").all()
assert np.array_equal(structures.candidate_id, labels.candidate_id)
assert "label" not in structures and "exact_pIC50_summary" not in structures
assert parents.label.isin([0, 1]).all()
assert measurements.confidence_score.eq(9).all() and measurements.relationship_type.eq("D").all()
assert measurements.method_tier.eq("explicit_patch_candidate").all()
retained = measurements.loc[measurements.structure_reason == "eligible_parent_record"]
assert retained.normalization_status.eq("Completed").all() and not retained.parent_seen.any()
assert not parents.parent.isin(set(measurements.loc[measurements.parent_seen, "parent"])).any()
assert retained.groupby("parent").definite_label.nunique().eq(1).all()
for relation, block in retained.groupby("normalized_relation"):
    if relation == "=":
        assert np.array_equal(block.value_nM.le(10000).astype(int), block.definite_label.astype(int))
    elif relation in ["<", "<="]:
        assert block.value_nM.le(10000).all() and block.definite_label.eq(1).all()
    elif relation == ">":
        assert block.value_nM.ge(10000).all() and block.definite_label.eq(0).all()
    elif relation == ">=":
        assert block.value_nM.gt(10000).all() and block.definite_label.eq(0).all()
    else:
        raise AssertionError("Unresolved relation entered candidate cohort")
assert parents.loc[parents.exact_measurements.eq(0), "exact_pIC50_summary"].isna().all()
assays = pd.read_csv(local / "assay-registry.csv").set_index("assay_chembl_id")
core_counts = retained.groupby("assay_chembl_id").size().sort_values(ascending=False)
sample = []
for identifier, count in core_counts.head(12).items():
    row = assays.loc[identifier]
    sample.append({"assay": identifier, "retained_measurements": int(count), "document": row.document_chembl_id, "description": row.description, "assay_type": row.assay_type})
(local / "retained-assay-review-sample.json").write_text(json.dumps(sample, indent=2), encoding="utf-8")
retained.groupby(["normalized_relation", "definite_label"]).size().reset_index(name="measurements").to_csv(results / "retained-relations.csv", index=False)
all_records = []
for path in sorted(raw.glob("activity-*.json")):
    all_records.extend(json.loads(path.read_text())["activities"])
raw_frame = pd.DataFrame(all_records)
metadata = {"assay_type_counts": raw_frame.assay_type.fillna("missing").value_counts().to_dict(), "standard_unit_counts": raw_frame.standard_units.fillna("missing").value_counts().to_dict(), "relation_counts": raw_frame.standard_relation.fillna("missing").value_counts().to_dict(), "data_validity_counts": raw_frame.data_validity_comment.fillna("unflagged").value_counts().to_dict(), "source_id_counts": raw_frame.src_id.value_counts().to_dict(), "missing_smiles_core_records": int(measurements.canonical_smiles.isna().sum()), "missing_document_core_records": int(measurements.document_chembl_id.isna().sum()), "retained_aggregate_source_measurements": int(parents.source_measurements.sum()), "censored_only_parents": int(parents.exact_measurements.eq(0).sum()), "retained_assay_review_sample": str(local.relative_to(root) / "retained-assay-review-sample.json"), "review_scope": "Largest twelve retained assays by record count; descriptions to inspect, not independent verification of every original paper"}
(results / "source-metadata-audit.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
verification = {"passed": True, "hash_checks": checks, "raw_pages_and_metadata": len(manifest["files"]), "retained_parent_rows": len(parents), "feature_label_alignment": True, "unique_parent_and_base_parent": True, "definite_censoring_only": True, "source_and_structure_exclusion_counts_reconcile": True, "no_model_predictions": True, "final_holdout_released": False}
(results / "verification.json").write_text(json.dumps(verification, indent=2), encoding="utf-8")
print(json.dumps(verification, indent=2))
for item in sample:
    print(json.dumps(item))
