import hashlib
import json
from pathlib import Path

import requests

root = Path(__file__).resolve().parent
config = json.loads((root / "assay_audit_protocol.json").read_text())
local = root / config["local_directory"]
results = root / config["results_directory"]
sample_path = local / "retained-assay-review-sample.json"
sample = json.loads(sample_path.read_text())
ids = sorted(set(item["document"] for item in sample))
path = local / "review-document-records.json"
base = "https://www.ebi.ac.uk/chembl/api/data/"
if not path.exists():
    status = requests.get(base + "status.json", timeout=60)
    status.raise_for_status()
    assert status.json()["chembl_db_version"] == "ChEMBL_37"
    response = requests.get(base + "document.json", params={"document_chembl_id__in": ",".join(ids), "limit": 1000}, timeout=90)
    response.raise_for_status()
    assert set(item["document_chembl_id"] for item in response.json()["documents"]) == set(ids)
    path.write_bytes(response.content)
records = json.loads(path.read_text())["documents"]
summary = []
for item in records:
    summary.append({"document_chembl_id": item["document_chembl_id"], "doi": item.get("doi"), "pubmed_id": item.get("pubmed_id"), "year": item.get("year"), "title": item.get("title"), "journal": item.get("journal")})
report = {"status": "original_methods_review_queue_not_completed", "sample_selection": "Largest twelve retained assay groups by record count; no prediction-based selection", "sample_sha256": hashlib.sha256(sample_path.read_bytes()).hexdigest(), "raw_document_sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "source_release": "ChEMBL_37", "documents": summary, "required_review_fields": ["human channel construct and variant status", "temperature", "voltage protocol", "compound exposure", "concentration-response fit and censoring", "host cell and electrophysiology platform"], "model_predictions_computed": False}
(results / "original-methods-review-queue.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
