import hashlib
import json
from pathlib import Path

folder = Path(__file__).resolve().parent
receipt = json.loads((folder/'verification/verification.json').read_text(encoding='utf-8-sig'))
assert receipt['result'] == 'passed' and receipt['theorems_checked'] == 16
assert receipt['source_sha256'] == hashlib.sha256((folder/'ResidualBounds.lean').read_bytes()).hexdigest()
assert receipt['verifier_sha256'] == hashlib.sha256((folder/'verify.ps1').read_bytes()).hexdigest()
manifest = {'status': 'VERIFIED_RESIDUAL_MODULE_V1', 'theorems': 16, 'foundation_theorems': 36,
    'external_peer_review': False, 'empirical_benchmark_modified': False, 'files': {}}
for path in sorted(folder.rglob('*')):
    if path.is_file() and 'build' not in path.relative_to(folder).parts and path.name not in ['attempt.log', 'module-manifest.json']:
        manifest['files'][path.relative_to(folder).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
(folder/'module-manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
print(json.dumps({'verified_theorems': 16, 'files': len(manifest['files']), 'status': manifest['status']}, indent=2))
