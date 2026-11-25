import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from rdkit import Chem, DataStructs
from rdkit.Chem import rdFingerprintGenerator
from sklearn.calibration import CalibratedClassifierCV
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, confusion_matrix, log_loss, roc_auc_score, roc_curve
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from threadpoolctl import threadpool_limits

root = Path(__file__).resolve().parent
data = root / "data"
results = root / "results"
models_path = data / "models"
models_path.mkdir(exist_ok=True)
config_bytes = (root / "baseline_protocol.json").read_bytes()
config = json.loads(config_bytes)
protocol_hash = hashlib.sha256(config_bytes).hexdigest()
frozen_path = results / "baseline-freeze.json"
assert not frozen_path.exists(), "Existing frozen run: preserve it before starting another experiment"
threadpool_limits(limits=1)

frame = pd.read_csv(data / "audit_annotations.csv", keep_default_na=False)
membership = pd.read_csv(data / "split_membership.csv")
assert len(frame) == 655 and frame.valid_smiles.all()
test_indices = np.flatnonzero(frame.partition == "test")
test_parent_keys = set(frame.iloc[test_indices].neutral_parent)
generator = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
fingerprints = []
for smiles in frame.Drug:
    fingerprints.append(generator.GetFingerprint(Chem.MolFromSmiles(smiles)))
features = np.zeros((len(frame), 2048), dtype=np.float64)
for index, fingerprint in enumerate(fingerprints):
    DataStructs.ConvertToNumpyArray(fingerprint, features[index])
tanimoto = np.zeros((len(frame), len(frame)))
for index, fingerprint in enumerate(fingerprints):
    tanimoto[index] = DataStructs.BulkTanimotoSimilarity(fingerprint, fingerprints)
labels = frame.Y.to_numpy(dtype=int)
fit_records = []
candidates = []
cleaning_records = []
run_start = time.perf_counter()

# Stage 1: all training, calibration, validation and model selection.
# Test labels and model test predictions are not accessed in this stage.
for regime in config["regimes"]:
    for seed in config["seeds"]:
        split = membership[membership.seed == seed]
        train = frame[frame.row_id.isin(split.loc[split.partition == "train", "row_id"])].copy()
        valid = frame[frame.row_id.isin(split.loc[split.partition == "valid", "row_id"])].copy()
        # Restore the official splitter's row order for repeatable fits.
        train = train.set_index("row_id").loc[split.loc[split.partition == "train", "row_id"]].reset_index()
        valid = valid.set_index("row_id").loc[split.loc[split.partition == "valid", "row_id"]].reset_index()
        if regime == "parent_clean":
            valid = valid[~valid.neutral_parent.isin(test_parent_keys)]
            conflicting = valid.groupby("neutral_parent").Y.nunique()
            valid = valid[~valid.neutral_parent.isin(conflicting[conflicting > 1].index)]
            valid = valid.drop_duplicates("neutral_parent", keep="first")
            excluded = test_parent_keys | set(valid.neutral_parent)
            train = train[~train.neutral_parent.isin(excluded)]
            conflicting = train.groupby("neutral_parent").Y.nunique()
            train = train[~train.neutral_parent.isin(conflicting[conflicting > 1].index)]
            train = train.drop_duplicates("neutral_parent", keep="first")
            assert not (set(train.neutral_parent) & excluded)
        train_indices = frame.index[frame.row_id.isin(train.row_id)].to_numpy()
        valid_indices = frame.index[frame.row_id.isin(valid.row_id)].to_numpy()
        # Use a shared stable frame order for features, labels and saved membership.
        train, valid = frame.iloc[train_indices], frame.iloc[valid_indices]
        assert train.Y.nunique() == valid.Y.nunique() == 2
        assert not (set(train.scaffold) & set(valid.scaffold))
        inner = list(StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=seed).split(features[train_indices], labels[train_indices], groups=train.scaffold))
        for inner_train, inner_valid in inner:
            assert len(np.unique(labels[train_indices][inner_train])) == 2
            assert len(np.unique(labels[train_indices][inner_valid])) == 2
            assert not (set(train.iloc[inner_train].scaffold) & set(train.iloc[inner_valid].scaffold))
        cleaning_records.append({"regime": regime, "seed": seed, "train_rows": len(train), "valid_rows": len(valid), "train_positive": int(train.Y.sum()), "valid_positive": int(valid.Y.sum())})

        for name in config["models"]:
            model_start = time.perf_counter()
            best_auc = -np.inf
            best_parameter = None
            for candidate_index in range(3):
                value = config["C_grid"][candidate_index]
                if name == "morgan_logistic":
                    estimator = LogisticRegression(C=value, class_weight="balanced", max_iter=3000, random_state=seed)
                elif name == "morgan_random_forest":
                    value = config["forest_min_samples_leaf_grid"][candidate_index]
                    estimator = RandomForestClassifier(n_estimators=config["forest_trees"], min_samples_leaf=value, class_weight="balanced", max_features="sqrt", random_state=seed, n_jobs=1)
                elif name == "morgan_tanimoto_svm":
                    estimator = SVC(C=value, kernel="precomputed", class_weight="balanced", random_state=seed)
                else:
                    estimator = SVC(C=value, kernel="rbf", gamma="scale", class_weight="balanced", random_state=seed)
                    if name.startswith("pca"):
                        dimensions = 4 if name.startswith("pca4") else 8
                        estimator = make_pipeline(PCA(n_components=dimensions, svd_solver="randomized", random_state=seed), StandardScaler(), estimator)
                if name == "morgan_tanimoto_svm":
                    x_train = tanimoto[np.ix_(train_indices, train_indices)]
                    x_valid = tanimoto[np.ix_(valid_indices, train_indices)]
                else:
                    x_train, x_valid = features[train_indices], features[valid_indices]
                estimator.fit(x_train, labels[train_indices])
                if hasattr(estimator, "decision_function"):
                    valid_score = estimator.decision_function(x_valid)
                else:
                    valid_score = estimator.predict_proba(x_valid)[:, 1]
                auc = roc_auc_score(labels[valid_indices], valid_score)
                candidates.append({"regime": regime, "seed": seed, "model": name, "candidate": candidate_index, "parameter_value": value, "validation_auroc": auc})
                if auc > best_auc:
                    best_auc = auc
                    best_parameter = value
                    best_estimator = estimator

            # Framework requires an estimator callable; no project helper functions.
            calibrated = CalibratedClassifierCV(best_estimator, method="sigmoid", cv=inner, ensemble=False, n_jobs=1)
            calibrated.fit(x_train, labels[train_indices])
            valid_probability = calibrated.predict_proba(x_valid)[:, 1]
            fpr, tpr, thresholds = roc_curve(labels[valid_indices], valid_probability)
            threshold = float(thresholds[np.flatnonzero(tpr >= 0.90)[0]])
            assert np.isfinite(threshold)
            model_file = regime + "_" + str(seed) + "_" + name + ".joblib"
            joblib.dump({"model": calibrated, "train_indices": train_indices, "valid_indices": valid_indices, "threshold": threshold, "protocol_sha256": protocol_hash}, models_path / model_file)
            elapsed = time.perf_counter() - model_start
            record = {"regime": regime, "seed": seed, "model": name, "parameter_value": best_parameter, "validation_auroc_selection": float(best_auc), "validation_auroc_calibrated": float(roc_auc_score(labels[valid_indices], valid_probability)), "threshold_90pct_validation_sensitivity": threshold, "train_rows": len(train), "valid_rows": len(valid), "fit_seconds": elapsed, "model_file": model_file}
            fit_records.append(record)
            print(regime, seed, name, "validation AUROC", round(best_auc, 4), "seconds", round(elapsed, 2), flush=True)

