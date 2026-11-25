import json
from importlib.metadata import version
from pathlib import Path

import numpy as np
from rdkit import Chem
from rdkit.Chem import Descriptors
from qiskit import QuantumCircuit
from qiskit.quantum_info import Statevector
from sklearn.svm import SVC
import qbraid

packages = ["numpy", "scipy", "pandas", "scikit-learn", "rdkit", "qiskit", "qbraid", "matplotlib"]
versions = {}
for package in packages:
    versions[package] = version(package)

molecule = Chem.MolFromSmiles("CC(=O)Oc1ccccc1C(=O)O")
assert molecule is not None
assert 180 < Descriptors.MolWt(molecule) < 181

# Verify local quantum simulation without credentials or hardware charges.
circuit = QuantumCircuit(2)
circuit.h(0)
circuit.cx(0, 1)
probabilities = Statevector.from_instruction(circuit).probabilities()
assert np.allclose(probabilities, [0.5, 0, 0, 0.5])

model = SVC(kernel="precomputed")
model.fit(np.eye(4), [0, 0, 1, 1])
assert np.array_equal(model.predict(np.eye(4)), [0, 0, 1, 1])

report = {"status": "passed", "versions": versions, "aspirin_molecular_weight": Descriptors.MolWt(molecule), "bell_probabilities": probabilities.tolist(), "note": "Environment smoke check only; no ADMET performance measured."}
output = Path(__file__).parent / "environment-check.json"
output.write_text(json.dumps(report, indent=2), encoding="utf-8")
print(json.dumps(report, indent=2))
