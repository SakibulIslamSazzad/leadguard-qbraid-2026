import hashlib
import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from rdkit import Chem
from rdkit.Chem.Scaffolds import MurckoScaffold
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.metrics.pairwise import rbf_kernel
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from threadpoolctl import threadpool_limits

root = Path(__file__).resolve().parent
results = root / "results/walk-validation"
local = root / "data/walk-validation"
assert not (results / "run-complete.json").exists(), "Preserve completed results"
assert not (local / "validation-predictions.csv").exists(), "Preserve predictions"
freeze = json.loads((results / "protocol-freeze.json").read_text())
for name, expected in freeze["input_sha256"].items():
    assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
verification = json.loads((results / "feature-verification.json").read_text())
for name, expected in verification["cache_sha256"].items():
    assert hashlib.sha256((local / name).read_bytes()).hexdigest() == expected
config = json.loads((root / "walk_validation_protocol.json").read_text())
threadpool_limits(limits=1)
started = time.perf_counter()
frame = pd.read_csv(root / "data/herg/train_val.csv")
frame["row_id"] = "train_val:" + frame.index.astype(str)
frame["scaffold"] = [MurckoScaffold.MurckoScaffoldSmiles(mol=Chem.MolFromSmiles(s), includeChirality=False) for s in frame.Drug]
labels = frame.Y.to_numpy(int)
membership = pd.read_csv(root / "data/learning-curve-membership.csv", dtype={"budget": str})
features = np.load(local / "walk-features.npz")
wl = np.load(local / "wl-kernels.npz")
old_choices = pd.read_csv(root / "results/feature-validation/validation-per-seed.csv")
old_predictions = pd.read_csv(root / "data/feature-validation-predictions.csv")
models_folder = local / "models"
models_folder.mkdir(exist_ok=True)
choices = []
search = []
predictions = []
kernel_checks = []
candidate_count = 0
for regime in config["regimes"]:
    for budget in config["budgets"]:
        for seed in config["seeds"]:
            split = membership[(membership.regime == regime) & (membership.budget == str(budget)) & (membership.seed == seed)]
            train = frame.index[frame.row_id.isin(split.loc[split.partition == "train", "row_id"])].to_numpy()
            valid = frame.index[frame.row_id.isin(split.loc[split.partition == "valid", "row_id"])].to_numpy()
            assert len(train) == budget and not set(frame.iloc[train].scaffold) & set(frame.iloc[valid].scaffold)
            inner = list(StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=seed).split(features["base"][train], labels[train], groups=frame.iloc[train].scaffold))
            for fit, held in inner:
                assert len(np.unique(labels[train[fit]])) == len(np.unique(labels[train[held]])) == 2
                assert not set(frame.iloc[train[fit]].scaffold) & set(frame.iloc[train[held]].scaffold)
            for model in config["walk_models"] + ["wl_subtree"]:
                best = -np.inf
                options = list(config["time_profiles"]) if model != "wl_subtree" else list(range(4))
                for option in options:
                    if model != "wl_subtree":
                        kind = "quantum" if model.startswith("quantum") else "diffusion"
                        indices = [list(features["times"]).index(t) for t in config["time_profiles"][option]]
                        x = np.concatenate([features["base"], features[kind][:, indices].reshape(len(frame), -1)], axis=1)
                        if "chem8" in model:
                            x = np.concatenate([x, features["chemical"]], axis=1)
                    blocks = []
                    for fit, held in inner:
                        fit_rows, held_rows = train[fit], train[held]
                        if model == "wl_subtree":
                            matrix = wl["h" + str(option)]
                            train_kernel = matrix[np.ix_(fit_rows, fit_rows)]
                            held_kernel = matrix[np.ix_(held_rows, fit_rows)]
                        else:
                            scaler = StandardScaler()
                            fit_x = scaler.fit_transform(x[fit_rows])
                            held_x = scaler.transform(x[held_rows])
                            gamma = 1 / (fit_x.shape[1] * fit_x.var())
                            train_kernel = rbf_kernel(fit_x, gamma=gamma)
                            held_kernel = rbf_kernel(held_x, fit_x, gamma=gamma)
                        blocks.append((fit_rows, held_rows, train_kernel, held_kernel))
                    for c in [0.1, 1.0, 10.0]:
                        scores = []
                        for fit_rows, held_rows, train_kernel, held_kernel in blocks:
                            estimator = SVC(C=c, kernel="precomputed", class_weight="balanced", random_state=seed)
                            estimator.fit(train_kernel, labels[fit_rows])
                            scores.append(roc_auc_score(labels[held_rows], estimator.decision_function(held_kernel)))
                        mean = float(np.mean(scores))
                        search.append({"regime": regime, "budget": budget, "seed": seed, "model": model, "option": option, "C": c, "inner_auroc": mean})
                        candidate_count += 1
                        if mean > best:
                            best, best_option, best_c = mean, option, c
                if model == "wl_subtree":
                    matrix = wl["h" + str(best_option)]
                    train_kernel = matrix[np.ix_(train, train)]
                    valid_kernel = matrix[np.ix_(valid, train)]
                    preparation = {"depth": best_option}
                else:
                    kind = "quantum" if model.startswith("quantum") else "diffusion"
                    indices = [list(features["times"]).index(t) for t in config["time_profiles"][best_option]]
                    x = np.concatenate([features["base"], features[kind][:, indices].reshape(len(frame), -1)], axis=1)
                    if "chem8" in model:
                        x = np.concatenate([x, features["chemical"]], axis=1)
                    scaler = StandardScaler()
                    fit_x = scaler.fit_transform(x[train])
                    valid_x = scaler.transform(x[valid])
                    gamma = 1 / (fit_x.shape[1] * fit_x.var())
                    train_kernel = rbf_kernel(fit_x, gamma=gamma)
                    valid_kernel = rbf_kernel(valid_x, fit_x, gamma=gamma)
                    preparation = {"profile": best_option, "scaler": scaler, "gamma": gamma, "train_features": fit_x}
                minimum = float(np.linalg.eigvalsh(train_kernel).min())
                assert minimum > -1e-8 and np.allclose(train_kernel, train_kernel.T) and np.isfinite(valid_kernel).all()
                kernel_checks.append({"regime": regime, "budget": budget, "seed": seed, "model": model, "minimum_eigenvalue": minimum})
                estimator = SVC(C=best_c, kernel="precomputed", class_weight="balanced", random_state=seed)
                estimator.fit(train_kernel, labels[train])
                output = estimator.decision_function(valid_kernel)
                choices.append({"regime": regime, "budget": budget, "seed": seed, "model": model, "option": best_option, "C": best_c, "inner_auroc": best, "validation_auroc": roc_auc_score(labels[valid], output), "validation_ap": average_precision_score(labels[valid], output), "train_rows": len(train), "valid_rows": len(valid), "reused_control": False})
                joblib.dump({"estimator": estimator, "preparation": preparation, "train_indices": train, "protocol_sha256": freeze["input_sha256"]["walk_validation_protocol.json"]}, models_folder / (regime + "_" + str(budget) + "_" + str(seed) + "_" + model + ".joblib"))
                for index, score in zip(valid, output):
                    predictions.append({"regime": regime, "budget": budget, "seed": seed, "model": model, "row_id": frame.iloc[index].row_id, "scaffold": frame.iloc[index].scaffold, "label": int(labels[index]), "score": float(score)})
            for model in config["retained_controls"]:
                prior = old_choices[(old_choices.regime == regime) & (old_choices.budget == budget) & (old_choices.seed == seed) & (old_choices.model == model)]
                previous = old_predictions[(old_predictions.regime == regime) & (old_predictions.budget == budget) & (old_predictions.seed == seed) & (old_predictions.model == model)].set_index("row_id").loc[frame.iloc[valid].row_id]
                assert len(prior) == 1 and len(previous) == len(valid)
                assert np.array_equal(previous.label.to_numpy(), labels[valid])
                score = previous.score.to_numpy()
                assert np.isclose(roc_auc_score(labels[valid], score), prior.validation_auroc.iloc[0])
                choices.append({"regime": regime, "budget": budget, "seed": seed, "model": model, "option": "previous_training_only_C", "C": prior.C.iloc[0], "inner_auroc": prior.inner_auroc.iloc[0], "validation_auroc": prior.validation_auroc.iloc[0], "validation_ap": prior.validation_ap.iloc[0], "train_rows": len(train), "valid_rows": len(valid), "reused_control": True})
                for index, value in zip(valid, score):
                    predictions.append({"regime": regime, "budget": budget, "seed": seed, "model": model, "row_id": frame.iloc[index].row_id, "scaffold": frame.iloc[index].scaffold, "label": int(labels[index]), "score": float(value)})
            print(regime, budget, seed, "five graph models tuned on training only; three controls verified", flush=True)
pd.DataFrame(choices).to_csv(results / "validation-per-seed.csv", index=False)
pd.DataFrame(search).to_csv(results / "inner-search.csv", index=False)
pd.DataFrame(kernel_checks).to_csv(results / "kernel-checks.csv", index=False)
pd.DataFrame(predictions).to_csv(local / "validation-predictions.csv", index=False)
assert len(choices) == 160 and len(kernel_checks) == 100 and candidate_count == 960
complete = {"seconds": time.perf_counter() - started, "model_settings": len(choices), "new_graph_fits": 100, "reused_controls": 60, "candidate_settings": candidate_count, "inner_fold_fits": candidate_count * 3, "validation_prediction_rows": len(predictions), "external_data_access": False, "original_test_data_access": False, "qpu_calls": 0, "output_sha256": {}}
for name in ["results/walk-validation/validation-per-seed.csv", "results/walk-validation/inner-search.csv", "results/walk-validation/kernel-checks.csv", "data/walk-validation/validation-predictions.csv"]:
    complete["output_sha256"][name] = hashlib.sha256((root / name).read_bytes()).hexdigest()
(results / "run-complete.json").write_text(json.dumps(complete, indent=2), encoding="utf-8")
print(json.dumps(complete, indent=2))
