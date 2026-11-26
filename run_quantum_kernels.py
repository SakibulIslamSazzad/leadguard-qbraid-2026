import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from rdkit import Chem, DataStructs
from rdkit.Chem import rdFingerprintGenerator
from sklearn.decomposition import PCA
from sklearn.kernel_approximation import RBFSampler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, confusion_matrix, roc_auc_score, roc_curve
from sklearn.metrics.pairwise import rbf_kernel
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from threadpoolctl import threadpool_limits

root = Path(__file__).resolve().parent
data = root / "data"
results = root / "results/quantum-kernels"
results.mkdir(parents=True, exist_ok=True)
artifacts = data / "quantum-kernel-models"
artifacts.mkdir(exist_ok=True)
freeze_path = results / "quantum-freeze.json"
assert not freeze_path.exists(), "Preserve frozen quantum results before a new run"
config_bytes = (root / "quantum_kernel_protocol.json").read_bytes()
config = json.loads(config_bytes)
protocol_hash = hashlib.sha256(config_bytes).hexdigest()
threadpool_limits(limits=1)
started = time.perf_counter()

previous = json.loads((root / "results/learning-curves/learning-curve-freeze.json").read_text(encoding="utf-8"))
assert hashlib.sha256((root / "learning_curve_protocol.json").read_bytes()).hexdigest() == previous["protocol_sha256"]
assert hashlib.sha256((data / "learning-curve-membership.csv").read_bytes()).hexdigest() == previous["subset_membership_sha256"]
assert hashlib.sha256((root / "results/learning-curves/frozen-model-choices.csv").read_bytes()).hexdigest() == previous["choices_sha256"]
for filename, digest in previous["source_hashes"].items():
    assert hashlib.sha256((root / filename).read_bytes()).hexdigest() == digest
frame = pd.read_csv(data / "audit_annotations.csv", keep_default_na=False)
membership = pd.read_csv(data / "learning-curve-membership.csv", dtype={"budget": str})
references = pd.read_csv(root / "results/learning-curves/frozen-model-choices.csv", dtype={"budget": str})
test_indices = np.flatnonzero(frame.partition == "test")
assert len(test_indices) == 132
labels = frame.Y.to_numpy(dtype=int)
generator = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
fingerprints = []
features = np.zeros((len(frame), 2048))
for index, smiles in enumerate(frame.Drug):
    fingerprint = generator.GetFingerprint(Chem.MolFromSmiles(smiles))
    fingerprints.append(fingerprint)
    DataStructs.ConvertToNumpyArray(fingerprint, features[index])
tanimoto = np.zeros((len(frame), len(frame)))
for index, fingerprint in enumerate(fingerprints):
    tanimoto[index] = DataStructs.BulkTanimotoSimilarity(fingerprint, fingerprints)
choices = []
candidates = []
diagnostics = []
feature_records = []
qiskit_checks = 0

