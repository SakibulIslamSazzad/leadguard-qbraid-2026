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
from rdkit.Chem import Descriptors, rdFingerprintGenerator
from rdkit.Chem.Scaffolds import MurckoScaffold
from sklearn.decomposition import PCA
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.metrics.pairwise import rbf_kernel
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from threadpoolctl import threadpool_limits

root = Path(__file__).resolve().parent
data = root / "data"
results = root / "results/feature-validation"
results.mkdir(parents=True, exist_ok=True)
models = data / "feature-validation-models"
models.mkdir(exist_ok=True)
selection_path = results / "classical-selection-freeze.json"
assert not selection_path.exists(), "Preserve existing feature study before rerunning"
threadpool_limits(limits=1)
started = time.perf_counter()
config_bytes = (root / "feature_validation_protocol.json").read_bytes()
config = json.loads(config_bytes)
protocol_hash = hashlib.sha256(config_bytes).hexdigest()
previous = json.loads((root / "results/learning-curves/learning-curve-freeze.json").read_text(encoding="utf-8"))
assert hashlib.sha256((data / "learning-curve-membership.csv").read_bytes()).hexdigest() == previous["subset_membership_sha256"]
raw_bytes = (data / "herg/train_val.csv").read_bytes()
assert hashlib.sha256(raw_bytes).hexdigest() == "22fc4c4b6079f72b392cf2ae675d99c6927a6351377ee50c4f9f98c586a3f206"
frame = pd.read_csv(data / "herg/train_val.csv")
assert len(frame) == 523 and frame.Y.notna().all() and set(frame.Y.unique()) == {0, 1}
frame["row_id"] = "train_val:" + frame.index.astype(str)
membership = pd.read_csv(data / "learning-curve-membership.csv", dtype={"budget": str})
assert membership.row_id.str.startswith("train_val:").all()
labels = frame.Y.to_numpy(dtype=int)
generator = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)
fingerprints = []
bits = np.zeros((len(frame), 2048))
chemical = []
scaffolds = []
for index, smiles in enumerate(frame.Drug):
    molecule = Chem.MolFromSmiles(smiles)
    assert molecule is not None
    fingerprint = generator.GetFingerprint(molecule)
    fingerprints.append(fingerprint)
    DataStructs.ConvertToNumpyArray(fingerprint, bits[index])
    chemical.append([Descriptors.MolWt(molecule), Descriptors.MolLogP(molecule), Descriptors.TPSA(molecule), Chem.GetFormalCharge(molecule), Descriptors.NumHDonors(molecule), Descriptors.NumHAcceptors(molecule), Descriptors.NumRotatableBonds(molecule), Descriptors.NumAromaticRings(molecule)])
    scaffolds.append(MurckoScaffold.MurckoScaffoldSmiles(mol=molecule, includeChirality=False))
chemical = np.array(chemical, dtype=float)
assert np.isfinite(chemical).all()
frame["scaffold"] = scaffolds
tanimoto = np.zeros((len(frame), len(frame)))
for index, fingerprint in enumerate(fingerprints):
    tanimoto[index] = DataStructs.BulkTanimotoSimilarity(fingerprint, fingerprints)
choices = []
candidates = []
predictions = []
feature_checks = []

