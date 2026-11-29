"""Render frozen aggregate results only; no fitting, labels, or rescoring."""
import hashlib
import json
import re
import os
from pathlib import Path

os.environ.setdefault('MPLCONFIGDIR', str(Path(__file__).resolve().parent / 'build/mpl-cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib import font_manager
from PIL import Image, ImageOps, ImageDraw

root = Path(__file__).resolve().parents[2]
output = Path(__file__).resolve().parent / 'figures'
output.mkdir(exist_ok=True)
font = font_manager.findfont('Times New Roman', fallback_to_default=False)
plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 12,
    'axes.titlesize': 14, 'axes.labelsize': 12, 'xtick.labelsize': 11, 'ytick.labelsize': 11,
    'pdf.fonttype': 42, 'ps.fonttype': 42, 'svg.fonttype': 'none',
    'axes.spines.top': False, 'axes.spines.right': False, 'savefig.facecolor': 'white'})
blue, red, green, dark = '#2465B6', '#C53645', '#16815B', '#333333'
names = {'wl_AL': 'WL + active', 'quantum_AL': 'Quantum mix + active', 'chem8_AL': 'Chem8 + active',
    'diffusion_AL': 'Diffusion mix + active', 'morgan_AL': 'Morgan + active', 'rf_AL': 'RF + active',
    'chem8_random': 'Chem8 + random', 'quantum_random': 'Quantum mix + random', 'chem8_diversity': 'Chem8 + diversity'}
paths = ['results/active-learning-v1/evaluation/checkpoint-metrics.csv',
    'results/active-learning-v1/evaluation/learning-curve-areas.csv',
    'results/active-learning-v1/evaluation/mean-learning-curve-areas.csv',
    'results/active-learning-v1/evaluation/primary-contrasts.csv',
    'results/active-learning-v1/evaluation/secondary-policy-contrasts.csv',
    'results/zx-pilot-v1/status-counts.csv', 'results/zx-pilot-v1/compilation-records.csv',
    'results/zx-followup-v2/fixed-compiler-controls.csv']
inputs = {}
for name in paths:
    inputs[name] = hashlib.sha256((root / name).read_bytes()).hexdigest()
metrics = pd.read_csv(root / paths[0])
areas = pd.read_csv(root / paths[1])
means = pd.read_csv(root / paths[2])
contrasts = pd.read_csv(root / paths[3])
policies = pd.read_csv(root / paths[4])
statuses = pd.read_csv(root / paths[5])
records = pd.read_csv(root / paths[6])
controls = pd.read_csv(root / paths[7])
assert len(metrics) == 135 and len(areas) == 45 and len(contrasts) == 5
assert statuses.records.sum() == len(records) == 432
recomputed = metrics.pivot(index=['seed', 'arm'], columns='budget', values='ap')
recomputed = (recomputed[96] + 2 * recomputed[128] + recomputed[160]) / 4
for row in areas.itertuples():
    assert np.isclose(row.normalized_ap_area, recomputed.loc[(row.seed, row.arm)], atol=1e-12)
for row in means.itertuples():
    assert np.isclose(row.mean, areas.loc[areas.arm == row.arm, 'normalized_ap_area'].mean(), atol=1e-12)
assert contrasts.passes.sum() == 2 and not contrasts.passes.all()
figures = []

# Figure 1: focus curves plus every frozen arm, so weaker/stronger controls remain visible.
fig, axes = plt.subplots(1, 2, figsize=(11.4, 4.9), gridspec_kw={'width_ratios': [1, 1.18]})
fig.subplots_adjust(left=.075, right=.98, bottom=.18, top=.86, wspace=.69)
ax = axes[0]
for arm, color, marker, style in [('quantum_AL', blue, 'o', '-'), ('chem8_AL', red, 's', '--'),
    ('diffusion_AL', green, '^', '-.'), ('wl_AL', dark, 'D', ':')]:
    for seed in range(1, 6):
        block = metrics[(metrics.arm == arm) & (metrics.seed == seed)].sort_values('budget')
        ax.plot(block.budget, block.ap, color=color, alpha=.14, linewidth=.8)
    block = metrics[metrics.arm == arm].groupby('budget', sort=True).ap.mean()
    ax.plot(block.index, block.values, color=color, marker=marker, linestyle=style,
        linewidth=2.1, markersize=6, label=names[arm])
ax.axhline(333/680, color='#888888', linestyle='--', linewidth=.8)
ax.text(97, 333/680+.005, 'Test positive fraction', color='#666666', fontsize=10)
ax.set(xlabel='Total labeled compounds (including 32 calibration)', ylabel='Test average precision',
    title='A   Frozen learning curves', xticks=[96, 128, 160])
