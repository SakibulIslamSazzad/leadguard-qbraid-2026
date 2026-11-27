import hashlib
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from rdkit import Chem, rdBase
from rdkit.Chem.MolStandardize import rdMolStandardize
from rdkit.Chem.Scaffolds import MurckoScaffold

root = Path(__file__).resolve().parent
config = json.loads((root / "assay_audit_protocol.json").read_text())
local = root / config["local_directory"]
local.mkdir(parents=True, exist_ok=True)
raw = root / config["raw_directory"]
results = root / config["results_directory"]
results.mkdir(parents=True, exist_ok=True)
assert not (results / "audit-complete.json").exists(), "Preserve the completed source audit"
manifest = json.loads((raw / "download-manifest.json").read_text())
for item in manifest["files"]:
    assert hashlib.sha256((raw / item["file"]).read_bytes()).hexdigest() == item["sha256"]
tracked = ["assay_audit_protocol.json", "fetch_chembl_assay_audit.py", "audit_chembl_assays.py", "requirements-lock.txt", "data/herg/train_val.csv", "data/herg/test.csv", "data/external-validation/raw/validation_set.csv", "data/assay-audit-chembl37/raw/download-manifest.json"]
hashes = {}
for name in tracked:
    hashes[name] = hashlib.sha256((root / name).read_bytes()).hexdigest()
hashes[config["normalization_cache"]] = hashlib.sha256((root / config["normalization_cache"]).read_bytes()).hexdigest()
(results / "audit-freeze.json").write_text(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), "status": "before label/structure feasibility analysis; no model inference", "input_sha256": hashes, "rdkit": rdBase.rdkitVersion}, indent=2), encoding="utf-8")
started = time.perf_counter()
activity_records = []
assay_records = []
for path in sorted(raw.glob("activity-*.json")):
    activity_records.extend(json.loads(path.read_text())["activities"])
for path in sorted(raw.glob("assay-*.json")):
    assay_records.extend(json.loads(path.read_text())["assays"])
activities = pd.DataFrame(activity_records)
assays = pd.DataFrame(assay_records)
assert activities.activity_id.is_unique and assays.assay_chembl_id.is_unique
assert set(activities.assay_chembl_id) <= set(assays.assay_chembl_id)
assert activities.target_chembl_id.eq("CHEMBL240").all()
assert activities.target_organism.eq("Homo sapiens").all()

