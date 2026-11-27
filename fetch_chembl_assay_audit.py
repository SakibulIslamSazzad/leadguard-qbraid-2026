import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

root = Path(__file__).resolve().parent
folder = root / "data/assay-audit-chembl37/raw"
folder.mkdir(parents=True, exist_ok=True)
base = "https://www.ebi.ac.uk/chembl/api/data/"
session = requests.Session()
session.headers["User-Agent"] = "LeadGuard-research-assay-audit/1.0"
status_response = session.get(base + "status.json", timeout=90)
status_response.raise_for_status()
status = status_response.json()
assert status["chembl_db_version"] == "ChEMBL_37", "Source release changed; do not silently mix snapshots"
(folder / "status-before.json").write_bytes(status_response.content)
target_path = folder / "target-CHEMBL240.json"
if not target_path.exists():
    response = session.get(base + "target/CHEMBL240.json", timeout=90)
    response.raise_for_status()
    target_path.write_bytes(response.content)
target = json.loads(target_path.read_text())
assert target["organism"] == "Homo sapiens" and target["target_type"] == "SINGLE PROTEIN"
assert any(item["accession"] == "Q12809" for item in target["target_components"])
records = []
for entity, key, query, ordering in [("activity", "activities", {"target_chembl_id": "CHEMBL240", "standard_type": "IC50"}, "activity_id"), ("assay", "assays", {"target_chembl_id": "CHEMBL240"}, "assay_chembl_id")]:
    offset = 0
    total = None
    ids = []
    while total is None or offset < total:
        params = dict(query, limit=1000, offset=offset, order_by=ordering)
        path = folder / (entity + "-" + str(offset).zfill(6) + ".json")
        request = requests.Request("GET", base + entity + ".json", params=params).prepare()
        if not path.exists():
            for attempt in range(4):
                try:
                    response = session.get(request.url, timeout=90)
                    response.raise_for_status()
                    parsed = response.json()
                    assert key in parsed and "page_meta" in parsed
                    path.write_bytes(response.content)
                    break
                except (requests.RequestException, ValueError):
                    if attempt == 3:
                        raise
                    time.sleep(2 * (attempt + 1))
        parsed = json.loads(path.read_text())
        if total is None:
            total = parsed["page_meta"]["total_count"]
        assert parsed["page_meta"]["total_count"] == total
        assert parsed["page_meta"]["offset"] == offset
        assert len(parsed[key]) > 0
        ids.extend(item[ordering] for item in parsed[key])
        records.append({"file": path.name, "url": request.url, "rows": len(parsed[key]), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
        print(entity, min(offset + len(parsed[key]), total), "/", total, flush=True)
        offset += len(parsed[key])
    assert len(ids) == total and len(set(ids)) == total
    assert ids == sorted(ids)
final_response = session.get(base + "status.json", timeout=90)
final_response.raise_for_status()
final = final_response.json()
assert final["chembl_db_version"] == status["chembl_db_version"]
(folder / "status-after.json").write_bytes(final_response.content)
for name in ["status-before.json", "status-after.json", "target-CHEMBL240.json"]:
    records.append({"file": name, "sha256": hashlib.sha256((folder / name).read_bytes()).hexdigest()})
manifest = {"retrieved_utc": datetime.now(timezone.utc).isoformat(), "release": status, "source": "ChEMBL public REST snapshot; exact returned bytes hashed, not a version-specific REST endpoint", "files": records, "license": "ChEMBL database CC BY-SA 3.0 per official FAQ; raw records remain local", "license_url": "https://chembl.gitbook.io/chembl-interface-documentation/frequently-asked-questions/general-questions"}
manifest_path = folder / "download-manifest.json"
if manifest_path.exists():
    previous = json.loads(manifest_path.read_text())
    assert previous["files"] == records, "Do not overwrite a changed source snapshot"
else:
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
print("Complete pinned snapshot:", status["chembl_db_version"], len(records), "hashed files")
