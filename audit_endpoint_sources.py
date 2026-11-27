import hashlib
import json
import math
from pathlib import Path
from zipfile import ZipFile
import xml.etree.ElementTree as ET

import pandas as pd
from rdkit import Chem

root = Path(__file__).resolve().parent
folder = root / "data/external-validation/evidence"
source = folder / "mp6b00471_si_001.xlsx"
assert hashlib.sha256(source.read_bytes()).hexdigest() == "f184be777a817a9d6d43864fe028e7310b7cdef2e9c4f5b0231483e5c268041a"
namespace = {"s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
records = []
notes = []
with ZipFile(source) as archive:
    strings = ET.fromstring(archive.read("xl/sharedStrings.xml"))
    shared = []
    for entry in strings:
        shared.append("".join(entry.itertext()))
    sheet = ET.fromstring(archive.read("xl/worksheets/sheet1.xml"))
    for row in sheet.findall("s:sheetData/s:row", namespace):
        values = {}
        for cell in row.findall("s:c", namespace):
            column = "".join(character for character in cell.attrib["r"] if character.isalpha())
            if column not in ["A", "B", "C", "D", "E"]:
                continue
            element = cell.find("s:v", namespace)
            if element is None:
                continue
            value = element.text
            if cell.attrib.get("t") == "s":
                value = shared[int(value)]
            else:
                value = float(value)
            values[column] = value
        if isinstance(values.get("A"), (int, float)) and isinstance(values.get("B"), str):
            records.append(values)
        elif isinstance(values.get("A"), str):
            notes.append(values["A"])
assert len(records) == 655
assert any("1:" in note and "non-blocker" in note for note in notes)
lookup = {}
groups = {}
for label in [0, 1]:
    group = [record for record in records if record["E"] == label]
    numeric = [record["D"] for record in group if isinstance(record.get("D"), (int, float))]
    groups[str(label)] = {"rows": len(group), "numeric_pIC50": len(numeric), "missing_pIC50": len(group) - len(numeric), "numeric_range": [min(numeric), max(numeric)]}
for record in records:
    molecule = Chem.MolFromSmiles(record["B"])
    assert molecule is not None
    key = Chem.MolToSmiles(molecule)
    lookup.setdefault(key, set()).add(int(record["E"]))
    if isinstance(record.get("D"), (int, float)):
        assert int(record["D"] > -math.log10(40e-6)) == int(record["E"])
matches = {}
for partition in ["train_val", "test"]:
    # Original test labels are not loaded; these comparisons establish structural provenance only.
    frame = pd.read_csv(root / ("data/herg/" + partition + ".csv"), usecols=["Drug"])
    matched = 0
    for smiles in frame.Drug:
        key = Chem.MolToSmiles(Chem.MolFromSmiles(smiles))
        matched += key in lookup
    assert matched == len(frame)
    matches[partition] = {"structure_rows": len(frame), "matched_source_rows": matched}
external = pd.read_csv(root / "data/external-validation/raw/validation_set.csv", usecols=["activity"])
assert int(external.activity.sum()) == 53 and len(external) == 839
file_hashes = {}
for name in ["3487958.json", "3487961.json", "mp6b00471_si_001.xlsx", "mp6b00471_si_002.pdf"]:
    file_hashes[name] = hashlib.sha256((folder / name).read_bytes()).hexdigest()
metadata = json.loads((folder / "3487958.json").read_text())
report = {
    "status": "endpoint_review_incomplete_scoring_not_released",
    "source_files_sha256": file_hashes,
    "wang": {"primary_source": "https://doi.org/10.1021/acs.molpharmaceut.6b00471.s001", "source_rows": len(records), "label_direction": "Footnote: 1 blocker, 0 non-blocker", "classes": groups, "numeric_cutoff_check": "All 526 numeric pIC50 rows agree with blocker IC50 <40 uM. This is an empirical consistency check, not proof of equality or missing-value rules in the inaccessible main methods.", "structural_provenance": matches, "source_license_metadata": metadata["license"], "original_test_labels_loaded": False, "note": "The original supporting spreadsheet includes activities for the full original dataset; those source activities were inspected for endpoint provenance, not model development or new original-test evaluation."},
    "ncats": {"primary_source": "https://chemrxiv.org/engage/api-gateway/chemrxiv/assets/orp/resource/item/60c749e0469df4860ef43c54/original/critical-assessment-of-artificial-intelligence-methods-for-prediction-of-h-erg-channel-inhibition-in-the-big-data-era.pdf", "location": "Modeling Datasets paragraph; Table 1", "verified_threshold_uM": 30, "assay": "In-house thallium flux, IC50 endpoint", "label_direction_evidence": "Table 1 reports 53 blockers and 786 non-blockers; pinned CSV contains 53 activity=1 and 786 activity=0", "curve_ambiguity_handling": "Not specified in the inspected preprint methods; unresolved", "boundary_equality": "Not specified; preserve published labels"},
    "interpretation": "Threshold and assay transfer, not a common 10 uM endpoint. Do not relabel external rows or retrain using these source activities.",
    "gate": {"evaluation_released": False, "external_predictions_computed": False, "missing_evidence": ["Original Wang main-methods classification/exclusion rules, including missing activity assignments", "NCATS treatment of ambiguous/poor-quality curves and exact boundary convention, or primary source explicitly documenting their absence"], "next_action": "Inspect original full methods and linked assay protocol through a lawful accessible copy. If unavailable, explicitly amend the protocol before predictions to permit a separately labeled exploratory assay-transfer study; preserve the original frozen confirmatory gate and disclose the amendment."}
}
(root / "results/external-validation/endpoint-source-audit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