# Classify methods from curator descriptions, without looking at potency values.
description = assays.description.fillna("").str.lower()
core = description.str.contains(config["core_method_regex"], regex=True)
inhibition = description.str.contains(config["inhibition_regex"], regex=True)
review = description.str.contains(config["review_method_regex"], regex=True)
incompatible = description.str.contains(config["incompatible_method_regex"], regex=True)
activator = description.str.contains(config["activator_regex"], regex=True)
assays["method_tier"] = "unspecified_method"
assays.loc[review, "method_tier"] = "electrophysiology_review"
assays.loc[core, "method_tier"] = "explicit_patch_candidate"
assays.loc[core & ~inhibition, "method_tier"] = "platform_without_inhibition_review"
assays.loc[incompatible, "method_tier"] = "incompatible_or_mixed_method"
assays.loc[activator, "method_tier"] = "activation_not_inhibition"
assays["variant_in_description"] = description.str.contains("mutant|mutation|mutated|variant", regex=True)
assays["temperature_reported"] = description.str.contains(r"room temp|physiological temp|\d+\s*(?:degrees?|deg|°)\s*c|\d+\s*celsius", regex=True)
assays["voltage_reported"] = description.str.contains(r"\bmv\b", regex=True)
assays["exposure_reported"] = description.str.contains(r"\b\d+\s*(?:min|minutes?|seconds?|sec)\b", regex=True)
assays.to_csv(local / "assay-registry.csv", index=False)
meta_columns = ["assay_chembl_id", "confidence_score", "relationship_type", "assay_organism", "assay_cell_type", "variant_sequence", "method_tier", "variant_in_description", "temperature_reported", "voltage_reported", "exposure_reported"]
frame = activities.merge(assays[meta_columns], on="assay_chembl_id", how="left", validate="many_to_one")
frame["value_nM"] = pd.to_numeric(frame.standard_value, errors="coerce") * frame.standard_units.map(config["unit_factors_to_nM"])
frame["normalized_relation"] = frame.standard_relation.fillna("").str.strip().replace({"≤": "<=", "≥": ">="})
frame["definite_label"] = np.nan
exact = frame.normalized_relation.eq("=") & frame.value_nM.notna()
frame.loc[exact, "definite_label"] = frame.loc[exact, "value_nM"].le(10000).astype(int)
positive_bound = frame.normalized_relation.isin(["<", "<="]) & frame.value_nM.le(10000)
negative_bound = (frame.normalized_relation.eq(">") & frame.value_nM.ge(10000)) | (frame.normalized_relation.eq(">=") & frame.value_nM.gt(10000))
frame.loc[positive_bound, "definite_label"] = 1
frame.loc[negative_bound, "definite_label"] = 0
frame["exact_measurement"] = exact
frame["stage_reason"] = "eligible_measurement"
checks = [
    (frame.method_tier.ne("explicit_patch_candidate"), "not_explicit_patch_candidate"),
    (frame.confidence_score.ne(9) | frame.relationship_type.ne("D"), "not_confident_direct_target"),
    (frame.assay_variant_mutation.notna() | frame.variant_sequence.notna() | frame.variant_in_description, "variant_or_mutation"),
    (frame.src_id.ne(1), "not_literature_source"),
    (frame.standard_flag.ne(1), "nonstandard_record"),
    (frame.data_validity_comment.notna() & frame.data_validity_comment.ne("Manually validated"), "flagged_data_validity"),
    (frame.potential_duplicate.fillna(0).ne(0), "flagged_potential_duplicate"),
    (~np.isfinite(frame.value_nM) | frame.value_nM.le(0), "invalid_or_nonmolar_value"),
    (frame.definite_label.isna(), "unresolved_relation_or_bound")
]
for invalid, reason in checks:
    frame.loc[frame.stage_reason.eq("eligible_measurement") & invalid, "stage_reason"] = reason
frame.groupby(["method_tier", "assay_type"], dropna=False).size().reset_index(name="activity_records").to_csv(results / "method-counts.csv", index=False)
frame.stage_reason.value_counts().rename_axis("reason").reset_index(name="records").to_csv(results / "record-exclusions.csv", index=False)
quality = frame.loc[frame.stage_reason.eq("eligible_measurement")].copy()
assert len(quality) > 0, "No explicit patch measurements passed; do not broaden criteria silently"
quality.definite_label = quality.definite_label.astype(int)
print("Quality-eligible explicit-patch measurements:", len(quality), "in", quality.assay_chembl_id.nunique(), "assays", flush=True)

# Seen outcomes are not read. All source molecules, even previously excluded rows, count as seen.
seen_values = []
for name in ["train_val", "test"]:
    seen_values.extend(pd.read_csv(root / ("data/herg/" + name + ".csv"), usecols=["Drug"]).Drug.tolist())
