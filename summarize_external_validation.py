import hashlib
import itertools
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

root = Path(__file__).resolve().parent
results = root / "results/external-validation"
local = root / "data/external-validation"
assert not (results / "external-summary.csv").exists(), "Preserve first external evaluation"
freeze = json.loads((results / "prediction-freeze.json").read_text())
assert hashlib.sha256((local / "predictions.csv").read_bytes()).hexdigest() == freeze["prediction_sha256"]
assert hashlib.sha256((results / "exploratory-amendment.json").read_bytes()).hexdigest() == freeze["amendment_sha256"]
amendment = json.loads((results / "exploratory-amendment.json").read_text())
for name, expected in amendment["files_sha256"].items():
    assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
preparation = json.loads((results / "preparation-freeze.json").read_text())
for name in ["data/external-validation/features.csv", "data/external-validation/quarantine/labels.csv"]:
    assert hashlib.sha256((root / name).read_bytes()).hexdigest() == preparation["output_sha256"][name]
predictions = pd.read_csv(local / "predictions.csv")
features = pd.read_csv(local / "features.csv").set_index("external_id")
# This is the first join of external outcomes to the frozen LeadGuard predictions.
labels = pd.read_csv(local / "quarantine/labels.csv").set_index("external_id").loc[features.index]
config = json.loads((root / "external_validation_protocol.json").read_text())
model_names = config["models"]["compare"]
per_seed = []
contrasts = []
bootstrap_checks = []
crosscheck_max_error = 0.0
rng = np.random.default_rng(20261126)
for cohort in ["primary", "secondary"]:
    selected = features.loc[features.primary] if cohort == "primary" else features
    y = labels.loc[selected.index, "label"].to_numpy(int)
    cluster_index, cluster_names = pd.factorize(selected.scaffold.fillna(""), sort=True)
    cluster_counts = rng.multinomial(len(cluster_names), np.full(len(cluster_names), 1 / len(cluster_names)), size=2000)
    weights = cluster_counts[:, cluster_index].astype(float)
    positive_total = weights @ y.astype(float)
    negative_total = weights @ (1 - y).astype(float)
    valid = (positive_total > 0) & (negative_total > 0)
    bootstrap_checks.append({"cohort": cohort, "clusters": len(cluster_names), "replicates": 2000, "valid_replicates": int(valid.sum()), "single_class_replicates": int((~valid).sum())})
    assert valid.sum() >= 1900
    # Same cluster weights across every setting, seed and model in this cohort.
    for regime in ["official", "parent_clean"]:
        for budget in [64, 128]:
            boot_by_model = {}
            point_by_model = {}
            for model in model_names:
                boot_seeds = []
                points = []
                for seed in [1, 2, 3, 4, 5]:
                    block = predictions[(predictions.regime == regime) & (predictions.budget == budget) & (predictions.seed == seed) & (predictions.model == model)].set_index("external_id").loc[selected.index]
                    scores = block.score.to_numpy()
                    auc = roc_auc_score(y, scores)
                    ap = average_precision_score(y, scores)
                    points.append(auc)
                    per_seed.append({"study_type": "exploratory_assay_transfer", "cohort": cohort, "regime": regime, "budget": budget, "seed": seed, "model": model, "rows": len(y), "positives": int(y.sum()), "prevalence": float(y.mean()), "auroc": auc, "average_precision": ap})
                    # Weighted Mann-Whitney AUROC, with half credit for score ties.
                    order = np.argsort(scores, kind="stable")
                    starts = np.r_[0, np.flatnonzero(np.diff(scores[order])) + 1]
                    ordered_weights = weights[:, order]
                    pos_groups = np.add.reduceat(ordered_weights * y[order][None, :], starts, axis=1)
                    neg_groups = np.add.reduceat(ordered_weights * (1 - y[order])[None, :], starts, axis=1)
                    numerator = np.sum(pos_groups * (np.cumsum(neg_groups, axis=1) - 0.5 * neg_groups), axis=1)
                    boot = numerator[valid] / (positive_total[valid] * negative_total[valid])
                    # Independent library checks of the weighted, tie-aware bootstrap calculation.
                    for index in np.flatnonzero(valid)[:3]:
                        expected = roc_auc_score(y, scores, sample_weight=weights[index])
                        actual = numerator[index] / (positive_total[index] * negative_total[index])
                        error = abs(expected - actual)
                        crosscheck_max_error = max(crosscheck_max_error, error)
                        assert error < 1e-12
                    boot_seeds.append(boot)
                boot_by_model[model] = np.mean(boot_seeds, axis=0)
                point_by_model[model] = float(np.mean(points))
            for first, second in itertools.combinations(model_names, 2):
                # Quantum minus classical for the two originally primary comparisons.
                left, right = second, first
                original_primary = cohort == "primary" and regime == "parent_clean" and budget == 128 and left == "chem8_quantum_entangled" and right in ["chem8_angle_rbf", "chem8_standardized_rbf"]
                confidence = 0.975 if original_primary else 0.95
                tail = (1 - confidence) / 2
                lower, upper = np.quantile(boot_by_model[left] - boot_by_model[right], [tail, 1 - tail])
                contrasts.append({"study_type": "exploratory_assay_transfer", "cohort": cohort, "regime": regime, "budget": budget, "left": left, "right": right, "mean_auroc_difference": point_by_model[left] - point_by_model[right], "ci_lower": lower, "ci_upper": upper, "interval_level": confidence, "originally_primary_comparison": original_primary, "confirmatory_claim_allowed": False})
table = pd.DataFrame(per_seed)
table.to_csv(results / "external-per-seed.csv", index=False)
summary = table.groupby(["cohort", "regime", "budget", "model"], sort=False).agg(auroc_mean=("auroc", "mean"), auroc_seed_sd=("auroc", "std"), ap_mean=("average_precision", "mean"), ap_seed_sd=("average_precision", "std"), rows=("rows", "first"), positives=("positives", "first"), prevalence=("prevalence", "first")).reset_index()
summary.to_csv(results / "external-summary.csv", index=False)
contrast_table = pd.DataFrame(contrasts)
contrast_table.to_csv(results / "external-contrasts.csv", index=False)
pd.DataFrame(bootstrap_checks).to_csv(results / "bootstrap-checks.csv", index=False)
verification = {"utc": datetime.now(timezone.utc).isoformat(), "study_type": "exploratory_assay_transfer", "passed": True, "individual_seed_metrics": len(table), "summary_rows": len(summary), "contrasts": len(contrast_table), "bootstrap_library_crosschecks": len(table) * 3, "bootstrap_max_absolute_error": crosscheck_max_error, "original_confirmatory_gate_passed": False, "prediction_freeze_sha256": hashlib.sha256((results / "prediction-freeze.json").read_bytes()).hexdigest(), "post_result_tuning": False, "qpu_calls": 0}
(results / "evaluation-verification.json").write_text(json.dumps(verification, indent=2), encoding="utf-8")
print(summary[(summary.cohort == "primary") & (summary.regime == "parent_clean") & (summary.budget == 128)].to_string(index=False))
print(contrast_table[contrast_table.originally_primary_comparison].to_string(index=False))
print(json.dumps(verification, indent=2))
