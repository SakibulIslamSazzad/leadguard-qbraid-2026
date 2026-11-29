"""Export the literature table and verify the new article package."""
import csv
import hashlib
import json
import re
import shutil
from pathlib import Path

folder = Path(__file__).resolve().parent
rows = []
for line in (folder / 'LITERATURE_CONTRIBUTION_TABLE.md').read_text(encoding='utf-8').splitlines():
    if line.startswith('|'):
        cells = [cell.strip() for cell in line.strip('|').split('|')]
        if not cells[0].startswith('---'):
            rows.append(cells)
assert len(rows) == 14 and all(len(row) == 4 for row in rows)
with (folder / 'literature-contribution-table.csv').open('w', encoding='utf-8-sig', newline='') as stream:
    csv.writer(stream).writerows(rows)
bib = (folder / 'references.bib').read_text(encoding='utf-8')
assert len(re.findall(r'^@', bib, re.MULTILINE)) == 13
build_path = folder / 'latex-build.json'
if not build_path.exists():
    build_path = folder / 'build/compile-log.json'
build = json.loads(build_path.read_text(encoding='utf-8-sig'))
assert build['exitCode'] == 0 and build['pdfExists'], 'LaTeX compilation must succeed first'
shutil.copy2(Path(build['pdfPath']), folder / 'article_methods.pdf')
receipt = {'compiler': build['compiler'], 'exit_code': build['exitCode'],
    'source_sha256': hashlib.sha256((folder / 'article_methods.tex').read_bytes()).hexdigest(),
    'algorithm_sha256': hashlib.sha256((folder / 'algorithms.tex').read_bytes()).hexdigest(),
    'pdf_sha256': hashlib.sha256((folder / 'article_methods.pdf').read_bytes()).hexdigest()}
(folder / 'latex-verification.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
if build_path.parent == folder:
    shutil.copy2(build_path, folder / 'build/compile-log.json')
    build_path.unlink()
manifest = {'scope': 'Post-evaluation reporting only; proposed residual-aware extension not Lean checked',
    'literature_rows': 13, 'bibtex_entries': 13, 'result_figures': 4,
    'new_fitting_or_holdout_evaluation': False, 'checked_lean_module_changed': False,
    'proof_source_sha256': hashlib.sha256((folder.parent / 'formal/Foundations.lean').read_bytes()).hexdigest(),
    'files': {}}
assert manifest['proof_source_sha256'] == 'c505cdce06c2809e0242b4b43328f9445d14197882c2839f3b10734bcf168f9c'
for path in sorted(folder.rglob('*')):
    if path.is_file() and 'build' not in path.relative_to(folder).parts and path.name not in ['contact-sheet.png', 'package-manifest.json']:
        manifest['files'][path.relative_to(folder).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
(folder / 'package-manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
print(json.dumps({'literature_rows': 13, 'figures': 4, 'latex': 'passed', 'files': len(manifest['files'])}, indent=2))
