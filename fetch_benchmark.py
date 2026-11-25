import ast
import hashlib
import io
import json
import tarfile
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile

import requests

root = Path(__file__).resolve().parent
data = root / "data"
data.mkdir(exist_ok=True)
url = "https://dataverse.harvard.edu/api/access/datafile/4426004"
archive = data / "admet_group.zip"
if not archive.exists():
    response = requests.get(url, timeout=180)
    response.raise_for_status()
    assert response.content[:2] == b"PK", "Expected the official benchmark ZIP"
    archive.write_bytes(response.content)

files = {}
with ZipFile(io.BytesIO(archive.read_bytes())) as bundle:
    for member in bundle.namelist():
        parts = Path(member).parts
        if "herg" in parts and parts[-1] in ["train_val.csv", "test.csv"]:
            destination = data / "herg" / parts[-1]
            destination.parent.mkdir(exist_ok=True)
            destination.write_bytes(bundle.read(member))
            files[parts[-1]] = hashlib.sha256(destination.read_bytes()).hexdigest()
assert set(files) == {"train_val.csv", "test.csv"}

# Keep a minimal, unmodified official splitter instead of installing unrelated
# single-cell/transformer dependencies or downgrading the scientific environment.
vendor = root / "vendor"
vendor.mkdir(exist_ok=True)
source_archive = vendor / "pytdc-1.1.15.tar.gz"
if not source_archive.exists():
    response = requests.get("https://pypi.org/pypi/PyTDC/1.1.15/json", timeout=60)
    response.raise_for_status()
    for distribution in response.json()["urls"]:
        if distribution["packagetype"] == "sdist":
            response = requests.get(distribution["url"], timeout=120)
            response.raise_for_status()
            assert hashlib.sha256(response.content).hexdigest() == distribution["digests"]["sha256"]
            source_archive.write_bytes(response.content)
            break
assert hashlib.sha256(source_archive.read_bytes()).hexdigest() == "cd6164859af7b9b6f60e0c6d6e50679eacaffd09cfdea1acfc8bb7360e8e2205"
with tarfile.open(source_archive, "r:gz") as package:
    source_text = package.extractfile("pytdc-1.1.15/tdc/utils/split.py").read().decode("utf-8")
    license_bytes = package.extractfile("pytdc-1.1.15/LICENSE").read()
tree = ast.parse(source_text)
for node in tree.body:
    if isinstance(node, ast.FunctionDef) and node.name == "create_scaffold_split":
        function_text = ast.get_source_segment(source_text, node)
        break
splitter = root / "vendor/tdc_scaffold.py"
splitter.write_text("# Unmodified PyTDC 1.1.15 function; see TDC-LICENSE.txt.\nprint_sys = print\n\n" + function_text + "\n", encoding="utf-8")
(root / "vendor/TDC-LICENSE.txt").write_bytes(license_bytes)

manifest = {
    "retrieved_utc": datetime.now(timezone.utc).isoformat(),
    "dataset": "TDC ADMET Group / hERG (not hERG Central or hERG Karim)",
    "url": url,
    "archive_sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
    "files_sha256": files,
    "loader_source": "PyTDC 1.1.15 source distribution, benchmark2id['admet_group']=4426004",
    "loader_archive_sha256": hashlib.sha256((root / "vendor/pytdc-1.1.15.tar.gz").read_bytes()).hexdigest(),
    "splitter_sha256": hashlib.sha256(splitter.read_bytes()).hexdigest(),
    "split_protocol": "TDC default scaffold split of train_val, fractions [0.875,0.125,0], seeds 1..5; official test CSV preserved",
    "labels": "1 = hERG blocker; 0 = non-blocker, per TDC task page",
    "data_license": "TDC task page says 'Not Specified' beside a CC BY 4.0 link; underlying dataset reuse terms unresolved. Data remains local and ignored by git.",
    "sources": ["https://tdcommons.ai/benchmark/overview/", "https://tdcommons.ai/single_pred_tasks/tox/"],
}
(data / "provenance.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
print(json.dumps(manifest, indent=2))