seen_values.extend(pd.read_csv(root / "data/external-validation/raw/validation_set.csv", usecols=["smiles"]).smiles.tolist())
assert len(seen_values) == 1494
uncharger = rdMolStandardize.Uncharger()
enumerator = rdMolStandardize.TautomerEnumerator()
enumerator.SetMaxTransforms(500)
structures = list(dict.fromkeys(seen_values + quality.canonical_smiles.dropna().tolist()))
normalized = []
cached = pd.read_csv(root / config["normalization_cache"], keep_default_na=False).set_index("smiles")
for index, smiles in enumerate(structures):
    if smiles in cached.index:
        result = cached.loc[smiles].to_dict()
        result["smiles"] = smiles
        normalized.append(result)
        continue
    result = {"smiles": smiles, "canonical": "", "base_parent": "", "parent": "", "scaffold": "", "normalization_status": "invalid_structure"}
    molecule = Chem.MolFromSmiles(str(smiles))
    if molecule is not None:
        try:
            result["canonical"] = Chem.MolToSmiles(molecule)
            parent = uncharger.uncharge(rdMolStandardize.FragmentParent(molecule))
            Chem.RemoveStereochemistry(parent)
            result["base_parent"] = Chem.MolToSmiles(parent, isomericSmiles=False)
            tautomers = enumerator.Enumerate(parent)
            result["normalization_status"] = str(tautomers.status)
            parent = enumerator.PickCanonical(tautomers)
            result["parent"] = Chem.MolToSmiles(parent, isomericSmiles=False)
            result["scaffold"] = MurckoScaffold.MurckoScaffoldSmiles(mol=parent, includeChirality=False)
        except (RuntimeError, ValueError):
            result["normalization_status"] = "standardization_error"
    normalized.append(result)
    if (index + 1) % 250 == 0:
        print(index + 1, "/", len(structures), "unique supplied structures normalized", flush=True)
normal = pd.DataFrame(normalized)
normal.to_csv(local / "normalization-registry.csv", index=False)
seen = normal.set_index("smiles").loc[seen_values]
assert seen.canonical.ne("").all()
seen_base = set(seen.base_parent) - {""}
seen_parent = set(seen.parent) - {""}
seen_scaffold = set(seen.scaffold)
quality = quality.merge(normal, left_on="canonical_smiles", right_on="smiles", how="left", validate="many_to_one")
quality["parent_seen"] = quality.base_parent.isin(seen_base) | quality.parent.isin(seen_parent)
quality["shared_old_scaffold"] = quality.scaffold.isin(seen_scaffold) | quality.scaffold.eq("")
valid = quality.normalization_status.eq("Completed")
label_counts = quality.loc[valid].groupby("parent").definite_label.nunique()
conflict_parents = set(label_counts[label_counts > 1].index)
quality["structure_reason"] = "eligible_parent_record"
quality.loc[~valid, "structure_reason"] = "normalization_incomplete_or_invalid"
quality.loc[valid & quality.parent.isin(conflict_parents), "structure_reason"] = "conflicting_parent_labels"
quality.loc[valid & quality.structure_reason.eq("eligible_parent_record") & quality.parent_seen, "structure_reason"] = "previously_seen_parent"
quality.to_csv(local / "measurement-audit.csv", index=False)
retained = quality.loc[quality.structure_reason.eq("eligible_parent_record")].copy()
parents = []
for parent, group in retained.groupby("parent", sort=True):
    exact_rows = group.loc[group.exact_measurement]
    if len(exact_rows):
        per_assay = exact_rows.assign(log_nM=np.log10(exact_rows.value_nM)).groupby("assay_chembl_id").log_nM.median()
        pic50 = float(9 - per_assay.median())
    else:
        pic50 = None
    parents.append({"candidate_id": "chembl37:" + hashlib.sha256(parent.encode()).hexdigest()[:20], "parent": parent, "base_parent": group.base_parent.iloc[0], "smiles": group.canonical_smiles.iloc[0], "scaffold": group.scaffold.iloc[0], "label": int(group.definite_label.iloc[0]), "exact_pIC50_summary": pic50, "source_measurements": len(group), "exact_measurements": int(group.exact_measurement.sum()), "assay_ids": "|".join(sorted(group.assay_chembl_id.unique())), "document_ids": "|".join(sorted(group.document_chembl_id.dropna().unique())), "years": "|".join(str(int(year)) for year in sorted(group.document_year.dropna().unique())), "shared_old_scaffold": bool(group.shared_old_scaffold.any())})
