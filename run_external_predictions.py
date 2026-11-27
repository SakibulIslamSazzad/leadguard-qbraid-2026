import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from rdkit import Chem
from rdkit.Chem import Descriptors
from sklearn.metrics.pairwise import rbf_kernel
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from threadpoolctl import threadpool_limits

root = Path(__file__).resolve().parent
results = root / "results/external-validation"
local = root / "data/external-validation"
prediction_path = local / "predictions.csv"
assert not prediction_path.exists(), "Preserve frozen predictions"
assert not (results / "exploratory-amendment.json").exists(), "Preserve existing inference release"
threadpool_limits(limits=1)
freeze = json.loads((results / "preparation-freeze.json").read_text())
models = json.loads((results / "protocol-and-model-freeze.json").read_text())
checks = 0
for section in [freeze["output_sha256"], models["input_sha256"], models["classical_artifact_sha256"]]:
    for name, expected in section.items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
        checks += 1
config = json.loads((root / "external_validation_protocol.json").read_text())
audit = json.loads((results / "endpoint-source-audit.json").read_text())
assert audit["gate"]["evaluation_released"] is False
amendment = {"utc": datetime.now(timezone.utc).isoformat(), "user_instruction": "Run a clearly labeled exploratory assay-transfer comparison, with a documented amendment before predictions (recommended)", "status": "exploratory_only", "original_confirmatory_gate_passed": False, "reason": "NCATS flux threshold 30 uM; Wang numeric labels consistent with 40 uM; missing-activity and uncertain-curve curation remain unverified", "unchanged": "Cohorts, features, memberships, C, models, seeds, metrics and planned bootstrap comparisons", "restrictions": "No confirmatory quantum-improvement claim or clinical safety inference. No external tuning or relabeling.", "verified_preparation_hashes": checks, "files_sha256": {}}
for name in ["run_external_predictions.py", "summarize_external_validation.py", "plot_external_validation.py", "external_validation_protocol.json", "results/external-validation/endpoint-source-audit.json"]:
    amendment["files_sha256"][name] = hashlib.sha256((root / name).read_bytes()).hexdigest()
(results / "exploratory-amendment.json").write_text(json.dumps(amendment, indent=2), encoding="utf-8")

# Inference reads structural features and development labels, never external labels.
external = pd.read_csv(local / "features.csv")
x_external = external[config["models"]["descriptor_order"]].to_numpy(float)
recomputed_external = []
for smiles in external.smiles:
    m = Chem.MolFromSmiles(smiles)
    recomputed_external.append([Descriptors.MolWt(m), Descriptors.MolLogP(m), Descriptors.TPSA(m), Chem.GetFormalCharge(m), Descriptors.NumHDonors(m), Descriptors.NumHAcceptors(m), Descriptors.NumRotatableBonds(m), Descriptors.NumAromaticRings(m)])
assert np.allclose(x_external, recomputed_external, atol=1e-10), "External descriptor implementation mismatch"
frame = pd.read_csv(root / "data/herg/train_val.csv")
frame["row_id"] = "train_val:" + frame.index.astype(str)
membership = pd.read_csv(root / "data/learning-curve-membership.csv", dtype={"budget": str})
choices = pd.read_csv(results / "frozen-model-choices.csv")
development = pd.read_csv(root / "data/feature-validation-predictions.csv")
chemical = []
for smiles in frame.Drug:
    m = Chem.MolFromSmiles(smiles)
    chemical.append([Descriptors.MolWt(m), Descriptors.MolLogP(m), Descriptors.TPSA(m), Chem.GetFormalCharge(m), Descriptors.NumHDonors(m), Descriptors.NumHAcceptors(m), Descriptors.NumRotatableBonds(m), Descriptors.NumAromaticRings(m)])
