"""Run only with --execute after implementation freeze; --synthetic uses a separate fixture."""
import argparse
import hashlib
import json
import runpy
import subprocess
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import rankdata
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score
from sklearn.model_selection import StratifiedGroupKFold
from threadpoolctl import threadpool_limits

parser = argparse.ArgumentParser()
parser.add_argument("--execute", action="store_true")
parser.add_argument("--synthetic", type=Path)
args = parser.parse_args()
assert args.execute or args.synthetic, "Explicit --execute is required; default performs no fitting"
root = Path(__file__).resolve().parent
config = json.loads((root / "active_learning_protocol.json").read_text())
if args.synthetic:
    source = args.synthetic.resolve()
    assert json.loads((source / "SYNTHETIC.json").read_text())["synthetic"] is True
    seeds, trees = [1], 10
    destination = source / "run"
else:
    source = root / "data/study-partitions-v1"
    frozen = json.loads((root / "results/active-learning-v1/implementation-freeze.json").read_text())
    for name, expected in frozen["sha256"].items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
    seeds, trees = config["data"]["seeds"], 500
    destination = root / "data/active-learning-v1/run"
assert not (destination / "predictions-freeze.json").exists(), "Preserve completed predictions"
destination.mkdir(parents=True, exist_ok=True)
threadpool_limits(limits=1)
started = time.perf_counter()
feature_context = None
feature_seconds = 0
predictions, tuning, checkpoints, acquisitions, audit = [], [], [], [], []
for seed in seeds:
    frame = pd.read_csv(source / f"seed-{seed}-structures.csv", keep_default_na=False)
    assert frame.candidate_id.is_unique
    current_ids = frame.candidate_id.tolist()
    if feature_context is None:
        feature_tick = time.perf_counter()
        feature_context = runpy.run_path(str(root / "al_features.py"), init_globals={"frame": frame})
        feature_seconds = time.perf_counter() - feature_tick
        feature_ids = current_ids
    assert feature_ids == current_ids, "Feature row alignment changed"
    shared = {"features": feature_context["features"], "wl": feature_context["wl"], "tanimoto": feature_context["tanimoto"], "trees": trees, "seed": seed}
    initial = np.flatnonzero(frame.partition.eq("initial_train"))
    calibration = np.flatnonzero(frame.partition.eq("calibration"))
    test = np.flatnonzero(frame.partition.eq("test"))
    initial_pool = np.flatnonzero(frame.partition.eq("pool"))
    assert len(initial) == 64 and len(calibration) == 32
    request = {"seed": seed, "role": "initial", "candidate_ids": frame.iloc[np.r_[initial, calibration]].candidate_id.tolist()}
    request_path = destination / f"seed-{seed}-initial-request.json"
    payload = json.dumps(request, indent=2)
    if request_path.exists():
        assert request_path.read_text() == payload
    else:
        request_path.write_text(payload)
    response = subprocess.run([sys.executable, str(root / "al_label_broker.py"), str(source), str(request_path)], capture_output=True, text=True, check=True)
    revealed = json.loads(response.stdout)
    initial_labels = revealed["labels"]
    audit.append({"seed": seed, "role": "initial", "request_sha256": revealed["request_sha256"]})
    for arm in config["arms"]:
        arm_id, model, policy = arm["id"], arm["model"], arm["policy"]
        train = initial.copy()
        pool = initial_pool.copy()
        known = dict(initial_labels)
        for step, budget in enumerate([96, 128, 160]):
            tick = time.perf_counter()
            y = np.array([known[candidate] for candidate in frame.iloc[train].candidate_id])
            cy = np.array([known[candidate] for candidate in frame.iloc[calibration].candidate_id])
            fallback = None
            fit_count = 0
            folds = []
            if len(np.unique(y)) == 2:
                for fold_count in [3, 2]:
                    possible = list(StratifiedGroupKFold(n_splits=fold_count, shuffle=True, random_state=seed).split(train, y, frame.iloc[train].component))
                    valid = True
                    for fit, held in possible:
                        if len(np.unique(y[fit])) != 2 or len(np.unique(y[held])) != 2:
                            valid = False
                        assert not set(frame.iloc[train[fit]].component) & set(frame.iloc[train[held]].component)
                    if valid:
                        folds = possible
                        break
                if not folds:
                    fallback = "no_valid_grouped_cv_first_candidate"
            candidates = []
            options = [0]
            if model in ["quantum_mix", "diffusion_mix"]:
                options = [0, 0.25, 0.5, 1]
            if model == "wl":
                options = [0, 1, 2, 3]
            if model == "rf":
                candidates = [(leaf, 1) for leaf in [1, 3, 5]]
            else:
                candidates = [(option, c) for option in options for c in [0.1, 1, 10]]
            best_value = -np.inf
            best_option, best_c = candidates[0]
            if folds:
                for option, c in candidates:
                    fold_ap = []
                    for fold_index, (fit, held) in enumerate(folds):
                        context = dict(shared, model=model, option=option, c=c, fit_rows=train[fit], fit_labels=y[fit], score_rows=train[held])
                        result = runpy.run_path(str(root / "al_fit_step.py"), init_globals=context)
                        fit_count += 1
                        value = average_precision_score(y[held], result["scores"])
                        fold_ap.append(value)
                        tuning.append({"seed": seed, "arm": arm_id, "budget": budget, "option": option, "C": c, "fold": fold_index, "ap": value, "minimum_eigenvalue": result["minimum_eigenvalue"]})
                    mean = float(np.mean(fold_ap))
                    if mean > best_value:
                        best_value, best_option, best_c = mean, option, c
            if len(np.unique(y)) == 1:
                fallback = "single_class_training"
                probabilities = np.full(len(frame), (y.sum() + 1) / (len(y) + 2))
            else:
                context = dict(shared, model=model, option=best_option, c=best_c, fit_rows=train, fit_labels=y, score_rows=np.arange(len(frame)))
                result = runpy.run_path(str(root / "al_fit_step.py"), init_globals=context)
                fit_count += 1
                raw = result["scores"]
                location = raw[train].mean()
                scale = raw[train].std()
                if scale < 1e-12:
                    scale = 1
                standardized = ((raw - location) / scale).reshape(-1, 1)
                if len(np.unique(cy)) < 2:
                    probabilities = np.full(len(frame), (cy.sum() + 1) / (len(cy) + 2))
                    fallback = "single_class_calibration"
                else:
                    try:
                        with warnings.catch_warnings():
                            warnings.simplefilter("error", ConvergenceWarning)
                            calibrator = LogisticRegression(C=1, solver="lbfgs", max_iter=1000, class_weight=None)
                            calibrator.fit(standardized[calibration], cy)
                        probabilities = calibrator.predict_proba(standardized)[:, 1]
                    except (ValueError, ConvergenceWarning, FloatingPointError):
                        probabilities = np.full(len(frame), (cy.sum() + 1) / (len(cy) + 2))
                        fallback = "calibration_fit_failed"
            assert np.isfinite(probabilities).all() and ((probabilities >= 0) & (probabilities <= 1)).all()
            for index in test:
                predictions.append({"arm": arm_id, "seed": seed, "budget": budget, "candidate_id": frame.iloc[index].candidate_id, "p": float(probabilities[index])})
            checkpoints.append({"arm": arm_id, "seed": seed, "budget": budget, "training_n": len(train), "calibration_n": len(calibration), "option": best_option, "C": best_c, "inner_ap": best_value if np.isfinite(best_value) else None, "fallback": fallback, "fit_count": fit_count, "seconds": time.perf_counter() - tick})
            print(seed, arm_id, budget, "checkpoint complete; test labels unavailable", flush=True)
            if step == 2:
                continue
            selected = []
            batch = step + 1
            tie_keys = {}
            for index in pool:
                token = f"al-v1|{seed}|{batch}|{frame.iloc[index].candidate_id}"
                tie_keys[index] = (hashlib.sha256(token.encode()).hexdigest(), frame.iloc[index].candidate_id)
            if policy == "random":
                ordered = []
                for index in pool:
                    token = f"al-v1-random|{seed}|{frame.iloc[index].candidate_id}"
                    ordered.append((hashlib.sha256(token.encode()).hexdigest(), frame.iloc[index].candidate_id, int(index)))
                selected = [item[2] for item in sorted(ordered)[:32]]
            else:
                uncertainty = 1 - abs(2 * probabilities[pool] - 1)
                ranks = (rankdata(uncertainty, method="average") - 1) / max(1, len(pool) - 1)
                distance = 1 - shared["tanimoto"][np.ix_(pool, np.r_[train, calibration])].max(axis=1)
                for position in range(32):
                    scores = distance.copy() if policy == "diversity" else 0.5 * ranks + 0.5 * distance
                    scores[np.isin(pool, selected)] = -np.inf
                    ties = np.flatnonzero(scores == scores.max())
                    ranked_ties = sorted((tie_keys[int(pool[i])], int(pool[i])) for i in ties)
                    chosen = ranked_ties[0][1]
                    selected.append(chosen)
                    distance = np.minimum(distance, 1 - shared["tanimoto"][pool, chosen])
            assert len(selected) == len(set(selected)) == 32
            assert set(selected).issubset(pool)
            request = {"seed": seed, "role": "acquisition", "arm": arm_id, "batch": batch, "candidate_ids": frame.iloc[selected].candidate_id.tolist()}
            request_path = destination / f"{arm_id}-seed-{seed}-batch-{batch}-request.json"
            payload = json.dumps(request, indent=2)
            if request_path.exists():
                assert request_path.read_text() == payload, "Resume changed acquisition"
            else:
                request_path.write_text(payload)
            response = subprocess.run([sys.executable, str(root / "al_label_broker.py"), str(source), str(request_path)], capture_output=True, text=True, check=True)
            revealed = json.loads(response.stdout)
            known.update(revealed["labels"])
            audit.append({"seed": seed, "arm": arm_id, "role": "acquisition", "batch": batch, "request_sha256": revealed["request_sha256"]})
            for rank, index in enumerate(selected):
                acquisitions.append({"arm": arm_id, "seed": seed, "batch": batch, "rank": rank, "candidate_id": frame.iloc[index].candidate_id})
            train = np.r_[train, selected]
            pool = pool[~np.isin(pool, selected)]