parent_frame = pd.DataFrame(parents)
assert len(parent_frame) > 0 and parent_frame.candidate_id.is_unique and parent_frame.parent.is_unique
# Also reject duplicate pre-tautomer parents to avoid treating alternate enumeration outcomes as independent.
base_conflicts = parent_frame.groupby("base_parent").label.nunique()
bad_base = set(base_conflicts[base_conflicts > 1].index)
base_removed = int(parent_frame.base_parent.isin(bad_base).sum())
parent_frame = parent_frame.loc[~parent_frame.base_parent.isin(bad_base)].drop_duplicates("base_parent", keep="first").reset_index(drop=True)
assert not parent_frame.base_parent.isin(seen_base).any() and not parent_frame.parent.isin(seen_parent).any()
parent_frame.to_csv(local / "candidate-parents.csv", index=False)
(local / "quarantine").mkdir(exist_ok=True)
parent_frame[["candidate_id", "label", "exact_pIC50_summary"]].to_csv(local / "quarantine/candidate-labels.csv", index=False)
parent_frame.drop(columns=["label", "exact_pIC50_summary"]).to_csv(local / "candidate-structures.csv", index=False)

# Joint graph grouping reveals whether document and scaffold independence are jointly achievable.
feasibility = []
for cohort, cohort_frame in [("unseen_parent", parent_frame), ("unseen_parent_and_old_scaffold", parent_frame.loc[~parent_frame.shared_old_scaffold])]:
    cohort_frame = cohort_frame.reset_index(drop=True)
    for mode in ["scaffold", "joint_scaffold_document"]:
        count = len(cohort_frame)
        leaders = list(range(count))
        sizes = [1] * count
        tokens = {}
        for index, row in enumerate(cohort_frame.itertuples()):
            group_tokens = ["scaffold:" + row.scaffold]
            if mode == "joint_scaffold_document":
                group_tokens.extend("document:" + value for value in row.document_ids.split("|") if value)
            for token in group_tokens:
                if token not in tokens:
                    tokens[token] = index
                first, second = index, tokens[token]
                while leaders[first] != first:
                    leaders[first] = leaders[leaders[first]]
                    first = leaders[first]
                while leaders[second] != second:
                    leaders[second] = leaders[leaders[second]]
                    second = leaders[second]
                if first != second:
                    if sizes[first] < sizes[second]:
                        first, second = second, first
                    leaders[second] = first
                    sizes[first] += sizes[second]
        components = []
        for index in range(count):
            leader = index
            while leaders[leader] != leader:
                leader = leaders[leader]
            components.append(leader)
        cohort_frame["component"] = components
        names = cohort_frame.groupby("component").candidate_id.min().to_dict()
        held = {}
        for component, name in names.items():
            digest = hashlib.sha256(("LeadGuard-assay-audit-2026|" + mode + "|" + name).encode()).hexdigest()
            held[component] = int(digest[:16], 16) / 2 ** 64 < 0.2
        cohort_frame["feasibility_held_out"] = cohort_frame.component.map(held)
        test = cohort_frame.loc[cohort_frame.feasibility_held_out]
        rest = cohort_frame.loc[~cohort_frame.feasibility_held_out]
        assert not set(test.scaffold) & set(rest.scaffold)
        if mode == "joint_scaffold_document":
            test_docs = set("|".join(test.document_ids).split("|")) - {""}
            rest_docs = set("|".join(rest.document_ids).split("|")) - {""}
            assert not test_docs & rest_docs
        test_counts = test.label.value_counts()
        rest_counts = rest.label.value_counts()
        passed = len(test) >= 100 and min(test_counts.get(0, 0), test_counts.get(1, 0)) >= 20 and len(rest) >= 160 and min(rest_counts.get(0, 0), rest_counts.get(1, 0)) >= 32
        feasibility.append({"cohort": cohort, "grouping": mode, "parents": count, "components": len(names), "largest_component": int(cohort_frame.component.value_counts().max()) if count else 0, "probe_test": len(test), "probe_test_positive": int(test_counts.get(1, 0)), "probe_test_negative": int(test_counts.get(0, 0)), "remaining": len(rest), "remaining_positive": int(rest_counts.get(1, 0)), "remaining_negative": int(rest_counts.get(0, 0)), "descriptive_feasibility_gate_passed": bool(passed)})
        cohort_frame[["candidate_id", "component", "feasibility_held_out"]].to_csv(local / (cohort + "_" + mode + "_feasibility.csv"), index=False)