chemical = np.array(chemical)
predictions = []
kernel_checks = []
qiskit_checks = 0
reproduction_max_error = 0.0
for regime in ["official", "parent_clean"]:
    for budget in [64, 128]:
        for seed in [1, 2, 3, 4, 5]:
            split = membership[(membership.regime == regime) & (membership.budget == str(budget)) & (membership.seed == seed)]
            train = frame.index[frame.row_id.isin(split.loc[split.partition == "train", "row_id"])].to_numpy()
            valid = frame.index[frame.row_id.isin(split.loc[split.partition == "valid", "row_id"])].to_numpy()
            assert len(train) == budget
            for model_name in ["chem8_standardized_rbf", "chem8_angle_rbf"]:
                name = regime + "_" + str(budget) + "_" + str(seed) + "_" + model_name + ".joblib"
                fitted = joblib.load(root / "data/feature-validation-models" / name)
                assert np.array_equal(train, fitted["train_indices"])
                preparation = fitted["preparation"]
                query = preparation["scaler"].transform(x_external)
                if preparation["mapping"] == "angle":
                    query = np.arctan(query)
                kernel = rbf_kernel(query, preparation["train_features"], gamma=preparation["gamma"])
                score = fitted["estimator"].decision_function(kernel)
                selected = choices[(choices.regime == regime) & (choices.budget == budget) & (choices.seed == seed) & (choices.model == model_name)]
                assert len(selected) == 1 and fitted["estimator"].C == selected.C.iloc[0]
                validation_query = preparation["scaler"].transform(chemical[valid])
                if preparation["mapping"] == "angle":
                    validation_query = np.arctan(validation_query)
                validation_scores = fitted["estimator"].decision_function(rbf_kernel(validation_query, preparation["train_features"], gamma=preparation["gamma"]))
                previous = development[(development.regime == regime) & (development.budget == budget) & (development.seed == seed) & (development.model == model_name)].set_index("row_id").loc[frame.iloc[valid].row_id]
                assert np.allclose(validation_scores, previous.score.to_numpy(), atol=1e-7)
                for index, value in enumerate(score):
                    predictions.append({"regime": regime, "budget": budget, "seed": seed, "model": model_name, "external_id": external.external_id.iloc[index], "score": float(value)})
            scaler = StandardScaler()
            fit_angles = np.arctan(scaler.fit_transform(chemical[train]))
            query_angles = np.arctan(scaler.transform(np.concatenate([chemical[valid], x_external])))
            angles = np.concatenate([fit_angles, query_angles])
            dimensions = 8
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
                fit_states, query_states = states[:budget], states[budget:]
                train_kernel = abs(fit_states.conj() @ fit_states.T) ** 2
                query_kernel = abs(query_states.conj() @ fit_states.T) ** 2
                minimum = float(np.linalg.eigvalsh(train_kernel).min())
                assert minimum >= -1e-8 and np.allclose(np.diag(train_kernel), 1, atol=1e-10)
                assert np.allclose(train_kernel, train_kernel.T, atol=1e-10)
                model_name = "chem8_quantum_" + name
                selected = choices[(choices.regime == regime) & (choices.budget == budget) & (choices.seed == seed) & (choices.model == model_name)]
                assert len(selected) == 1
                estimator = SVC(C=selected.C.iloc[0], kernel="precomputed", class_weight="balanced", random_state=seed)
                estimator.fit(train_kernel, frame.Y.to_numpy(int)[train])
                all_scores = estimator.decision_function(query_kernel)
                previous = development[(development.regime == regime) & (development.budget == budget) & (development.seed == seed) & (development.model == model_name)].set_index("row_id").loc[frame.iloc[valid].row_id]
                error = float(np.max(abs(all_scores[:len(valid)] - previous.score.to_numpy())))
                reproduction_max_error = max(reproduction_max_error, error)
                assert error < 1e-7, "Quantum reconstruction differs from frozen development fit"
                kernel_checks.append({"regime": regime, "budget": budget, "seed": seed, "model": model_name, "minimum_eigenvalue": minimum, "development_reproduction_max_error": error})
                for index, value in enumerate(all_scores[len(valid):]):
                    predictions.append({"regime": regime, "budget": budget, "seed": seed, "model": model_name, "external_id": external.external_id.iloc[index], "score": float(value)})
            print(regime, budget, seed, "four model predictions complete; labels unopened", flush=True)
output = pd.DataFrame(predictions)
assert len(output) == 80 * 796 and np.isfinite(output.score).all()
assert not output.duplicated(["regime", "budget", "seed", "model", "external_id"]).any()
output.to_csv(prediction_path, index=False)
pd.DataFrame(kernel_checks).to_csv(results / "external-kernel-checks.csv", index=False)
prediction_freeze = {"utc": datetime.now(timezone.utc).isoformat(), "study_type": "exploratory_assay_transfer", "prediction_sha256": hashlib.sha256(prediction_path.read_bytes()).hexdigest(), "amendment_sha256": hashlib.sha256((results / "exploratory-amendment.json").read_bytes()).hexdigest(), "rows": len(output), "models": 80, "qiskit_checks": qiskit_checks, "training_kernel_checks": len(kernel_checks), "development_reproduction_max_error": reproduction_max_error, "external_labels_read_by_inference": False, "qpu_calls": 0}
(results / "prediction-freeze.json").write_text(json.dumps(prediction_freeze, indent=2), encoding="utf-8")
print(json.dumps(prediction_freeze, indent=2))
