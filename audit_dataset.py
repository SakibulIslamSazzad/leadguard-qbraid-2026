import hashlib
import json
import runpy
from pathlib import Path

import numpy as np
import pandas as pd
from rdkit import Chem, DataStructs
from rdkit.Chem import Descriptors, rdFingerprintGenerator
from rdkit.Chem.MolStandardize import rdMolStandardize
from rdkit.Chem.Scaffolds import MurckoScaffold

root = Path(__file__).resolve().parent
data = root / "data"
results = root / "results"
results.mkdir(exist_ok=True)
tables = []
for partition in ["train_val", "test"]:
    frame = pd.read_csv(data / "herg" / (partition + ".csv"))
    assert {"Drug", "Y"}.issubset(frame.columns)
    frame["partition"] = partition
    frame["row_id"] = partition + ":" + frame.index.astype(str)
    tables.append(frame)
frame = pd.concat(tables, ignore_index=True)
assert len(frame) > 0
assert frame.Y.notna().all() and set(frame.Y.unique()) == {0, 1}

generator = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
uncharger = rdMolStandardize.Uncharger()
records = []
fingerprints = []
for row in frame.itertuples():
    molecule = Chem.MolFromSmiles(str(row.Drug))
    record = {"row_id": row.row_id, "valid_smiles": molecule is not None}
    if molecule is not None:
        parent = rdMolStandardize.FragmentParent(molecule)
        neutral_parent = uncharger.uncharge(parent)
        record.update({
            "canonical_isomeric": Chem.MolToSmiles(molecule, isomericSmiles=True),
            "canonical_no_stereo": Chem.MolToSmiles(molecule, isomericSmiles=False),
            "neutral_parent": Chem.MolToSmiles(neutral_parent, isomericSmiles=False),
            "scaffold": MurckoScaffold.MurckoScaffoldSmiles(mol=molecule, includeChirality=False),
            "fragment_count": len(Chem.GetMolFrags(molecule)),
            "formal_charge": Chem.GetFormalCharge(molecule),
            "molecular_weight": Descriptors.MolWt(molecule),
            "logp": Descriptors.MolLogP(molecule),
        })
        fingerprints.append(generator.GetFingerprint(molecule))
    records.append(record)
annotations = pd.DataFrame(records)
frame = frame.merge(annotations, on="row_id", validate="one_to_one")
assert frame.valid_smiles.all(), "Resolve invalid molecules before modeling"
assert frame.Drug.notna().all()
report = {"total_rows": len(frame), "webpage_expected_rows": 648, "missing_labels": int(frame.Y.isna().sum()), "invalid_smiles": int((~frame.valid_smiles).sum()), "partitions": {}, "duplicates": {}, "split_audits": [], "warnings": []}
if len(frame) != 648:
    report["warnings"].append("Official benchmark archive has " + str(len(frame)) + " rows versus 648 advertised on the task page; preserve official files and disclose discrepancy.")
for partition, subset in frame.groupby("partition", sort=False):
    report["partitions"][partition] = {"rows": len(subset), "positive": int(subset.Y.sum()), "negative": int((subset.Y == 0).sum()), "positive_fraction": float(subset.Y.mean()), "unique_scaffolds": int(subset.scaffold.nunique()), "acyclic_rows": int((subset.scaffold == "").sum()), "multifragment_rows": int((subset.fragment_count > 1).sum()), "charged_rows": int((subset.formal_charge != 0).sum()), "molecular_weight_min_max": [float(subset.molecular_weight.min()), float(subset.molecular_weight.max())]}
for key in ["Drug", "canonical_isomeric", "canonical_no_stereo", "neutral_parent", "scaffold"]:
    grouped = frame.groupby(key).agg(rows=("Y", "size"), labels=("Y", "nunique"), partitions=("partition", "nunique"))
    repeated = grouped[grouped.rows > 1]
    report["duplicates"][key] = {"duplicate_groups": len(repeated), "extra_rows": int((repeated.rows - 1).sum()), "conflicting_label_groups": int((repeated.labels > 1).sum()), "cross_partition_groups": int((grouped.partitions > 1).sum())}
    if key != "scaffold" and len(repeated):
        frame[frame[key].isin(repeated.index)].to_csv(data / ("duplicates_" + key + ".csv"), index=False)

# Audit official train/validation splits without altering their membership.
splitter = runpy.run_path(str(root / "vendor/tdc_scaffold.py"))["create_scaffold_split"]
train_val = frame[frame.partition == "train_val"].reset_index(drop=True)
test = frame[frame.partition == "test"].reset_index(drop=True)
split_rows = []
for seed in [1, 2, 3, 4, 5]:
    split = splitter(train_val, seed=seed, frac=[0.875, 0.125, 0.0], entity="Drug")
    train, valid = split["train"], split["valid"]
    assert len(train) + len(valid) == len(train_val)
    assert not (set(train.row_id) & set(valid.row_id))
    audit = {"seed": seed, "train_rows": len(train), "valid_rows": len(valid), "train_positive": int(train.Y.sum()), "valid_positive": int(valid.Y.sum())}
    for left_name, left, right_name, right in [("train", train, "valid", valid), ("train", train, "test", test), ("valid", valid, "test", test)]:
        for key in ["canonical_isomeric", "neutral_parent", "scaffold"]:
            common = set(left[key]) & set(right[key])
            audit[left_name + "_" + right_name + "_" + key + "_overlap"] = len(common)
            if common:
                report["warnings"].append("Seed " + str(seed) + ": " + left_name + "/" + right_name + " overlap under " + key + " (" + str(len(common)) + " groups).")
    report["split_audits"].append(audit)
    for partition in ["train", "valid"]:
        for row_id in split[partition].row_id:
            split_rows.append({"seed": seed, "partition": partition, "row_id": row_id})
pd.DataFrame(split_rows).to_csv(data / "split_membership.csv", index=False)

# Similarity audit uses structures only, never model results or test labels.
train_fingerprints = fingerprints[:len(train_val)]
nearest = []
for fingerprint in fingerprints[len(train_val):]:
    nearest.append(max(DataStructs.BulkTanimotoSimilarity(fingerprint, train_fingerprints)))
test["max_trainval_tanimoto"] = nearest
test[["row_id", "max_trainval_tanimoto"]].to_csv(data / "test_similarity.csv", index=False)
report["test_nearest_trainval_similarity"] = {"min": float(np.min(nearest)), "median": float(np.median(nearest)), "max": float(np.max(nearest)), "fraction_at_least_0.8": float(np.mean(np.array(nearest) >= 0.8))}
for key in ["canonical_isomeric", "neutral_parent"]:
    if report["duplicates"][key]["duplicate_groups"]:
        report["warnings"].append("Duplicates under " + key + "; official partitions preserved; inspect local duplicate CSV.")
report["warnings"].append("Data license is ambiguous on the task page; raw data is kept local.")
report["cleaning_policy"] = "No rows removed or structures standardized for training; canonical and neutral-parent forms are audit keys only. Official file membership is preserved."
frame.to_csv(data / "audit_annotations.csv", index=False)
report["provenance"] = json.loads((data / "provenance.json").read_text(encoding="utf-8"))
report["split_membership_sha256"] = hashlib.sha256((data / "split_membership.csv").read_bytes()).hexdigest()
(results / "dataset-audit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
