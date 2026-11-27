import hashlib
import json
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
from rdkit import Chem
from rdkit.Chem import Descriptors
from scipy.linalg import expm
from scipy.sparse import csr_matrix
from threadpoolctl import threadpool_limits

root = Path(__file__).resolve().parent
results = root / "results/walk-validation"
local = root / "data/walk-validation"
results.mkdir(parents=True, exist_ok=True)
local.mkdir(parents=True, exist_ok=True)
assert not (results / "protocol-freeze.json").exists(), "Preserve the existing development study"
tracked = ["walk_validation_protocol.json", "build_walk_features.py", "run_walk_validation.py", "summarize_walk_validation.py", "requirements-lock.txt", "data/herg/train_val.csv", "data/learning-curve-membership.csv", "data/feature-validation-predictions.csv", "results/feature-validation/validation-per-seed.csv", "results/feature-validation/classical-selection-freeze.json"]
hashes = {}
for name in tracked:
    hashes[name] = hashlib.sha256((root / name).read_bytes()).hexdigest()
assert hashes["data/herg/train_val.csv"] == "22fc4c4b6079f72b392cf2ae675d99c6927a6351377ee50c4f9f98c586a3f206"
assert hashes["data/learning-curve-membership.csv"] == "dd26b88b6419023585e242428673562070b83b5b93896b095ad0d024f8ceb109"
freeze = {"utc": datetime.now(timezone.utc).isoformat(), "study_type": "development_only_exploratory", "input_sha256": hashes, "external_data_access": False, "original_test_data_access": False}
(results / "protocol-freeze.json").write_text(json.dumps(freeze, indent=2), encoding="utf-8")
config = json.loads((root / "walk_validation_protocol.json").read_text())
threadpool_limits(limits=1)
started = time.perf_counter()
frame = pd.read_csv(root / "data/herg/train_val.csv")
assert len(frame) == 523
times = sorted(set(time_value for profile in config["time_profiles"].values() for time_value in profile))
walks = {"quantum": [], "diffusion": []}
base = []
chemical = []
wl_counts = []
diagnostics = []
maximum_permutation_error = 0.0
maximum_expm_error = 0.0
maximum_conservation_error = 0.0
rng = np.random.default_rng(20261127)

# Independent analytic check: H=[[1,-1],[-1,1]].
two_node = np.array([[1.0, -1.0], [-1.0, 1.0]])
for value in times:
    assert np.allclose(abs(expm(-1j * value * two_node)[1, 0]) ** 2, np.sin(value) ** 2, atol=1e-12)
    assert np.allclose(expm(-value * two_node)[1, 0], (1 - np.exp(-2 * value)) / 2, atol=1e-12)

