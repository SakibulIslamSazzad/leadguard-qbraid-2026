import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from rdkit import Chem, rdBase
from rdkit.Chem import Descriptors, rdMolDescriptors
from rdkit.Chem.MolStandardize import rdMolStandardize
from rdkit.Chem.Scaffolds import MurckoScaffold

root = Path(__file__).resolve().parent
local = root / "data/external-validation"
results = root / "results/external-validation"
results.mkdir(parents=True, exist_ok=True)
freeze_path = results / "preparation-freeze.json"
assert not freeze_path.exists(), "Preserve the existing preparation freeze; do not overwrite a holdout"
config = json.loads((root / "external_validation_protocol.json").read_text())

# Freeze development choices before reading any external labels.
choices = pd.read_csv(root / "results/feature-validation/validation-per-seed.csv")
choices = choices.loc[choices.model.isin(config["models"]["compare"]), ["regime", "budget", "seed", "model", "C", "train_rows"]]
assert len(choices) == 80 and not choices.duplicated(["regime", "budget", "seed", "model"]).any()
choices.to_csv(results / "frozen-model-choices.csv", index=False)
tracked = ["external_validation_protocol.json", "prepare_external_validation.py", "fetch_external_validation.py", "run_feature_validation.py", "feature_validation_protocol.json", "requirements-lock.txt", "results/feature-validation/classical-selection-freeze.json", "results/feature-validation/validation-per-seed.csv", "results/external-validation/frozen-model-choices.csv", "data/learning-curve-membership.csv", "data/herg/train_val.csv", "data/herg/test.csv"]
hashes = {}
for name in tracked:
    hashes[name] = hashlib.sha256((root / name).read_bytes()).hexdigest()
artifact_hashes = {}
for row in choices.itertuples():
    if "quantum" not in row.model:
        name = "data/feature-validation-models/" + row.regime + "_" + str(row.budget) + "_" + str(row.seed) + "_" + row.model + ".joblib"
        artifact_hashes[name] = hashlib.sha256((root / name).read_bytes()).hexdigest()
freeze = {"frozen_utc": datetime.now(timezone.utc).isoformat(), "stage": "before external label audit; no predictions", "input_sha256": hashes, "classical_artifact_sha256": artifact_hashes, "rdkit": rdBase.rdkitVersion}
(results / "protocol-and-model-freeze.json").write_text(json.dumps(freeze, indent=2), encoding="utf-8")

# Read only structures from all previously seen rows; original test labels stay unused.
seen_parts = []
for name in ["train_val", "test"]:
    part = pd.read_csv(root / ("data/herg/" + name + ".csv"), usecols=["Drug"])
    seen_parts.append(part.Drug)
seen_smiles = pd.concat(seen_parts, ignore_index=True)
assert len(seen_smiles) == 655
external = pd.read_csv(local / "raw/validation_set.csv")
assert len(external) == config["source"]["expected_rows"]
assert set(external.columns) == {"smiles", "activity", "source"}
download = json.loads((local / "raw/download-manifest.json").read_text())
for item in download["files"]:
    assert hashlib.sha256((local / "raw" / item["file"]).read_bytes()).hexdigest() == item["sha256"]

uncharger = rdMolStandardize.Uncharger()
tautomers = rdMolStandardize.TautomerEnumerator()
tautomers.SetMaxTransforms(500)
normalized = []
for origin, smiles_list in [("seen", seen_smiles), ("external", external.smiles)]:
    for index, smiles in enumerate(smiles_list):
        record = {"origin": origin, "source_row": index, "canonical": "", "parent": "", "base_parent": "", "scaffold": "", "valid": False, "tautomer_status": "invalid"}
        molecule = Chem.MolFromSmiles(str(smiles))
        if molecule is not None:
            record["canonical"] = Chem.MolToSmiles(molecule)
            parent = rdMolStandardize.FragmentParent(molecule)
            parent = uncharger.uncharge(parent)
            Chem.RemoveStereochemistry(parent)
            record["base_parent"] = Chem.MolToSmiles(parent, isomericSmiles=False)
            enumerated = tautomers.Enumerate(parent)
            record["tautomer_status"] = str(enumerated.status)
            parent = tautomers.PickCanonical(enumerated)
            record["parent"] = Chem.MolToSmiles(parent, isomericSmiles=False)
            record["scaffold"] = MurckoScaffold.MurckoScaffoldSmiles(mol=parent, includeChirality=False)
            record["valid"] = True
        normalized.append(record)
