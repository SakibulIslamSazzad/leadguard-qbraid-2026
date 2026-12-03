"""Build article tables and verification metadata from frozen aggregate evidence."""
import hashlib
import json
import re
import shutil
from pathlib import Path

import pandas as pd

folder = Path(__file__).resolve().parent
root = folder.parents[1]
residual = folder.parent / 'formal-residual-v1'
receipt = json.loads((residual/'build/verification.json').read_text(encoding='utf-8-sig'))
assert receipt['result'] == 'passed' and receipt['theorems_checked'] == 16
assert receipt['source_sha256'] == hashlib.sha256((residual/'ResidualBounds.lean').read_bytes()).hexdigest()
assert receipt['verifier_sha256'] == hashlib.sha256((residual/'verify.ps1').read_bytes()).hexdigest()
base = json.loads((folder.parent/'formal/verification/verification.json').read_text(encoding='utf-8-sig'))
assert base['theorems_checked'] == 36 and base['source_sha256'] == receipt['foundation_source_sha256']
assert hashlib.sha256((folder.parent/'formal/Foundations.lean').read_bytes()).hexdigest() == base['source_sha256']
(residual/'verification').mkdir(exist_ok=True)
for name in ['proof-check.log', 'verification.json']:
    shutil.copy2(residual/'build'/name, residual/'verification'/name)
(folder/'verified_counts.tex').write_text('\\newcommand{\\ResidualCount}{16}\n\\newcommand{\\TotalCount}{52}\n', encoding='utf-8')

source = root/'results/active-learning-v1/evaluation/primary-contrasts.csv'
contrasts = pd.read_csv(source)
assert len(contrasts) == 5 and contrasts.passes.sum() == 2
labels = {'chem8_AL': 'Chem8', 'morgan_AL': 'Morgan', 'wl_AL': 'WL', 'rf_AL': 'RF', 'diffusion_AL': 'Diffusion'}
lines = [r'\begin{table}[htbp]\centering\small',
    r'\caption{Frozen co-primary contrasts: quantum-active minus comparator. All five individual passes were required for joint success. Intervals are conditional paired-component 99\% percentile intervals.}\label{tab:contrasts}',
    r'\begin{tabular}{lrrrr}\toprule Comparator & Mean difference & 99\% interval & Positive seeds & Pass \\ \midrule']
for row in contrasts.itertuples():
    lines.append(labels[row.comparator] + f' & {row.mean_difference:+.4f} & [{row.lower_99:+.4f}, {row.upper_99:+.4f}] & {row.positive_seeds}/5 & ' + ('Yes' if row.passes else 'No') + r' \\')
lines.extend([r'\bottomrule\end{tabular}', r'\end{table}'])
(folder/'primary_table.tex').write_text('\n'.join(lines), encoding='utf-8')

# Curated reference file from the audited BibTeX records; no bibliography engine needed.
bib_source = folder.parent/'publication-v1/references.bib'
shutil.copy2(bib_source, folder/'references.bib')
records = re.split(r'(?m)^@', bib_source.read_text(encoding='utf-8'))[1:]
references = [r'\begin{thebibliography}{99}\small\setlength{\itemsep}{2pt}\setlength{\parskip}{0pt}']
keys = []
for entry in records:
    key = re.match(r'\w+\{([^,]+),', entry).group(1)
    keys.append(key)
    fields = {}
    for field in ['author', 'title', 'journal', 'year', 'volume', 'pages', 'doi', 'url', 'eprint', 'note']:
        match = re.search(field+r'=\{([^}]+)\}', entry)
        fields[field] = match.group(1) if match else ''
    authors = fields['author'].replace(' and others', ', et al.').replace(' and ', '; ')
    item = r'\bibitem{' + key + '} ' + authors + '. ' + fields['title'] + '. '
    if fields['journal']:
        item += fields['journal'] + ', ' + fields['year'] + '. '
    else:
        item += 'arXiv:' + fields['eprint'] + ', ' + fields['year'] + '. ' + fields['note'] + '. '
    url = 'https://doi.org/'+fields['doi'] if fields['doi'] else fields['url']
    item += r'\url{' + url + '}.'
    references.append(item)
references.append(r'\end{thebibliography}\normalsize')
(folder/'references.tex').write_text('\n'.join(references), encoding='utf-8')
citations = re.findall(r'\\cite\{([^}]+)\}', (folder/'main.tex').read_text(encoding='utf-8'))
used = set()
for group in citations:
    used.update(group.split(','))
assert used == set(keys), (used, keys)

descriptions = {
    'product_sum_bound': 'Finite Cauchy--Schwarz from squared-sum upper bounds.',
    'probability_l1_general': 'Amplitude error to L1 error without normalized states.',
    'event_error_unequal_mass': 'Event error includes an explicit mass correction.',
    'frobeniusErrorSq_nonneg': 'Nonnegativity of the explicit squared Frobenius sum.',
    'gramResidualSq_nonneg': 'Nonnegativity of squared Gram residual.',
    'column_mass_residual': 'Gram residual bounds each localized-start mass deviation.',
    'errorBudget_nonneg': 'Nonnegative inputs give a nonnegative error budget.',
    'residual_event_bound': 'Matrix residual bounds each [0,1]-weighted event.',
    'residual_channel_bound': 'Transfer averages do not amplify the event bound.',
    'residual_probability_entry_bound': 'Singleton probability-entry bound.',
    'residual_return_bound': 'Channel or physical-mask averaged return bound.',
    'residual_globalReturn_bound': 'Return averaged over all indices of the type.',
    'gram_phase_invariant': 'Unit-modulus global phase preserves Gram residual.',
    'residual_channel_phase_bound': 'Phase-aligned error bounds original transfer summaries.',
    'exact_unitary_budget': 'The zero-Gram-residual budget reduces to epsilon.',
    'residual_channel_normalized_bound': 'Converts the verifier normalization using the padded dimension.'}
assert set(descriptions) == set(receipt['theorem_names'])
rows = [r'\small', r'\begin{longtable}{p{.49\linewidth}p{.44\linewidth}}',
    r'\caption{Checked residual-module declarations and their informal scope. The original 36 declarations remain in the foundation module.}\label{tab:formal}\\',
    r'\toprule Lean declaration & Informal role \\ \midrule\endfirsthead',
    r'\toprule Lean declaration & Informal role \\ \midrule\endhead']
for name in receipt['theorem_names']:
    rows.append(r'\path{' + name + '} & ' + descriptions[name] + r' \\')
rows.extend([r'\bottomrule\end{longtable}', r'\normalsize'])
(folder/'formal_map.tex').write_text('\n'.join(rows), encoding='utf-8')
register = {'module': 'LeadGuard.Residual', 'status': 'kernel_checked', 'theorems': descriptions,
    'assumptions': 'Finite exact complex matrices; explicit nonnegative squared Frobenius and Gram upper bounds; channels in [0,1]; nonnegative source weights',
    'logical_dependencies': receipt['logical_dependencies'], 'source_sha256': receipt['source_sha256'],
    'not_verified': ['floating-point residual enclosures', 'Python or compiler semantics', 'downstream model or acquisition stability', 'research novelty']}
(residual/'theorem-register.json').write_text(json.dumps(register, indent=2), encoding='utf-8')
manifest = {'stage': 'sources_prepared_after_Lean_success', 'residual_theorems': 16, 'foundation_theorems': 36,
    'source_sha256': receipt['source_sha256'], 'reference_count': len(keys), 'data_source_sha256': hashlib.sha256(source.read_bytes()).hexdigest()}
(folder/'source-preparation.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
print(json.dumps(manifest, indent=2))
