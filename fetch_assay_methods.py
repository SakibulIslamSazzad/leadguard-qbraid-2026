import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import requests

root = Path(__file__).resolve().parent
folder = root / "data/assay-methods-review"
folder.mkdir(parents=True, exist_ok=True)
queue = json.loads((root / "results/assay-audit-v2/original-methods-review-queue.json").read_text())
session = requests.Session()
records = []
query = " OR ".join("EXT_ID:" + str(item["pubmed_id"]) for item in queue["documents"])
metadata_path = folder / "europepmc-metadata.json"
if not metadata_path.exists():
    response = session.get("https://www.ebi.ac.uk/europepmc/webservices/rest/search", params={"query": "(" + query + ") AND SRC:MED", "format": "json", "pageSize": 100, "resultType": "core"}, timeout=90)
    response.raise_for_status()
    metadata_path.write_bytes(response.content)
pubmed = {}
for item in json.loads(metadata_path.read_text())["resultList"]["result"]:
    pubmed[str(item["id"])] = item
for document in queue["documents"]:
    identifier = document["document_chembl_id"]
    doi = document["doi"]
    entry = {"document": identifier, "doi": doi, "files": [], "notes": []}
    paper = pubmed.get(str(document["pubmed_id"]), {})
    if paper.get("pmcid") and paper.get("isOpenAccess") == "Y":
        url = "https://www.ebi.ac.uk/europepmc/webservices/rest/" + paper["pmcid"] + "/fullTextXML"
        path = folder / (identifier + "-main.xml")
        if not path.exists():
            response = session.get(url, timeout=90)
            if response.ok and "<article" in response.text:
                path.write_bytes(response.content)
        if path.exists():
            entry["files"].append({"path": path.name, "url": url, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    if doi.startswith("10.1021/"):
        meta_path = folder / (identifier + "-figshare-search.json")
        if not meta_path.exists():
            response = session.post("https://api.figshare.com/v2/articles/search", json={"resource_doi": doi}, timeout=90)
            response.raise_for_status()
            meta_path.write_bytes(response.content)
        for item in json.loads(meta_path.read_text()):
            detail_path = folder / (identifier + "-figshare-" + str(item["id"]) + ".json")
            if not detail_path.exists():
                response = session.get(item["url"], timeout=90)
                response.raise_for_status()
                detail_path.write_bytes(response.content)
            detail = json.loads(detail_path.read_text())
            for source_file in detail.get("files", []):
                if source_file["name"].lower().endswith(".pdf") and source_file["size"] <= 25000000:
                    path = folder / (identifier + "-" + source_file["name"])
                    if not path.exists():
                        response = session.get(source_file["download_url"], timeout=90)
                        response.raise_for_status()
                        assert response.content.startswith(b"%PDF"), "Not a PDF"
                        path.write_bytes(response.content)
                    entry["files"].append({"path": path.name, "url": source_file["download_url"], "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "license_metadata": detail.get("license")})
    if identifier == "CHEMBL3853329":
        url = "https://air.unipr.it/retrieve/e177fbc7-4897-50b0-e053-d805fe0adaee/JMedChem_FMicheli_spiro_draft8_Indivior_AB-2016.pdf"
        path = folder / (identifier + "-author-manuscript.pdf")
        if not path.exists():
            response = session.get(url, timeout=90)
            if response.ok and response.content.startswith(b"%PDF"):
                path.write_bytes(response.content)
        if path.exists():
            entry["files"].append({"path": path.name, "url": url, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
    if not entry["files"]:
        entry["notes"].append("No accessible primary full text or PDF supplement obtained through these sources; keep unresolved")
    records.append(entry)
    (folder / "download-manifest.json").write_text(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), "queue_sha256": hashlib.sha256((root / "results/assay-audit-v2/original-methods-review-queue.json").read_bytes()).hexdigest(), "documents": records}, indent=2), encoding="utf-8")
    print(identifier, len(entry["files"]), "primary files", flush=True)
