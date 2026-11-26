import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

root = Path(__file__).resolve().parent
results = root / "results/feature-validation"
config_bytes = (root / "feature_validation_protocol.json").read_bytes()
config = json.loads(config_bytes)
selection = json.loads((results / "classical-selection-freeze.json").read_text(encoding="utf-8"))
complete = json.loads((results / "run-complete.json").read_text(encoding="utf-8"))
assert hashlib.sha256(config_bytes).hexdigest() == selection["protocol_sha256"]
assert hashlib.sha256((root / "run_feature_validation.py").read_bytes()).hexdigest() == selection["source_sha256"]
assert hashlib.sha256((root / "requirements-lock.txt").read_bytes()).hexdigest() == selection["requirements_sha256"]
assert hashlib.sha256((root / "data/learning-curve-membership.csv").read_bytes()).hexdigest() == selection["membership_sha256"]
assert hashlib.sha256((results / "classical-per-seed.csv").read_bytes()).hexdigest() == selection["classical_choices_sha256"]
metrics = pd.read_csv(results / "validation-per-seed.csv")
predictions = pd.read_csv(root / "data/feature-validation-predictions.csv", keep_default_na=False)
search = pd.read_csv(results / "inner-search.csv")
ranking = pd.read_csv(results / "representation-ranking.csv")
kernel_checks = pd.read_csv(results / "quantum-kernel-checks.csv")
assert not metrics.duplicated(["regime", "budget", "seed", "model"]).any()
assert (metrics.phase == "classical").sum() == 200
assert len(predictions) == int(metrics.valid_rows.sum())
assert predictions.row_id.str.startswith("train_val:").all()
assert len(search) == len(metrics) * 3
assert complete["test_data_access"] is False and complete["qpu_calls"] == 0
assert kernel_checks.minimum_eigenvalue.min() >= -1e-8
assert complete["qiskit_checks"] == 2 * len(kernel_checks)
summary = metrics.groupby(["phase", "regime", "budget", "model"], sort=False).agg(validation_auroc_mean=("validation_auroc", "mean"), validation_auroc_seed_sd=("validation_auroc", "std"), validation_ap_mean=("validation_ap", "mean"), inner_auroc_mean=("inner_auroc", "mean"), valid_rows_mean=("valid_rows", "mean")).reset_index()
summary.to_csv(results / "validation-summary.csv", index=False)