prediction_frame = pd.DataFrame(predictions)
assert not prediction_frame.duplicated(["arm", "seed", "budget", "candidate_id"]).any()
assert len(prediction_frame) == len(config["arms"]) * len(seeds) * 3 * len(test)
pd.DataFrame(tuning).to_csv(destination / "tuning.csv", index=False)
pd.DataFrame(checkpoints).to_csv(destination / "checkpoints.csv", index=False)
pd.DataFrame(acquisitions).to_csv(destination / "acquisitions.csv", index=False)
prediction_frame.to_csv(destination / "test-predictions.csv", index=False)
(destination / "label-access-log.json").write_text(json.dumps(audit, indent=2))
hashes = {}
for path in sorted(destination.iterdir()):
    if path.is_file():
        hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
feature_storage = feature_context["tanimoto"].nbytes
for value in feature_context["features"].values():
    feature_storage += value.nbytes
for value in feature_context["wl"].values():
    feature_storage += value.data.nbytes + value.indices.nbytes + value.indptr.nbytes
manifest = {"synthetic": bool(args.synthetic), "seconds": time.perf_counter() - started, "feature_seconds": feature_seconds, "feature_storage_bytes": int(feature_storage), "memory_scope": "resident feature arrays and sparse WL matrices only; excludes transient solver memory, Python objects and process RSS", "seeds": seeds, "rows": len(prediction_frame), "test_metrics_computed": False, "test_labels_returned_by_broker": False, "maximum_atoms": max(feature_context["graph_sizes"]), "sha256": hashes}
(destination / "predictions-freeze.json").write_text(json.dumps(manifest, indent=2))
print(json.dumps({"prediction_rows": len(prediction_frame), "synthetic": bool(args.synthetic), "seconds": manifest["seconds"]}, indent=2))