ax.set_ylim(.47, .79)
ax.legend(loc='upper left', fontsize=10, frameon=False)
ax.grid(axis='y', alpha=.15)
ax = axes[1]
order = means.sort_values('mean', ascending=False).arm.tolist()
for position, arm in enumerate(order):
    color = blue if arm.startswith('quantum') else green if arm in ['wl_AL', 'diffusion_AL'] else red
    values = areas[areas.arm == arm].sort_values('seed').normalized_ap_area.to_numpy()
    ax.scatter(values, position + np.linspace(-.13, .13, 5), s=28, color=color, alpha=.65)
    ax.scatter(values.mean(), position, marker='D', s=57, color=color, edgecolor='white', linewidth=.7, zorder=4)
ax.set_yticks(range(9), [names[arm] for arm in order])
ax.invert_yaxis()
ax.set(xlabel='Normalized AP learning-curve area', title='B   All nine arms; diamonds show means')
ax.set_xlim(.36, .75)
ax.grid(axis='x', alpha=.15)
fig.text(.075, .035, 'Five acquisition seeds share one 680-compound test cohort. Thin lines and dots show seed variability, not confidence intervals.', fontsize=11)
figures.append(('fig01_learning_curves_all_arms', fig))

# Figure 2: retain all five co-primary contrasts and the frozen effect-size target.
fig, ax = plt.subplots(figsize=(8.8, 4.7))
fig.subplots_adjust(left=.24, right=.96, bottom=.23, top=.82)
order = ['chem8_AL', 'morgan_AL', 'wl_AL', 'rf_AL', 'diffusion_AL']
for y, arm in enumerate(order):
    row = contrasts.set_index('comparator').loc[arm]
    ax.errorbar(row.mean_difference, y,
        xerr=[[row.mean_difference-row.lower_99], [row.upper_99-row.mean_difference]],
        color=blue, marker='o', markersize=7, capsize=4, linewidth=1.8)
    ax.text(.213, y, 'pass' if row.passes else 'fail', ha='left', va='center',
        color=green if row.passes else red, fontsize=11)
ax.axvline(0, color=dark, linewidth=1)
ax.axvline(.02, color=green, linestyle='--', linewidth=1.2)
ax.set_yticks(range(5), ['Quantum − ' + names[arm].replace(' + active', '') for arm in order])
ax.invert_yaxis()
ax.set(xlim=(-.09, .24), xlabel='Difference in normalized AP learning-curve area',
    title='Quantum increment criterion not met: only 2 of 5 contrasts pass')
ax.grid(axis='x', alpha=.15)
fig.text(.24, .10, '99% paired joint-component bootstrap intervals; 10,000 resamples. Dashed line: +0.02 target.', fontsize=10.5)
fig.text(.24, .045, 'Individual pass also requires ≥4/5 positive seeds. All five passes were required for joint success.', fontsize=10.5)
figures.append(('fig02_primary_contrasts', fig))

# Figure 3: failures stay in the denominator; diagnostic controls are a separate follow-up.
fig, axes = plt.subplots(1, 2, figsize=(11.4, 4.8), gridspec_kw={'width_ratios': [1.25, 1]})
fig.subplots_adjust(left=.17, right=.98, bottom=.23, top=.80, wspace=.58)
ax = axes[0]
groups = [('standard', 'all_to_all'), ('standard', 'line'), ('zx_full', 'all_to_all'),
    ('zx_full', 'line'), ('zx_teleport', 'all_to_all'), ('zx_teleport', 'line')]
labels = []
for y, (pipeline, target) in enumerate(groups):
    block = statuses[(statuses.pipeline == pipeline) & (statuses.target == target)].set_index('status').records
    left = 0
    for status, color, label in [('ok', green, 'Verified'), ('upstream_rewrite_worker_error', blue, 'Upstream import/rewrite failure'),
        ('worker_error', red, 'Final fidelity failure')]:
        count = int(block.get(status, 0))
        ax.barh(y, count, left=left, color=color, height=.65, label=label if y == 0 else None)
        if count:
            ax.text(left+count/2, y, str(count), ha='center', va='center', color='white', fontsize=11)
        left += count
    assert left == 72
    labels.append(pipeline.replace('zx_', 'ZX ').replace('standard', 'Standard') + ' / ' + target.replace('_', '-'))
ax.set_yticks(range(6), labels)
ax.invert_yaxis()
ax.set(xlim=(0, 72), xlabel='Planned final records per condition', title='A   Original pilot: 336 / 432 verified')
ax.set_xticks([0, 24, 48, 72])
ax = axes[1]
short = {'reproduce_level3': 'L3 default', 'level3_nonzero_inputs': 'L3 nonzero inputs',
    'level3_without_final_optimization': 'L3 omit final pass', 'level0': 'L0', 'level1': 'L1', 'level2': 'L2'}
for y, row in enumerate(controls.itertuples()):
    ax.scatter(row.normalized_frobenius, y, color=green if row.all_frozen_tolerances_pass else red,
        marker='o' if row.all_frozen_tolerances_pass else 'x', s=60, linewidths=1.7)