# Compare paired predictions using a shared scaffold reweighting across seeds.
# Validation membership differs by seed, so bootstrapping each seed separately
# would fail to preserve dependence from overlapping molecules and scaffolds.
bootstrap_records = []
pair_checks = 0
for regime in config["regimes"]:
    for budget in config["training_budgets"]:
        block = predictions[(predictions.phase == "classical") & (predictions.regime == regime) & (predictions.budget == budget) & predictions.model.isin(["pca8_angle_rbf", "chem8_angle_rbf"])]
        scaffold_names = sorted(block.scaffold.unique())
        scaffold_index = {}
        for index, name in enumerate(scaffold_names):
            scaffold_index[name] = index
        rng = np.random.default_rng(20261126)
        weights = rng.multinomial(len(scaffold_names), np.full(len(scaffold_names), 1 / len(scaffold_names)), size=1000)
        seed_bootstrap = []
        seed_points = []
        for seed in config["seeds"]:
            pca = block[(block.seed == seed) & (block.model == "pca8_angle_rbf")].sort_values("row_id")
            chem = block[(block.seed == seed) & (block.model == "chem8_angle_rbf")].set_index("row_id").loc[pca.row_id]
            assert np.array_equal(pca.label.to_numpy(), chem.label.to_numpy())
            assert np.array_equal(pca.scaffold.to_numpy(), chem.scaffold.to_numpy())
            target = pca.label.to_numpy()
            scores = np.array([pca.score.to_numpy(), chem.score.to_numpy()])
            positive_scores, negative_scores = scores[:, target == 1], scores[:, target == 0]
            credit = (positive_scores[:, :, None] > negative_scores[:, None, :]).astype(float)
            credit += 0.5 * (positive_scores[:, :, None] == negative_scores[:, None, :])
            point = credit.mean(axis=(1, 2))
            for model_index in [0, 1]:
                assert np.isclose(point[model_index], roc_auc_score(target, scores[model_index]))
                pair_checks += 1
            cluster_indices = np.array([scaffold_index[name] for name in pca.scaffold])
            positive_weights = weights[:, cluster_indices[target == 1]]
            negative_weights = weights[:, cluster_indices[target == 0]]
            numerator = np.einsum("bp,mpn,bn->bm", positive_weights, credit, negative_weights, optimize=True)
            denominator = positive_weights.sum(axis=1) * negative_weights.sum(axis=1)
            values = np.divide(numerator, denominator[:, None], out=np.full(numerator.shape, np.nan), where=denominator[:, None] > 0)
            seed_bootstrap.append(values)
            seed_points.append(point)
        samples = np.stack(seed_bootstrap, axis=1)
        valid_resamples = np.isfinite(samples).all(axis=(1, 2))
        samples = samples[valid_resamples].mean(axis=1)
        deltas = samples[:, 1] - samples[:, 0]
        low, high = np.quantile(deltas, [0.025, 0.975])
        points = np.mean(seed_points, axis=0)
        bootstrap_records.append({"regime": regime, "budget": budget, "contrast": "chem8_angle_rbf_minus_pca8_angle_rbf", "validation_auroc_delta": points[1] - points[0], "conditional_cluster_ci_low": low, "conditional_cluster_ci_high": high, "valid_bootstrap_resamples": len(deltas), "validation_scaffold_pool": len(scaffold_names)})
pd.DataFrame(bootstrap_records).to_csv(results / "primary-feature-contrast.csv", index=False)

mapping_records = []
quantum_records = []
for regime in config["regimes"]:
    for budget in config["training_budgets"]:
        for representation in config["representations"]:
            bounded = metrics[(metrics.regime == regime) & (metrics.budget == budget) & (metrics.model == representation + "_angle_rbf")].set_index("seed")
            unbounded = metrics[(metrics.regime == regime) & (metrics.budget == budget) & (metrics.model == representation + "_standardized_rbf")].set_index("seed").loc[bounded.index]
            difference = bounded.validation_auroc - unbounded.validation_auroc
            mapping_records.append({"regime": regime, "budget": budget, "representation": representation, "angle_minus_standardized_mean": float(difference.mean()), "paired_seed_sd": float(difference.std())})
        selected_representations = [selection["selected_representation"]]
        if selection["selected_representation"] != "pca8":
            selected_representations.append("pca8")
        for representation in selected_representations:
            baseline = metrics[(metrics.regime == regime) & (metrics.budget == budget) & (metrics.model == representation + "_angle_rbf")].set_index("seed")
            for name in ["product", "entangled"]:
                quantum = metrics[(metrics.regime == regime) & (metrics.budget == budget) & (metrics.model == representation + "_quantum_" + name)].set_index("seed").loc[baseline.index]
                difference = quantum.validation_auroc - baseline.validation_auroc
                quantum_records.append({"regime": regime, "budget": budget, "representation": representation, "map": name, "quantum_minus_matched_rbf_mean": float(difference.mean()), "paired_seed_sd": float(difference.std())})
pd.DataFrame(mapping_records).to_csv(results / "mapping-comparison.csv", index=False)
pd.DataFrame(quantum_records).to_csv(results / "quantum-validation-contrasts.csv", index=False)

