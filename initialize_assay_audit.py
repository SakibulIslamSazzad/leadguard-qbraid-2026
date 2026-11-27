import json
from pathlib import Path

root = Path(__file__).resolve().parent
config = json.loads((root / "assay_audit_protocol.json").read_text())
cache = root / config["normalization_cache"]
if cache.exists():
    print("Existing normalization cache retained; the audit hashes and validates its use.")
else:
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text("smiles,canonical,base_parent,parent,scaffold,normalization_status\n", encoding="utf-8")
    print("Initialized an empty cache; the audit will normalize every structure from scratch.")