ax.set_yticks(range(len(controls)), [short[x] for x in controls.control])
ax.invert_yaxis()
ax.set_xscale('log')
ax.axvline(1e-8, color=red, linestyle='--', linewidth=1)
ax.set(xlim=(1e-14, 1e-3), xlabel='Normalized Frobenius residual δ', title='B   Follow-up: one fixed circuit')
ax.grid(axis='x', alpha=.15)
fig.text(.17, .115, 'Green: verified / passing. Blue: upstream failure. Red: final fidelity failure / failing control.', fontsize=11)
fig.text(.17, .055, 'Panel B is a diagnostic, not a resource rerun or full repair. Frozen tolerances and original failures are preserved.', fontsize=10.5)
figures.append(('fig03_compilation_outcomes_controls', fig))

# Figure 4: descriptive policy differences; no new significance test.
fig, ax = plt.subplots(figsize=(9.1, 4.5))
fig.subplots_adjust(left=.31, right=.97, bottom=.23, top=.75)
comparisons = [('quantum_AL', 'quantum_random', blue, 'Quantum: active − random'),
    ('chem8_AL', 'chem8_random', red, 'Chem8: active − random'),
    ('chem8_AL', 'chem8_diversity', green, 'Chem8: active − diversity')]
markers = ['o', 's', '^', 'D', 'v']
for y, (first, second, color, label) in enumerate(comparisons):
    block = policies[(policies['first'] == first) & (policies['second'] == second)].sort_values('seed')
    assert len(block) == 5
    for i, row in enumerate(block.itertuples()):
        ax.scatter(row.difference, y+(i-2)*.06, color=color, marker=markers[i], s=50,
            label='Seed '+str(row.seed) if y == 0 else None)
    ax.scatter(block.difference.mean(), y, marker='|', color=dark, s=260, linewidth=2.1)
ax.axvline(0, color=dark, linewidth=1)
ax.set_yticks(range(3), [x[3] for x in comparisons])
ax.invert_yaxis()
ax.set(xlabel='Paired difference in normalized AP learning-curve area',
    title='Acquisition-policy effects vary across the five seeds')
ax.set_title('Acquisition-policy effects vary across the five seeds', pad=48)
fig.legend(*ax.get_legend_handles_labels(), loc='upper center', bbox_to_anchor=(.65, .85), ncol=5, fontsize=9.5, frameon=False,
    columnspacing=.9, handletextpad=.2)
ax.grid(axis='x', alpha=.15)
fig.text(.31, .10, 'Dots: paired seed differences. Black ticks: means. Descriptive secondary comparisons only.', fontsize=10.5)
fig.text(.31, .045, 'Repeated seeds share the same holdout and are not independent experimental campaigns.', fontsize=10.5)
figures.append(('fig04_policy_seed_variability', fig))

exports = []
for stem, fig in figures:
    for suffix in ['png', 'pdf', 'svg']:
        path = output / (stem + '.' + suffix)
        fig.savefig(path, dpi=300)
        exports.append(path)
    plt.close(fig)

# Contact sheet for visual review; article figures remain separate exports.
sheet = Image.new('RGB', (1700, 1580), 'white')
draw = ImageDraw.Draw(sheet)
for index, (stem, _) in enumerate(figures):
    with Image.open(output / (stem + '.png')) as original:
        preview = ImageOps.contain(original.convert('RGB'), (1650, 370))
    sheet.paste(preview, ((1700-preview.width)//2, index*395))
sheet.save(output / 'contact-sheet.png')
font_checks = []
for path in exports:
    if path.suffix == '.pdf':
        fonts = re.findall(rb'/BaseFont\s*/([A-Za-z0-9+_-]+)', path.read_bytes())
        assert fonts and all(b'TimesNewRoman' in name for name in fonts), (path, fonts)
        assert b'/FontFile2' in path.read_bytes(), 'Expected embedded TrueType font'
        font_checks.append({'file': path.name, 'fonts': sorted(set(x.decode() for x in fonts))})
    if path.suffix == '.svg':
        text = path.read_text(encoding='utf-8')
        assert 'Times New Roman' in text and 'DejaVu' not in text
for name, digest in inputs.items():
    assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest, name
manifest = {'scope': 'Presentation-only frozen aggregate results; no fitting, rescoring, new confidence intervals or holdout access',
    'renderer_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'font': 'Times New Roman', 'resolved_font': font, 'palette': [blue, red, green],
    'input_sha256': inputs, 'pdf_font_checks': font_checks, 'exports': {}}
for path in exports:
    manifest['exports'][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
(output / 'figure-manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
print(json.dumps({'figures': len(figures), 'exports': len(exports), 'font_checks': 'passed',
    'frozen_inputs_unchanged': True, 'output': str(output)}, indent=2))