lines = ["# Validation-only feature study", "", "Development study run November 26, 2026. No new test-set structures, labels, predictions or outcome tables were read by the experiment or this summary. Earlier experiments already evaluated the official test set; this study does not make that set unseen again.", "", "## Decision", "", "Selected compact representation: **" + selection["selected_representation"] + "**, using the predeclared mean classical angle-RBF validation AUROC across all 20 settings. C was chosen inside training-only scaffold folds, not on the outer validation labels. The selection is development optimization and needs independent confirmation.", "", "| Representation | Mean validation AUROC over 20 settings | Setting SD |", "|---|---:|---:|"]
for row in ranking.itertuples():
    lines.append(f"| {row.representation} | {row.validation_auroc_mean:.3f} | {row.seed_setting_sd:.3f} |")
lines.extend(["", "![Feature representations](results/feature-validation/feature-comparison.png)", "", "## Descriptor definitions and protocol", "", "- chem4: molecular weight, calculated MolLogP, TPSA and net formal charge.", "- chem8: chem4 plus hydrogen-bond donors, hydrogen-bond acceptors, rotatable bonds and aromatic rings.", "- Molecular weight is in g/mol, TPSA in square angstroms, and formal charge is an integer charge on the provided structure. Formal charge is not a pKa model or physiological charge; calculated descriptors are not measured assays. Salts/charged forms are kept as originally supplied.", "- pca4/pca8: randomized PCA of the same 2048-bit radius-2 Morgan fingerprints used earlier. Every training fold fits its own PCA and scaler.", "- Each representation is tested with standardized RBF and arctan-bounded RBF. Gamma is derived only from training mapped-feature variance. A full-fingerprint RBF and a Tanimoto SVM provide strong classical controls.", "- Fixed 64/128 training subsets, two regimes and five saved seeds. Outer validation labels are additional: 66 original and 51–59 parent-clean rows. Three scaffold-grouped inner folds select C from 0.1/1/10 by mean raw-score AUROC. The outer validation set scores each fitted candidate once.", "- Parent-clean memberships inherit exclusions from the earlier test-structure audit; no new test input is accessed. Repeated outer validation across feature/circuit research remains development use, not independent validation.", "", "## Classical validation results", "", "AUROC mean ± sample SD across five overlapping split seeds. SD is descriptive, not a confidence interval. Validation sets differ by seed and are not independent. The ranking above combines regimes/budgets equally; it is not a pooled single holdout score.", ""])
classical_names = ["pca4_angle_rbf", "pca8_angle_rbf", "chem4_angle_rbf", "chem8_angle_rbf", "morgan_rbf", "morgan_tanimoto"]
for regime in config["regimes"]:
    lines.extend(["### " + regime, "", "| Model | 64 training | 128 training |", "|---|---:|---:|"])
    for name in classical_names:
        cells = []
        for budget in config["training_budgets"]:
            row = summary[(summary.regime == regime) & (summary.budget == budget) & (summary.model == name)].iloc[0]
            cells.append(f"{row.validation_auroc_mean:.3f} ± {row.validation_auroc_seed_sd:.3f}")
        lines.append("| " + name + " | " + " | ".join(cells) + " |")
    lines.append("")
lines.extend(["## Predeclared feature contrast", "", "chem8 angle-RBF minus pca8 angle-RBF. A shared scaffold-cluster reweighting preserves dependence across overlapping validation seeds. Intervals are conditional on fitted/tuned models, unadjusted, and omit training, search and representation-selection uncertainty. They are descriptive development evidence; they do not establish generalization or superiority of the selected winner.", "", "| Regime | Training | AUROC difference | Conditional 95% interval |", "|---|---:|---:|---:|"])
for row in pd.DataFrame(bootstrap_records).itertuples():
    lines.append(f"| {row.regime} | {row.budget} | {row.validation_auroc_delta:+.3f} | [{row.conditional_cluster_ci_low:+.3f}, {row.conditional_cluster_ci_high:+.3f}] |")