pd.DataFrame(feasibility).to_csv(results / "split-feasibility.csv", index=False)

retained_assays = assays.loc[assays.assay_chembl_id.isin(retained.assay_chembl_id)]
cohorts = {}
for name, selected in [("unseen_parent", parent_frame), ("unseen_parent_and_old_scaffold", parent_frame.loc[~parent_frame.shared_old_scaffold])]:
    counts = selected.label.value_counts()
    cohorts[name] = {"parents": len(selected), "positive": int(counts.get(1, 0)), "negative": int(counts.get(0, 0)), "scaffolds": int(selected.scaffold.nunique()), "exact_potency_summary": int(selected.exact_pIC50_summary.notna().sum())}
report = {"status": "assay_compatibility_feasibility_audited_no_models", "release": manifest["release"], "activity_records": len(activities), "target_assays": len(assays), "quality_core_records": len(quality), "quality_core_assays": int(quality.assay_chembl_id.nunique()), "quality_core_documents": int(quality.document_chembl_id.nunique()), "record_exclusions": frame.stage_reason.value_counts().to_dict(), "structure_record_exclusions": quality.structure_reason.value_counts().to_dict(), "conflicting_normalized_parent_groups": len(conflict_parents), "conflicting_base_parent_removals": base_removed, "previously_seen_source_rows": 1494, "seen_normalization_status": seen.normalization_status.value_counts().to_dict(), "candidate_normalization_status": quality.normalization_status.value_counts().to_dict(), "cohorts": cohorts, "retained_assay_conditions": {"assays": len(retained_assays), "temperature_described": int(retained_assays.temperature_reported.sum()), "voltage_described": int(retained_assays.voltage_reported.sum()), "exposure_described": int(retained_assays.exposure_reported.sum()), "cell_type_metadata": int(retained_assays.assay_cell_type.notna().sum())}, "retained_source_years": {"minimum": int(retained.document_year.min()), "maximum": int(retained.document_year.max()), "missing_records": int(retained.document_year.isna().sum())}, "feasibility": feasibility, "limitations": [config["limitations"], "Seen incomplete tautomer enumeration limits exhaustive equivalence exclusion.", "Aggregate labels are inspected for curation and feasibility; no final sealed test is assigned in this audit.", "Scaffold/document component probes use one fixed hash assignment, not label-aware rerolls.", "Minimum-count gates are not power analysis or calibration guarantees.", "Description-based condition flags are lower-bound metadata counts; missing does not mean absent experimentally."], "license": manifest["license"], "license_url": manifest["license_url"], "original_outcomes_read": False, "model_predictions_computed": False, "seconds": time.perf_counter() - started}
(results / "assay-audit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
outputs = {}
for name in ["assay-registry.csv", "normalization-registry.csv", "measurement-audit.csv", "candidate-parents.csv", "candidate-structures.csv", "quarantine/candidate-labels.csv"]:
    outputs[local.relative_to(root).as_posix() + "/" + name] = hashlib.sha256((local / name).read_bytes()).hexdigest()
for path in sorted(results.iterdir()):
    if path.is_file() and path.name != "audit-complete.json":
        outputs[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
(results / "audit-complete.json").write_text(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), "output_sha256": outputs, "model_predictions_computed": False, "final_holdout_released": False}, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