normal = pd.DataFrame(normalized)
seen = normal.loc[normal.origin == "seen"]
assert seen.valid.all()
audit = normal.loc[normal.origin == "external"].reset_index(drop=True)
audit["external_id"] = "ncats:" + audit.source_row.astype(str).str.zfill(4)
audit["label"] = external.activity
audit["valid_label"] = audit.label.isin([0, 1])
audit["exact_seen"] = audit.canonical.isin(set(seen.canonical)) & audit.valid
audit["parent_seen"] = audit.parent.isin(set(seen.parent)) & audit.valid
audit["parent_seen"] |= audit.base_parent.isin(set(seen.base_parent)) & audit.valid
audit["shared_scaffold"] = audit.scaffold.isin(set(seen.scaffold)) | audit.scaffold.eq("")
eligible = audit.valid & audit.valid_label
conflicts = audit.loc[eligible].groupby("parent").label.nunique()
conflict_parents = set(conflicts[conflicts > 1].index)
audit["reason"] = "eligible"
audit.loc[~audit.valid, "reason"] = "invalid_structure"
audit.loc[audit.valid & ~audit.valid_label, "reason"] = "invalid_label"
audit.loc[eligible & audit.tautomer_status.ne("Completed"), "reason"] = "incomplete_tautomer_enumeration"
audit.loc[eligible & audit.parent.isin(conflict_parents), "reason"] = "conflicting_external_parent_labels"
audit.loc[eligible & audit.reason.eq("eligible") & audit.parent_seen, "reason"] = "seen_parent"
retained = audit.reason.eq("eligible")
duplicate = audit.loc[retained].duplicated("parent", keep="first")
audit.loc[duplicate.index[duplicate], "reason"] = "duplicate_external_parent"
audit["secondary"] = audit.reason.eq("eligible")
audit["primary"] = audit.secondary & ~audit.shared_scaffold
assert not audit.loc[audit.secondary].parent.isin(set(seen.parent)).any()
assert not audit.loc[audit.primary].scaffold.isin(set(seen.scaffold)).any()
assert not audit.loc[audit.secondary].parent.duplicated().any()
assert not audit.loc[audit.primary].scaffold.eq("").any()
audit.to_csv(local / "overlap-audit.csv", index=False)

# Descriptor file has no labels; quarantined labels are joined only after future predictions freeze.
features = []
for row in audit.loc[audit.secondary].itertuples():
    molecule = Chem.MolFromSmiles(external.loc[row.source_row, "smiles"])
    features.append({"external_id": row.external_id, "smiles": external.loc[row.source_row, "smiles"], "primary": row.primary, "scaffold": row.scaffold, "MolWt": Descriptors.MolWt(molecule), "MolLogP": Descriptors.MolLogP(molecule), "TPSA": Descriptors.TPSA(molecule), "FormalCharge": Chem.GetFormalCharge(molecule), "NumHDonors": rdMolDescriptors.CalcNumHBD(molecule), "NumHAcceptors": rdMolDescriptors.CalcNumHBA(molecule), "NumRotatableBonds": rdMolDescriptors.CalcNumRotatableBonds(molecule), "NumAromaticRings": rdMolDescriptors.CalcNumAromaticRings(molecule)})
feature_frame = pd.DataFrame(features)
assert feature_frame[config["models"]["descriptor_order"]].notna().all().all()
feature_frame.to_csv(local / "features.csv", index=False)
(local / "quarantine").mkdir(exist_ok=True)
audit.loc[audit.secondary, ["external_id", "label"]].to_csv(local / "quarantine/labels.csv", index=False)
assert "label" not in feature_frame and len(feature_frame) == audit.secondary.sum()
cohorts = {}
for cohort in ["primary", "secondary"]:
    selected = audit.loc[audit[cohort]]
    counts = selected.label.value_counts()
    cohorts[cohort] = {"rows": len(selected), "positive": int(counts.get(1, 0)), "negative": int(counts.get(0, 0)), "scaffolds": int(selected.scaffold.nunique()), "exploratory_small_class": bool(min(counts.get(0, 0), counts.get(1, 0)) < 20)}
summary = {"status": "prepared_not_evaluated", "source": config["source"], "source_files": download["files"], "seen_rows": len(seen), "external_rows": len(audit), "exact_seen_rows": int(audit.exact_seen.sum()), "parent_seen_rows": int(audit.parent_seen.sum()), "seen_tautomer_status_counts": seen.tautomer_status.value_counts().to_dict(), "external_tautomer_status_counts": audit.tautomer_status.value_counts().to_dict(), "normalization_limit": "500 transforms / 1000 tautomers; external incomplete cases excluded. Seen incomplete cases remain in both base-parent and enumerated-parent exclusion sets; exhaustive tautomer equivalence is not guaranteed.", "external_conflicting_parent_groups": len(conflict_parents), "exclusions_sequential": audit.reason.value_counts().to_dict(), "cohorts": cohorts, "integrity_checks": {"parent_disjoint": True, "primary_scaffold_disjoint": True, "unique_retained_parents": True, "features_without_labels": True, "no_model_inference": True}, "endpoint_gate": "BLOCKED pending primary-methods threshold/curve-rule verification; preparation is complete, scoring is not released", "redistribution": "Raw data stays local; no explicit license file found in inspected source tree"}
(results / "preparation-audit.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
output_hashes = {}
for name in ["features.csv", "quarantine/labels.csv", "overlap-audit.csv", "raw/validation_set.csv", "raw/download-manifest.json"]:
    output_hashes["data/external-validation/" + name] = hashlib.sha256((local / name).read_bytes()).hexdigest()
for name in ["protocol-and-model-freeze.json", "frozen-model-choices.csv", "preparation-audit.json"]:
    output_hashes["results/external-validation/" + name] = hashlib.sha256((results / name).read_bytes()).hexdigest()
freeze_path.write_text(json.dumps({"completed_utc": datetime.now(timezone.utc).isoformat(), "output_sha256": output_hashes, "external_predictions_computed": False, "evaluation_released": False}, indent=2), encoding="utf-8")
print(json.dumps(summary, indent=2))