# Phase A: classical representation study. No test data or old outcome files.
for regime in config["regimes"]:
    for budget in config["training_budgets"]:
        for seed in config["seeds"]:
            split = membership[(membership.regime == regime) & (membership.budget == str(budget)) & (membership.seed == seed)]
            train = frame.index[frame.row_id.isin(split.loc[split.partition == "train", "row_id"])].to_numpy()
            valid = frame.index[frame.row_id.isin(split.loc[split.partition == "valid", "row_id"])].to_numpy()
            assert len(train) == budget and len(valid) > 0
            assert not (set(frame.iloc[train].scaffold) & set(frame.iloc[valid].scaffold))
            inner = list(StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=seed).split(bits[train], labels[train], groups=frame.iloc[train].scaffold))
            for fit, held in inner:
                assert len(np.unique(labels[train][fit])) == len(np.unique(labels[train][held])) == 2
                assert not (set(frame.iloc[train[fit]].scaffold) & set(frame.iloc[train[held]].scaffold))
            plans = [(np.arange(budget), None)] + inner
            blocks_by_model = {}
            outer_preprocessing = {}
            for representation in config["representations"]:
                dimensions = int(representation[-1])
                for mapping in config["mapping_controls"]:
                    model_name = representation + "_" + mapping + "_rbf"
                    blocks_by_model[model_name] = []
                for fold, (fit, held) in enumerate(plans):
                    fit_rows, query_rows = train[fit], valid if held is None else train[held]
                    if representation.startswith("pca"):
                        projector = PCA(n_components=dimensions, svd_solver="randomized", random_state=seed)
                        fit_features = projector.fit_transform(bits[fit_rows])
                        query_features = projector.transform(bits[query_rows])
                        explained = float(projector.explained_variance_ratio_.sum())
                    else:
                        projector = None
                        fit_features, query_features = chemical[fit_rows, :dimensions], chemical[query_rows, :dimensions]
                        explained = None
                    scaler = StandardScaler()
                    fit_scaled = scaler.fit_transform(fit_features)
                    query_scaled = scaler.transform(query_features)
                    assert np.isfinite(fit_scaled).all() and np.isfinite(query_scaled).all()
                    feature_checks.append({"regime": regime, "budget": budget, "seed": seed, "representation": representation, "fold": fold, "dimensions": dimensions, "constant_training_features": int((scaler.var_ == 0).sum()), "pca_explained_variance": explained})
                    for mapping in config["mapping_controls"]:
                        x_fit = np.arctan(fit_scaled) if mapping == "angle" else fit_scaled
                        x_query = np.arctan(query_scaled) if mapping == "angle" else query_scaled
                        gamma = 1 / (dimensions * x_fit.var())
                        model_name = representation + "_" + mapping + "_rbf"
                        blocks_by_model[model_name].append({"fit": fit, "held": held, "train_kernel": rbf_kernel(x_fit, gamma=gamma), "query_kernel": rbf_kernel(x_query, x_fit, gamma=gamma)})
                        if fold == 0:
                            outer_preprocessing[model_name] = {"projector": projector, "scaler": scaler, "train_features": x_fit, "gamma": gamma, "representation": representation, "mapping": mapping}
            for name in config["full_fingerprint_controls"]:
                blocks_by_model[name] = []
                for fit, held in plans:
                    fit_rows, query_rows = train[fit], valid if held is None else train[held]
                    if name == "morgan_tanimoto":
                        train_kernel = tanimoto[np.ix_(fit_rows, fit_rows)]
                        query_kernel = tanimoto[np.ix_(query_rows, fit_rows)]
                    else:
                        gamma = 1 / (2048 * bits[fit_rows].var())
                        train_kernel = rbf_kernel(bits[fit_rows], gamma=gamma)
                        query_kernel = rbf_kernel(bits[query_rows], bits[fit_rows], gamma=gamma)
                    blocks_by_model[name].append({"fit": fit, "held": held, "train_kernel": train_kernel, "query_kernel": query_kernel})

            for model_name, blocks in blocks_by_model.items():
                model_start = time.perf_counter()
                best_inner = -np.inf
                for c_value in config["C_grid"]:
                    fold_aucs = []
                    for block in blocks[1:]:
                        estimator = SVC(C=c_value, kernel="precomputed", class_weight="balanced", random_state=seed)
                        estimator.fit(block["train_kernel"], labels[train][block["fit"]])
                        score = estimator.decision_function(block["query_kernel"])
                        fold_aucs.append(roc_auc_score(labels[train][block["held"]], score))
                    mean_inner = float(np.mean(fold_aucs))
                    candidates.append({"phase": "classical", "regime": regime, "budget": budget, "seed": seed, "model": model_name, "C": c_value, "inner_auroc": mean_inner})
                    if mean_inner > best_inner:
                        best_inner, best_c = mean_inner, c_value
                estimator = SVC(C=best_c, kernel="precomputed", class_weight="balanced", random_state=seed)
                estimator.fit(blocks[0]["train_kernel"], labels[train])
                score = estimator.decision_function(blocks[0]["query_kernel"])
                auc = roc_auc_score(labels[valid], score)
                model_file = regime + "_" + str(budget) + "_" + str(seed) + "_" + model_name + ".joblib"
                joblib.dump({"estimator": estimator, "preparation": outer_preprocessing.get(model_name), "train_indices": train, "valid_indices": valid, "protocol_sha256": protocol_hash}, models / model_file)
                choices.append({"phase": "classical", "regime": regime, "budget": budget, "seed": seed, "model": model_name, "C": best_c, "inner_auroc": best_inner, "validation_auroc": auc, "validation_ap": average_precision_score(labels[valid], score), "train_rows": len(train), "valid_rows": len(valid), "fit_seconds": time.perf_counter() - model_start})
                for offset, index in enumerate(valid):
                    predictions.append({"phase": "classical", "regime": regime, "budget": budget, "seed": seed, "model": model_name, "row_id": frame.iloc[index].row_id, "scaffold": frame.iloc[index].scaffold, "label": int(labels[index]), "score": float(score[offset])})
            print(regime, budget, seed, "classical feature comparison complete", flush=True)

