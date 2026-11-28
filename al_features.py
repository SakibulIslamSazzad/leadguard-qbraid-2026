"""Label-free features; called by the runner with a structures DataFrame."""
import hashlib
import json
from collections import Counter

import numpy as np
from rdkit import Chem, DataStructs
from rdkit.Chem import Descriptors, rdFingerprintGenerator
from scipy.sparse import csr_matrix

morgan_generator = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048, includeChirality=False)
chemical, quantum, diffusion, fingerprints, wl_counts, graph_sizes = [], [], [], [], [], []
for smiles in frame.smiles:
    mol = Chem.MolFromSmiles(smiles)
    assert mol is not None and mol.GetNumAtoms() > 0
    n = mol.GetNumAtoms()
    adjacency = Chem.GetAdjacencyMatrix(mol, useBO=True).astype(float)
    degree = adjacency.sum(axis=1)
    hamiltonian = (np.diag(degree) - adjacency) / max(1, degree.max())
    values, vectors = np.linalg.eigh(hamiltonian)
    channels = np.zeros((n, 10))
    labels = []
    for i, atom in enumerate(mol.GetAtoms()):
        number = atom.GetAtomicNum()
        channel = {6: 0, 7: 1, 8: 2, 16: 3, 15: 4}.get(number, 5 if number in [9, 17, 35, 53, 85] else 6)
        channels[i, channel] = 1
        channels[i, 7:] = [atom.GetIsAromatic(), atom.GetFormalCharge() > 0, atom.GetFormalCharge() < 0]
        labels.append(str((number, atom.GetDegree(), atom.GetFormalCharge(), atom.GetIsAromatic(), atom.GetTotalNumHs())))
    counts = channels.sum(axis=0)
    denominator = np.maximum(counts, 1)
    base = np.r_[counts / n, np.log1p([n, mol.GetNumBonds(), len(Chem.GetMolFrags(mol))])]
    walk_features = {}
    for kind in ["quantum", "diffusion"]:
        parts = [base]
        for t in [1, 2, 4]:
            evolution = (vectors * np.exp((-1j if kind == "quantum" else -1) * t * values)) @ vectors.T
            transition = abs(evolution) ** 2 if kind == "quantum" else evolution
            assert np.allclose(transition.sum(axis=0), 1, atol=1e-10)
            assert transition.min() >= -1e-10
            parts.extend([(channels.T @ transition @ channels / denominator[None, :]).ravel(), np.diag(transition) @ channels / denominator, [np.trace(transition) / n]])
        walk_features[kind] = np.concatenate(parts)
    quantum.append(walk_features["quantum"])
    diffusion.append(walk_features["diffusion"])
    chemical.append([Descriptors.MolWt(mol), Descriptors.MolLogP(mol), Descriptors.TPSA(mol), Chem.GetFormalCharge(mol), Descriptors.NumHDonors(mol), Descriptors.NumHAcceptors(mol), Descriptors.NumRotatableBonds(mol), Descriptors.NumAromaticRings(mol)])
    fingerprints.append(morgan_generator.GetFingerprint(mol))
    graph = []
    for iteration in range(4):
        graph.append(Counter(str(iteration) + ":" + label for label in labels))
        next_labels = []
        for atom in mol.GetAtoms():
            neighbors = []
            for bond in atom.GetBonds():
                neighbors.append(str(bond.GetBondTypeAsDouble()) + ":" + labels[bond.GetOtherAtomIdx(atom.GetIdx())])
            message = json.dumps([labels[atom.GetIdx()], sorted(neighbors)], separators=(",", ":"))
            next_labels.append(hashlib.sha256(message.encode()).hexdigest())
        labels = next_labels
    wl_counts.append(graph)
    graph_sizes.append(n)
features = {"chem8": np.array(chemical), "quantum": np.array(quantum), "diffusion": np.array(diffusion)}
features["bits"] = np.array([np.array(fp) for fp in fingerprints], dtype=np.uint8)
tanimoto = np.array([DataStructs.BulkTanimotoSimilarity(fp, fingerprints) for fp in fingerprints])
wl = {}
for depth in range(4):
    vocabulary, rows, columns, entries = {}, [], [], []
    for i, graph in enumerate(wl_counts):
        for iteration in range(depth + 1):
            for label, count in graph[iteration].items():
                if label not in vocabulary:
                    vocabulary[label] = len(vocabulary)
                rows.append(i)
                columns.append(vocabulary[label])
                entries.append(count)
    matrix = csr_matrix((entries, (rows, columns)), shape=(len(frame), len(vocabulary)), dtype=float)
    norm = np.sqrt(np.asarray(matrix.multiply(matrix).sum(axis=1)).ravel())
    wl[depth] = matrix.multiply(1 / norm[:, None]).tocsr()
for array in features.values():
    assert np.isfinite(array).all()
assert np.isfinite(tanimoto).all() and np.allclose(np.diag(tanimoto), 1)