for row, smiles in enumerate(frame.Drug):
    molecule = Chem.MolFromSmiles(smiles)
    assert molecule is not None
    count = molecule.GetNumAtoms()
    adjacency = Chem.GetAdjacencyMatrix(molecule, useBO=True).astype(float)
    degree = adjacency.sum(axis=1)
    hamiltonian = (np.diag(degree) - adjacency) / max(1, degree.max())
    eigenvalues, eigenvectors = np.linalg.eigh(hamiltonian)
    assert eigenvalues.min() > -1e-10
    channels = np.zeros((count, 10))
    labels = []
    for index, atom in enumerate(molecule.GetAtoms()):
        number = atom.GetAtomicNum()
        channel = {6: 0, 7: 1, 8: 2, 16: 3, 15: 4}.get(number, 5 if number in [9, 17, 35, 53, 85] else 6)
        channels[index, channel] = 1
        channels[index, 7:] = [atom.GetIsAromatic(), atom.GetFormalCharge() > 0, atom.GetFormalCharge() < 0]
        labels.append(str((number, atom.GetDegree(), atom.GetFormalCharge(), atom.GetIsAromatic(), atom.GetTotalNumHs())))
    channel_counts = channels.sum(axis=0)
    denominator = np.maximum(channel_counts, 1)
    base.append(np.r_[channel_counts / count, np.log1p([count, molecule.GetNumBonds(), len(Chem.GetMolFrags(molecule))])])
    chemical.append([Descriptors.MolWt(molecule), Descriptors.MolLogP(molecule), Descriptors.TPSA(molecule), Chem.GetFormalCharge(molecule), Descriptors.NumHDonors(molecule), Descriptors.NumHAcceptors(molecule), Descriptors.NumRotatableBonds(molecule), Descriptors.NumAromaticRings(molecule)])
    graph_counts = []
    for iteration in range(4):
        graph_counts.append(Counter(str(iteration) + ":" + label for label in labels))
        next_labels = []
        for atom in molecule.GetAtoms():
            neighbors = []
            for bond in atom.GetBonds():
                other = bond.GetOtherAtomIdx(atom.GetIdx())
                neighbors.append(str(bond.GetBondTypeAsDouble()) + ":" + labels[other])
            message = json.dumps([labels[atom.GetIdx()], sorted(neighbors)], separators=(",", ":"))
            next_labels.append(hashlib.sha256(message.encode()).hexdigest())
        labels = next_labels
    wl_counts.append(graph_counts)
    molecular_walks = {"quantum": [], "diffusion": []}
    permutation = rng.permutation(count) if row < 10 else None
    if permutation is not None:
        permuted_hamiltonian = hamiltonian[np.ix_(permutation, permutation)]
        permuted_values, permuted_vectors = np.linalg.eigh(permuted_hamiltonian)
        permuted_channels = channels[permutation]
    for value in times:
        for kind in ["quantum", "diffusion"]:
            exponents = np.exp((-1j if kind == "quantum" else -1) * value * eigenvalues)
            evolution = (eigenvectors * exponents) @ eigenvectors.T
            transition = abs(evolution) ** 2 if kind == "quantum" else evolution
            error = float(np.max(abs(transition.sum(axis=0) - 1)))
            maximum_conservation_error = max(maximum_conservation_error, error)
            assert error < 1e-10 and transition.min() >= -1e-10
            assert np.allclose(transition, transition.T, atol=1e-10)
            if kind == "quantum":
                assert np.allclose(evolution.conj().T @ evolution, np.eye(count), atol=1e-10)
            transfers = channels.T @ transition @ channels / denominator[None, :]
            returns = np.diag(transition) @ channels / denominator
            feature = np.r_[transfers.ravel(), returns, np.trace(transition) / count]
            molecular_walks[kind].append(feature)
            if row < 3:
                direct = expm((-1j if kind == "quantum" else -1) * value * hamiltonian)
                error = float(np.max(abs(direct - evolution)))
                maximum_expm_error = max(maximum_expm_error, error)
                assert error < 1e-10
            if permutation is not None:
                permuted_evolution = (permuted_vectors * np.exp((-1j if kind == "quantum" else -1) * value * permuted_values)) @ permuted_vectors.T
                permuted_transition = abs(permuted_evolution) ** 2 if kind == "quantum" else permuted_evolution
                permuted_transfers = permuted_channels.T @ permuted_transition @ permuted_channels / denominator[None, :]
                permuted_returns = np.diag(permuted_transition) @ permuted_channels / denominator
                permuted_feature = np.r_[permuted_transfers.ravel(), permuted_returns, np.trace(permuted_transition) / count]
                error = float(np.max(abs(feature - permuted_feature)))
                maximum_permutation_error = max(maximum_permutation_error, error)
                assert error < 1e-9
    for kind in walks:
        walks[kind].append(molecular_walks[kind])
    diagnostics.append({"row_id": "train_val:" + str(row), "atoms": count, "bonds": molecule.GetNumBonds(), "fragments": len(Chem.GetMolFrags(molecule)), "spectral_max": float(eigenvalues.max())})
    if (row + 1) % 100 == 0:
        print(row + 1, "development molecular graphs complete", flush=True)

features = {"base": np.array(base), "chemical": np.array(chemical), "times": np.array(times)}
for kind in walks:
    features[kind] = np.array(walks[kind])
    assert np.isfinite(features[kind]).all()
np.savez_compressed(local / "walk-features.npz", **features)
wl_kernels = {}
for depth in range(4):
    vocabulary = {}
    rows, columns, counts = [], [], []
    for row, graph in enumerate(wl_counts):
        for iteration in range(depth + 1):
            for label, count_value in graph[iteration].items():
                if label not in vocabulary:
                    vocabulary[label] = len(vocabulary)
                rows.append(row)
                columns.append(vocabulary[label])
                counts.append(count_value)
    matrix = csr_matrix((counts, (rows, columns)), shape=(len(frame), len(vocabulary)), dtype=float)
    kernel = (matrix @ matrix.T).toarray()
    norm = np.sqrt(np.diag(kernel))
    kernel = kernel / norm[:, None] / norm[None, :]
    assert np.allclose(np.diag(kernel), 1)
    minimum = float(np.linalg.eigvalsh(kernel).min())
    assert minimum >= -1e-8
    wl_kernels["h" + str(depth)] = kernel
np.savez_compressed(local / "wl-kernels.npz", **wl_kernels)
pd.DataFrame(diagnostics).to_csv(local / "graph-diagnostics.csv", index=False)
verification = {"graphs": len(frame), "times": times, "seconds": time.perf_counter() - started, "maximum_atoms": max(item["atoms"] for item in diagnostics), "max_permutation_feature_error": maximum_permutation_error, "permutation_graphs": 10, "max_expm_error": maximum_expm_error, "max_probability_conservation_error": maximum_conservation_error, "two_node_analytic_checks_passed": True, "wl_psd_kernels": 4, "external_data_access": False, "original_test_data_access": False, "cache_sha256": {}}
for name in ["walk-features.npz", "wl-kernels.npz", "graph-diagnostics.csv"]:
    verification["cache_sha256"][name] = hashlib.sha256((local / name).read_bytes()).hexdigest()
(results / "feature-verification.json").write_text(json.dumps(verification, indent=2), encoding="utf-8")
print(json.dumps(verification, indent=2))