# Stage 1: selection and calibration use only training/validation rows.
for regime in config["regimes"]:
    for budget in config["training_budgets"]:
        for seed in config["seeds"]:
            split = membership[(membership.regime == regime) & (membership.budget == str(budget)) & (membership.seed == seed)]
            train_indices = frame.index[frame.row_id.isin(split.loc[split.partition == "train", "row_id"])].to_numpy()
            valid_indices = frame.index[frame.row_id.isin(split.loc[split.partition == "valid", "row_id"])].to_numpy()
            assert len(train_indices) == budget
            assert not (set(frame.iloc[train_indices].scaffold) & set(frame.iloc[valid_indices].scaffold))
            assert not (set(frame.iloc[train_indices].scaffold) & set(frame.iloc[test_indices].scaffold))
            if regime == "parent_clean":
                assert not (set(frame.iloc[train_indices].neutral_parent) & set(frame.iloc[test_indices].neutral_parent))
            inner = list(StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=seed).split(features[train_indices], labels[train_indices], groups=frame.iloc[train_indices].scaffold))
            for fit, held in inner:
                assert len(np.unique(labels[train_indices][fit])) == 2
                assert len(np.unique(labels[train_indices][held])) == 2
                assert not (set(frame.iloc[train_indices[fit]].scaffold) & set(frame.iloc[train_indices[held]].scaffold))

            for name in config["full_fingerprint_references"]:
                row = references[(references.regime == regime) & (references.budget == str(budget)) & (references.seed == seed) & (references.model == name)]
                assert len(row) == 1
                record = row.iloc[0].to_dict()
                old = joblib.load(data / "learning-curves-models" / record["model_file"])
                assert old["protocol_sha256"] == previous["protocol_sha256"]
                assert np.array_equal(old["train_indices"], train_indices)
                assert np.array_equal(old["valid_indices"], valid_indices)
                record.update({"budget": budget, "family": "full_fingerprint", "dimensions": 2048, "reference_reused": True, "validation_auroc_raw": record["validation_auroc_selection"]})
                choices.append(record)

            for dimensions in config["dimensions"]:
                feature_start = time.perf_counter()
                blocks = []
                plans = [(np.arange(budget), None)] + inner
                for fold, (fit, held) in enumerate(plans):
                    fit_indices = train_indices[fit]
                    query_indices = valid_indices if held is None else train_indices[held]
                    pca = PCA(n_components=dimensions, svd_solver="randomized", random_state=seed)
                    scaler = StandardScaler()
                    fit_angles = np.arctan(scaler.fit_transform(pca.fit_transform(features[fit_indices])))
                    query_angles = np.arctan(scaler.transform(pca.transform(features[query_indices])))
                    angles = np.concatenate([fit_angles, query_angles])
                    gamma = 1.0 / (dimensions * fit_angles.var())
                    sampler = RBFSampler(gamma=gamma, n_components=config["random_features"], random_state=seed)
                    fit_fourier = sampler.fit_transform(fit_angles)
                    query_fourier = sampler.transform(query_angles)
                    kernels = {
                        "matched_rbf": (rbf_kernel(fit_angles, gamma=gamma), rbf_kernel(query_angles, fit_angles, gamma=gamma)),
                        "matched_rff": (fit_fourier @ fit_fourier.T, query_fourier @ fit_fourier.T),
                    }
                    states_by_family = {}
                    for family in ["quantum_product", "quantum_entangled"]:
                        # Batched little-endian statevector evolution, checked below
                        # against independently constructed Qiskit circuits.
                        basis = np.arange(2 ** dimensions)
                        states = np.full((len(angles), len(basis)), 1 / np.sqrt(len(basis)), dtype=np.complex128)
                        for layer in range(2):
                            for qubit in range(dimensions):
                                angle = angles[:, qubit]
                                states *= np.exp(1j * angle[:, None] * (((basis >> qubit) & 1)[None, :] - 0.5))
                                pairs = states.reshape(len(angles), -1, 2, 2 ** qubit)
                                zero, one = pairs[:, :, 0, :].copy(), pairs[:, :, 1, :].copy()
                                cosine = np.cos(angle / 2)[:, None, None]
                                sine = np.sin(angle / 2)[:, None, None]
                                pairs[:, :, 0, :] = cosine * zero - sine * one
                                pairs[:, :, 1, :] = sine * zero + cosine * one
                            if layer == 0 and family == "quantum_entangled":
                                for control in range(dimensions):
                                    target = (control + 1) % dimensions
                                    permutation = basis ^ (((basis >> control) & 1) << target)
                                    states = np.ascontiguousarray(states[:, permutation])
                        assert np.allclose(np.sum(abs(states) ** 2, axis=1), 1, atol=1e-11)
                        for check_index in [0, len(angles) - 1]:
                            circuit = QuantumCircuit(dimensions)
                            circuit.h(range(dimensions))
                            for layer in range(2):
                                for qubit in range(dimensions):
                                    circuit.rz(float(angles[check_index, qubit]), qubit)
                                    circuit.ry(float(angles[check_index, qubit]), qubit)
                                if layer == 0 and family == "quantum_entangled":
                                    for control in range(dimensions):
                                        circuit.cx(control, (control + 1) % dimensions)
                            assert np.allclose(states[check_index], Statevector.from_instruction(circuit).data, atol=1e-11)
                            qiskit_checks += 1
                        if regime == "official" and budget == 64 and seed == 1 and fold == 0:
                            (results / (family + "_d" + str(dimensions) + ".qasm.txt")).write_text(str(circuit.draw(output="text", fold=100)), encoding="utf-8")
                        fit_states, query_states = states[:len(fit)], states[len(fit):]
                        train_kernel = abs(fit_states.conj() @ fit_states.T) ** 2
                        query_kernel = abs(query_states.conj() @ fit_states.T) ** 2
                        assert np.allclose(np.diag(train_kernel), 1, atol=1e-10)
                        kernels[family] = (train_kernel, query_kernel)
                        states_by_family[family] = fit_states
                        diagnostics.append({"regime": regime, "budget": budget, "seed": seed, "dimensions": dimensions, "fold": fold, "family": family, "state_count": len(angles), "one_qubit_gates": dimensions * 5, "cx_gates": dimensions if family == "quantum_entangled" else 0, "circuit_depth": circuit.depth(), "fit_pair_evaluations": len(fit) * (len(fit) - 1) // 2, "query_pair_evaluations": len(query_indices) * len(fit), "qpu_calls": 0})
                    for family, (train_kernel, query_kernel) in kernels.items():
                        assert np.allclose(train_kernel, train_kernel.T, atol=1e-10)
                        minimum_eigenvalue = float(np.linalg.eigvalsh(train_kernel).min())
                        assert minimum_eigenvalue >= -1e-8, "Indefinite kernel"
                        off_diagonal = train_kernel[~np.eye(len(fit), dtype=bool)]
                        feature_records.append({"regime": regime, "budget": budget, "seed": seed, "dimensions": dimensions, "fold": fold, "family": family, "pca_explained_variance": float(pca.explained_variance_ratio_.sum()), "minimum_eigenvalue": minimum_eigenvalue, "off_diagonal_mean": float(off_diagonal.mean()), "off_diagonal_sd": float(off_diagonal.std()), "effective_rank": float(np.trace(train_kernel) ** 2 / np.sum(train_kernel ** 2))})
                    blocks.append({"fit": fit, "held": held, "kernels": kernels})
                    if fold == 0:
                        preparation = {"pca": pca, "scaler": scaler, "train_angles": fit_angles, "gamma": gamma, "sampler": sampler, "train_fourier": fit_fourier, "states_by_family": states_by_family}
                preparation_seconds = time.perf_counter() - feature_start

                for family in config["families"]:
                    model_start = time.perf_counter()
                    train_kernel, valid_kernel = blocks[0]["kernels"][family]
                    best_auc = -np.inf
                    for c_value in config["C_grid"]:
                        estimator = SVC(C=c_value, kernel="precomputed", class_weight="balanced", random_state=seed)
                        estimator.fit(train_kernel, labels[train_indices])
                        valid_score = estimator.decision_function(valid_kernel)
                        auc = roc_auc_score(labels[valid_indices], valid_score)
                        candidates.append({"regime": regime, "budget": budget, "seed": seed, "dimensions": dimensions, "family": family, "C": c_value, "validation_auroc_raw": auc})
                        if auc > best_auc:
                            best_auc, best_c, best_estimator = auc, c_value, estimator
                    oof = np.full(budget, np.nan)
                    for block in blocks[1:]:
                        fit, held = block["fit"], block["held"]
                        inner_train, inner_query = block["kernels"][family]
                        inner_estimator = SVC(C=best_c, kernel="precomputed", class_weight="balanced", random_state=seed)
                        inner_estimator.fit(inner_train, labels[train_indices][fit])
                        oof[held] = inner_estimator.decision_function(inner_query)
                    assert np.isfinite(oof).all()
                    sigmoid = LogisticRegression(C=1e6, max_iter=3000, random_state=seed)
                    sigmoid.fit(oof[:, None], labels[train_indices])
                    valid_score = best_estimator.decision_function(valid_kernel)
                    valid_probability = sigmoid.predict_proba(valid_score[:, None])[:, 1]
                    fpr, tpr, thresholds = roc_curve(labels[valid_indices], valid_probability)
                    threshold = float(thresholds[np.flatnonzero(tpr >= 0.90)[0]])
                    model_name = family + "_d" + str(dimensions)
                    model_file = regime + "_" + str(budget) + "_" + str(seed) + "_" + model_name + ".joblib"
                    joblib.dump({"estimator": best_estimator, "sigmoid": sigmoid, "preparation": preparation, "train_indices": train_indices, "valid_indices": valid_indices, "threshold": threshold, "family": family, "dimensions": dimensions, "protocol_sha256": protocol_hash}, artifacts / model_file)
                    choices.append({"regime": regime, "budget": budget, "seed": seed, "model": model_name, "family": family, "dimensions": dimensions, "C": best_c, "train_rows": budget, "valid_rows": len(valid_indices), "validation_auroc_raw": best_auc, "validation_auroc_calibrated": roc_auc_score(labels[valid_indices], valid_probability), "sigmoid_slope": float(sigmoid.coef_[0, 0]), "threshold_90pct_validation_sensitivity": threshold, "preparation_seconds_shared": preparation_seconds, "fit_seconds": time.perf_counter() - model_start, "model_file": model_file, "reference_reused": False})
                print(regime, budget, seed, dimensions, "dimensions: four kernel models fitted and calibrated", flush=True)

pd.DataFrame(choices).to_csv(results / "frozen-model-choices.csv", index=False)
pd.DataFrame(candidates).to_csv(results / "validation-candidates.csv", index=False)
pd.DataFrame(diagnostics).to_csv(results / "circuit-resources.csv", index=False)
pd.DataFrame(feature_records).to_csv(results / "kernel-diagnostics.csv", index=False)
freeze = {"utc": datetime.now(timezone.utc).isoformat(), "protocol_sha256": protocol_hash, "choices_sha256": hashlib.sha256((results / "frozen-model-choices.csv").read_bytes()).hexdigest(), "subset_membership_sha256": previous["subset_membership_sha256"], "model_count": len(choices), "new_models": 160, "reused_models": 80, "qiskit_statevector_checks": qiskit_checks, "statement": "New choices frozen before test features/predictions; existing test already evaluated in prior studies; exploratory comparison", "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "requirements_sha256": hashlib.sha256((root / "requirements-lock.txt").read_bytes()).hexdigest()}
assert len(choices) == 240 and len(candidates) == 480 and qiskit_checks == 640
freeze_path.write_text(json.dumps(freeze, indent=2), encoding="utf-8")
print("Choices frozen; starting test evaluation", flush=True)

# Stage 2: transform test structures and evaluate the frozen models.
metric_records = []
prediction_records = []
for record in choices:
    test_start = time.perf_counter()
    if record["reference_reused"]:
        artifact = joblib.load(data / "learning-curves-models" / record["model_file"])
        train_indices = artifact["train_indices"]
        x_test = tanimoto[np.ix_(test_indices, train_indices)] if record["model"] == "morgan_tanimoto_svm" else features[test_indices]
        calibrated = artifact["model"]
        estimator = calibrated.calibrated_classifiers_[0].estimator
        score = estimator.decision_function(x_test) if hasattr(estimator, "decision_function") else estimator.predict_proba(x_test)[:, 1]
        probability = calibrated.predict_proba(x_test)[:, 1]
        threshold = artifact["threshold"]
    else:
        artifact = joblib.load(artifacts / record["model_file"])
        assert artifact["protocol_sha256"] == protocol_hash
        preparation = artifact["preparation"]
        angles = np.arctan(preparation["scaler"].transform(preparation["pca"].transform(features[test_indices])))
        family, dimensions = record["family"], int(record["dimensions"])
        if family == "matched_rbf":
            test_kernel = rbf_kernel(angles, preparation["train_angles"], gamma=preparation["gamma"])
        elif family == "matched_rff":
            test_kernel = preparation["sampler"].transform(angles) @ preparation["train_fourier"].T
        else:
            basis = np.arange(2 ** dimensions)
            states = np.full((len(angles), len(basis)), 1 / np.sqrt(len(basis)), dtype=np.complex128)
            for layer in range(2):
                for qubit in range(dimensions):
                    angle = angles[:, qubit]
                    states *= np.exp(1j * angle[:, None] * (((basis >> qubit) & 1)[None, :] - 0.5))
                    pairs = states.reshape(len(angles), -1, 2, 2 ** qubit)
                    zero, one = pairs[:, :, 0, :].copy(), pairs[:, :, 1, :].copy()
                    cosine = np.cos(angle / 2)[:, None, None]
                    sine = np.sin(angle / 2)[:, None, None]
                    pairs[:, :, 0, :] = cosine * zero - sine * one
                    pairs[:, :, 1, :] = sine * zero + cosine * one
                if layer == 0 and family == "quantum_entangled":
                    for control in range(dimensions):
                        target = (control + 1) % dimensions
                        permutation = basis ^ (((basis >> control) & 1) << target)
                        states = np.ascontiguousarray(states[:, permutation])
            assert np.allclose(np.sum(abs(states) ** 2, axis=1), 1, atol=1e-11)
            test_kernel = abs(states.conj() @ preparation["states_by_family"][family].T) ** 2
        score = artifact["estimator"].decision_function(test_kernel)
        probability = artifact["sigmoid"].predict_proba(score[:, None])[:, 1]
        threshold = artifact["threshold"]
    target = labels[test_indices]
    flagged = (probability >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(target, flagged, labels=[0, 1]).ravel()
    metrics = dict(record)
    metrics.update({"test_auroc_raw": roc_auc_score(target, score), "test_auroc_calibrated": roc_auc_score(target, probability), "test_average_precision_raw": average_precision_score(target, score), "test_brier": brier_score_loss(target, probability), "test_sensitivity": tp / (tp + fn), "test_specificity": tn / (tn + fp), "test_flagged_fraction": float(flagged.mean()), "test_seconds": time.perf_counter() - test_start})
    metric_records.append(metrics)
    for offset, index in enumerate(test_indices):
        prediction_records.append({"regime": record["regime"], "budget": record["budget"], "seed": record["seed"], "model": record["model"], "family": record["family"], "dimensions": record["dimensions"], "row_id": frame.iloc[index].row_id, "label": int(target[offset]), "score": float(score[offset]), "probability": float(probability[offset]), "scaffold": frame.iloc[index].scaffold})
pd.DataFrame(metric_records).to_csv(results / "quantum-per-seed.csv", index=False)
pd.DataFrame(prediction_records).to_csv(data / "quantum-test-predictions.csv", index=False)
(results / "run-complete.json").write_text(json.dumps({"utc": datetime.now(timezone.utc).isoformat(), "seconds": time.perf_counter() - started, "evaluated_models": len(metric_records), "row_predictions": len(prediction_records), "qpu_calls": 0}, indent=2), encoding="utf-8")
print(pd.DataFrame(metric_records).groupby(["regime", "budget", "model"]).test_auroc_raw.mean().to_string())
