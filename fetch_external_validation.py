import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import requests

root = Path(__file__).resolve().parent
config = json.loads((root / "external_validation_protocol.json").read_text())
source = config["source"]
folder = root / "data/external-validation/raw"
folder.mkdir(parents=True, exist_ok=True)
records = []
for remote, local in [(source["path"], "validation_set.csv"), ("README.md", "SOURCE_README.md")]:
    url = "https://raw.githubusercontent.com/ncats/herg-ml/" + source["commit"] + "/" + remote
    target = folder / local
    if not target.exists():
        response = requests.get(url, timeout=90)
        response.raise_for_status()
        assert not response.content.startswith(b"version https://git-lfs"), "LFS pointer is not a dataset"
        target.write_bytes(response.content)
    records.append({"url": url, "file": local, "sha256": hashlib.sha256(target.read_bytes()).hexdigest(), "bytes": target.stat().st_size})
manifest = {"retrieved_utc": datetime.now(timezone.utc).isoformat(), "commit": source["commit"], "files": records, "redistribution": "Not established; raw bytes stay local and ignored"}
manifest_path = folder / "download-manifest.json"
if manifest_path.exists():
    previous = json.loads(manifest_path.read_text())
    assert previous["files"] == records, "Existing download changed"
else:
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
print(json.dumps({"downloaded_files": records}, indent=2))