pd.DataFrame(candidates).to_csv(results / "validation-candidates.csv", index=False)
pd.DataFrame(cleaning_records).to_csv(results / "training-sizes.csv", index=False)
pd.DataFrame(fit_records).to_csv(results / "frozen-model-choices.csv", index=False)
freeze = {"utc": datetime.now(timezone.utc).isoformat(), "protocol_sha256": protocol_hash, "model_count": len(fit_records), "choices_sha256": hashlib.sha256((results / "frozen-model-choices.csv").read_bytes()).hexdigest(), "statement": "All model choices and thresholds frozen before test predictions and metrics", "source_hashes": {}}
for filename in ["run_baselines.py", "audit_dataset.py", "requirements-lock.txt"]:
    freeze["source_hashes"][filename] = hashlib.sha256((root / filename).read_bytes()).hexdigest()
frozen_path.write_text(json.dumps(freeze, indent=2), encoding="utf-8")

# Stage 2: evaluate each frozen model once on the official test rows.
metric_records = []
prediction_records = []
for record in fit_records:
    artifact = joblib.load(models_path / record["model_file"])
    train_indices = artifact["train_indices"]
    if record["model"] == "morgan_tanimoto_svm":
        x_test = tanimoto[np.ix_(test_indices, train_indices)]
    else:
        x_test = features[test_indices]
    probability = artifact["model"].predict_proba(x_test)[:, 1]
    y_test = labels[test_indices]
    predicted = (probability >= artifact["threshold"]).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_test, predicted, labels=[0, 1]).ravel()
    metrics = dict(record)
    metrics.update({"test_auroc": roc_auc_score(y_test, probability), "test_average_precision": average_precision_score(y_test, probability), "test_brier": brier_score_loss(y_test, probability), "test_log_loss": log_loss(y_test, probability), "test_sensitivity": tp / (tp + fn), "test_specificity": tn / (tn + fp), "test_false_negative_rate": fn / (tp + fn), "test_flagged_fraction": float(predicted.mean()), "test_tp": int(tp), "test_fn": int(fn), "test_tn": int(tn), "test_fp": int(fp)})
    metric_records.append(metrics)
    for offset, index in enumerate(test_indices):
        prediction_records.append({"regime": record["regime"], "seed": record["seed"], "model": record["model"], "row_id": frame.iloc[index].row_id, "label": int(y_test[offset]), "probability": float(probability[offset]), "flagged": int(predicted[offset]), "scaffold": frame.iloc[index].scaffold})
metrics = pd.DataFrame(metric_records)
metrics.to_csv(results / "baseline-per-seed.csv", index=False)
# Structure-level prediction details remain local with the data.
pd.DataFrame(prediction_records).to_csv(data / "baseline-test-predictions.csv", index=False)
summary = metrics.groupby(["regime", "model"], sort=False).agg(auroc_mean=("test_auroc", "mean"), auroc_seed_sd=("test_auroc", "std"), average_precision_mean=("test_average_precision", "mean"), brier_mean=("test_brier", "mean"), sensitivity_mean=("test_sensitivity", "mean"), specificity_mean=("test_specificity", "mean"), flagged_fraction_mean=("test_flagged_fraction", "mean"), fit_seconds_mean=("fit_seconds", "mean")).reset_index()
summary.to_csv(results / "baseline-summary.csv", index=False)
(results / "run-complete.json").write_text(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), "total_seconds": time.perf_counter() - run_start, "protocol_sha256": protocol_hash, "rows_evaluated_per_model": len(test_indices), "models_evaluated": len(metric_records)}, indent=2), encoding="utf-8")
print(summary.to_string(index=False))