classical = pd.DataFrame(choices)
classical.to_csv(results / "classical-per-seed.csv", index=False)
pd.DataFrame(candidates).to_csv(results / "classical-inner-search.csv", index=False)
pd.DataFrame(feature_checks).to_csv(results / "feature-diagnostics.csv", index=False)
ranking = []
for representation in ["chem4", "chem8", "pca4", "pca8"]:
    selected = classical[classical.model == representation + "_angle_rbf"]
    assert len(selected) == 20
    ranking.append({"representation": representation, "validation_auroc_mean": float(selected.validation_auroc.mean()), "seed_setting_sd": float(selected.validation_auroc.std())})
ranking_table = pd.DataFrame(ranking)
ranking_table.to_csv(results / "representation-ranking.csv", index=False)
highest = ranking_table.validation_auroc_mean.max()
selected_representation = ranking_table.loc[ranking_table.validation_auroc_mean >= highest - 1e-12, "representation"].iloc[0]
selection = {"utc": datetime.now(timezone.utc).isoformat(), "selected_representation": selected_representation, "selection_basis": "Mean classical angle-RBF outer validation AUROC over 20 settings; inner-only C selection", "protocol_sha256": protocol_hash, "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), "membership_sha256": previous["subset_membership_sha256"], "trainval_sha256": hashlib.sha256(raw_bytes).hexdigest(), "classical_choices_sha256": hashlib.sha256((results / "classical-per-seed.csv").read_bytes()).hexdigest(), "test_data_access": False, "classical_model_count": len(classical), "requirements_sha256": hashlib.sha256((root / "requirements-lock.txt").read_bytes()).hexdigest()}
selection_path.write_text(json.dumps(selection, indent=2), encoding="utf-8")
print("Classical selection frozen:", selected_representation, flush=True)

# Phase B: fixed quantum maps on the selected representation and PCA-8 control.
quantum_representations = [selected_representation]
if selected_representation != "pca8":
    quantum_representations.append("pca8")
qiskit_checks = 0
kernel_checks = []
for regime in config["regimes"]:
    for budget in config["training_budgets"]:
        for seed in config["seeds"]:
            split = membership[(membership.regime == regime) & (membership.budget == str(budget)) & (membership.seed == seed)]
            train = frame.index[frame.row_id.isin(split.loc[split.partition == "train", "row_id"])].to_numpy()
            valid = frame.index[frame.row_id.isin(split.loc[split.partition == "valid", "row_id"])].to_numpy()
            inner = list(StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=seed).split(bits[train], labels[train], groups=frame.iloc[train].scaffold))
            plans = [(np.arange(budget), None)] + inner
            for representation in quantum_representations:
                dimensions = int(representation[-1])
                blocks_by_map = {"product": [], "entangled": []}
                for fold, (fit, held) in enumerate(plans):
                    fit_rows, query_rows = train[fit], valid if held is None else train[held]
                    if representation.startswith("pca"):
                        projector = PCA(n_components=dimensions, svd_solver="randomized", random_state=seed)
                        fit_features = projector.fit_transform(bits[fit_rows])
                        query_features = projector.transform(bits[query_rows])
                    else:
                        fit_features, query_features = chemical[fit_rows, :dimensions], chemical[query_rows, :dimensions]
                    scaler = StandardScaler()
                    fit_angles = np.arctan(scaler.fit_transform(fit_features))
                    query_angles = np.arctan(scaler.transform(query_features))
                    angles = np.concatenate([fit_angles, query_angles])
                    basis = np.arange(2 ** dimensions)
                    for name in ["product", "entangled"]:
                        states = np.full((len(angles), len(basis)), 1 / np.sqrt(len(basis)), dtype=np.complex128)
                        for layer in range(2):
                            for qubit in range(dimensions):
                                angle = angles[:, qubit]
                                states *= np.exp(1j * angle[:, None] * (((basis >> qubit) & 1)[None, :] - 0.5))
                                pairs = states.reshape(len(angles), -1, 2, 2 ** qubit)
                                zero, one = pairs[:, :, 0, :].copy(), pairs[:, :, 1, :].copy()
                                cosine, sine = np.cos(angle / 2)[:, None, None], np.sin(angle / 2)[:, None, None]
                                pairs[:, :, 0, :] = cosine * zero - sine * one
                                pairs[:, :, 1, :] = sine * zero + cosine * one
                            if layer == 0 and name == "entangled":
                                for control in range(dimensions):
                                    permutation = basis ^ (((basis >> control) & 1) << ((control + 1) % dimensions))
                                    states = np.ascontiguousarray(states[:, permutation])
                        assert np.allclose(np.sum(abs(states) ** 2, axis=1), 1, atol=1e-11)
                        for check in [0, len(angles) - 1]:
                            circuit = QuantumCircuit(dimensions)
                            circuit.h(range(dimensions))
                            for layer in range(2):
                                for qubit in range(dimensions):
                                    circuit.rz(float(angles[check, qubit]), qubit)
                                    circuit.ry(float(angles[check, qubit]), qubit)
                                if layer == 0 and name == "entangled":
                                    for control in range(dimensions):
                                        circuit.cx(control, (control + 1) % dimensions)
                            assert np.allclose(states[check], Statevector.from_instruction(circuit).data, atol=1e-11)
                            qiskit_checks += 1
                        fit_states, query_states = states[:len(fit)], states[len(fit):]
                        train_kernel = abs(fit_states.conj() @ fit_states.T) ** 2
                        query_kernel = abs(query_states.conj() @ fit_states.T) ** 2
                        assert np.allclose(np.diag(train_kernel), 1, atol=1e-10)
                        assert np.allclose(train_kernel, train_kernel.T, atol=1e-10)
                        minimum = float(np.linalg.eigvalsh(train_kernel).min())
                        assert minimum >= -1e-8
                        kernel_checks.append({"regime": regime, "budget": budget, "seed": seed, "representation": representation, "map": name, "fold": fold, "minimum_eigenvalue": minimum})
                        blocks_by_map[name].append({"fit": fit, "held": held, "train_kernel": train_kernel, "query_kernel": query_kernel})
                for name, blocks in blocks_by_map.items():
                    best_inner = -np.inf
                    model_name = representation + "_quantum_" + name
                    for c_value in config["C_grid"]:
                        fold_aucs = []
                        for block in blocks[1:]:
                            estimator = SVC(C=c_value, kernel="precomputed", class_weight="balanced", random_state=seed)
                            estimator.fit(block["train_kernel"], labels[train][block["fit"]])
                            score = estimator.decision_function(block["query_kernel"])
                            fold_aucs.append(roc_auc_score(labels[train][block["held"]], score))
                        mean_inner = float(np.mean(fold_aucs))
                        candidates.append({"phase": "quantum", "regime": regime, "budget": budget, "seed": seed, "model": model_name, "C": c_value, "inner_auroc": mean_inner})
                        if mean_inner > best_inner:
                            best_inner, best_c = mean_inner, c_value
                    estimator = SVC(C=best_c, kernel="precomputed", class_weight="balanced", random_state=seed)
                    estimator.fit(blocks[0]["train_kernel"], labels[train])
                    score = estimator.decision_function(blocks[0]["query_kernel"])
                    choices.append({"phase": "quantum", "regime": regime, "budget": budget, "seed": seed, "model": model_name, "C": best_c, "inner_auroc": best_inner, "validation_auroc": roc_auc_score(labels[valid], score), "validation_ap": average_precision_score(labels[valid], score), "train_rows": len(train), "valid_rows": len(valid)})
                    for offset, index in enumerate(valid):
                        predictions.append({"phase": "quantum", "regime": regime, "budget": budget, "seed": seed, "model": model_name, "row_id": frame.iloc[index].row_id, "scaffold": frame.iloc[index].scaffold, "label": int(labels[index]), "score": float(score[offset])})
            print(regime, budget, seed, "quantum validation comparison complete", flush=True)

pd.DataFrame(choices).to_csv(results / "validation-per-seed.csv", index=False)
pd.DataFrame(candidates).to_csv(results / "inner-search.csv", index=False)
pd.DataFrame(kernel_checks).to_csv(results / "quantum-kernel-checks.csv", index=False)
pd.DataFrame(predictions).to_csv(data / "feature-validation-predictions.csv", index=False)
complete = {"utc": datetime.now(timezone.utc).isoformat(), "seconds": time.perf_counter() - started, "classical_models": len(classical), "quantum_models": len(choices) - len(classical), "selected_representation": selected_representation, "qiskit_checks": qiskit_checks, "quantum_kernel_blocks": len(kernel_checks), "test_data_access": False, "qpu_calls": 0, "inputs": ["data/herg/train_val.csv", "data/learning-curve-membership.csv", "results/learning-curves/learning-curve-freeze.json", "feature_validation_protocol.json", "requirements-lock.txt", "run_feature_validation.py"]}
(results / "run-complete.json").write_text(json.dumps(complete, indent=2), encoding="utf-8")
print(ranking_table.to_string(index=False))
print(json.dumps(complete, indent=2))