lines.extend(["", "## Mapping sensitivity", "", "The full standardized-versus-arctan results are in `mapping-comparison.csv`. A nonzero mapping difference can reflect distance distortion and C selection rather than loss from dimensional compression alone; it is not a quantum effect.", "", "## Fixed quantum maps after feature selection", "", "![Selected features and fixed quantum maps](results/feature-validation/selected-feature-quantum.png)", "", "After locking the classical feature selection, the previous product/entangled circuits were evaluated on that representation and the fixed PCA-8 reference. Their C values use the same training-only inner folds. These are post-selection development comparisons on reused validation labels. They do not provide independent confirmation of the selected feature set or a quantum advantage. No probability calibration, operating threshold tuning or QPU jobs were used in this feature study.", "", "| Regime | Training | Representation | Map | Quantum minus matched RBF AUROC | Paired seed SD |", "|---|---:|---|---|---:|---:|"])
for row in pd.DataFrame(quantum_records).itertuples():
    lines.append(f"| {row.regime} | {row.budget} | {row.representation} | {row.map} | {row.quantum_minus_matched_rbf_mean:+.3f} | {row.paired_seed_sd:.3f} |")
lines.extend(["", "## Reproduction and access boundary", "", "Run `run_feature_validation.py`, `summarize_feature_validation.py` and `plot_feature_validation.py` in a fresh project copy without existing feature-study results. The runner needs only `data/herg/train_val.csv`, saved `data/learning-curve-membership.csv`, non-outcome freeze metadata, the protocol and pinned environment. It does not load `test.csv`, the mixed audit-annotations table, or any previous prediction/outcome CSV. It protects its classical-selection freeze from overwrite.", "", "Exact input/source hashes and selection are in `classical-selection-freeze.json`. `run-complete.json` lists inputs and counts. Models and row-level validation predictions remain in ignored `data/`. Only aggregate results and code are shared. All figures use Times New Roman and the project RGB palette.", "", "Next evidence must come from a genuinely independent external or prospective holdout after the representation and circuit are locked. Do not use the already-seen test set to select further encodings.", "", "Descriptor implementation reference: https://www.rdkit.org/docs/GettingStartedInPython.html", ""])
global_means = metrics.groupby("model").validation_auroc.mean()
readout = "## Development readout\n\n"
readout += f"The selected chem8 representation scores {global_means['chem8_angle_rbf']:.3f} with angle-RBF, versus {global_means['pca8_angle_rbf']:.3f} for PCA-8 angle-RBF. The **unbounded standardized chem8 RBF is stronger at {global_means['chem8_standardized_rbf']:.3f}**; retaining this control prevents a quantum comparison from hiding a better classical mapping.\n\n"
readout += f"On chem8, the fixed entangled map averages {global_means['chem8_quantum_entangled']:.3f} and product map {global_means['chem8_quantum_product']:.3f}. Entanglement does not consistently beat matched chem8 RBF across regimes/budgets. These means aggregate the same 20 development settings and are not independent confirmation. The evidence supports changing the molecular representation, while the current quantum kernel still needs a stronger justification.\n\n## Descriptor definitions and protocol"
report_text = "\n".join(lines).replace("## Descriptor definitions and protocol", readout)
(root / "FEATURE_VALIDATION.md").write_text(report_text, encoding="utf-8")
verification = {"status": "passed", "classical_models": 200, "quantum_models": complete["quantum_models"], "validation_prediction_rows": len(predictions), "inner_candidates": len(search), "qiskit_checks": complete["qiskit_checks"], "kernel_blocks": len(kernel_checks), "independent_pairwise_auc_checks": pair_checks, "selected_representation": selection["selected_representation"], "new_test_data_access": False, "qpu_calls": 0}
(results / "verification.json").write_text(json.dumps(verification, indent=2), encoding="utf-8")
print(ranking.to_string(index=False))
print(pd.DataFrame(bootstrap_records).to_string(index=False))
print(pd.DataFrame(quantum_records).to_string(index=False))
print(json.dumps(verification, indent=2))
