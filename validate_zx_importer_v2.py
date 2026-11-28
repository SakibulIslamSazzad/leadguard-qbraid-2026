"""Direct import validation; no selected-molecule optimization or resource comparison."""
import hashlib
import json
import runpy
from pathlib import Path

import numpy as np
import pandas as pd
import pyzx as zx
from qiskit import QuantumCircuit, qasm2, qpy
from qiskit.quantum_info import Operator
from threadpoolctl import threadpool_limits

root = Path(__file__).resolve().parent
reports = root / "results/zx-followup-v2"
local = root / "data/zx-followup-v2"
freeze = json.loads((reports / "diagnostic-freeze.json").read_text())
for name, expected in freeze["sha256"].items():
    assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
assert not (reports / "import-validation-complete.json").exists()
threadpool_limits(limits=1)
rows = []
for reference in sorted((root / "data/zx-pilot-v1/references").iterdir()):
    if not reference.is_dir():
        continue
    data = np.load(reference / "reference.npz")
    with (reference / "circuit.qpy").open("rb") as stream:
        circuit = qpy.load(stream)[0]
    direct = runpy.run_path(str(root / "zx_exact_import_proposal.py"), init_globals={"circuit": circuit})["zx_circuit"]
    text = direct.to_basic_gates().to_qasm()
    destination = local / "imports"
    destination.mkdir(exist_ok=True)
    (destination / (reference.name + ".qasm")).write_text(text)
    V = Operator(qasm2.loads(text)).data
    checks = runpy.run_path(str(root / "zx_verify_matrix.py"), init_globals={"U": data["U"], "V": V, "n": int(data["n"]), "channels": data["channels"], "base": data["base"]})["checks"]
    rows.append({"source": reference.name, **checks})
    print(reference.name, "direct import passed", flush=True)
assert len(rows) == 24
pd.DataFrame(rows).to_csv(reports / "all24-direct-import-checks.csv", index=False)

# Rewriting synthetic circuits is validation only, not the selected-molecule benchmark.
rng = np.random.default_rng(20261128)
synthetic = []
angles = [1e-12, -2.3e-7, 7.404875611363715e-5, np.sqrt(2), -np.pi / 7, 37.0]
for q in range(1, 7):
    for index, angle in enumerate(angles):
        circuit = QuantumCircuit(q)
        circuit.global_phase = 0.37
        for wire in range(q):
            circuit.h(wire)
            circuit.rz(angle if wire == 0 else float(rng.normal()), wire)
            if wire:
                circuit.cx(wire - 1, wire)
        U = Operator(circuit).data
        direct = runpy.run_path(str(root / "zx_exact_import_proposal.py"), init_globals={"circuit": circuit})["zx_circuit"]
        for method in ["roundtrip", "zx_full", "zx_teleport"]:
            candidate = direct
            if method != "roundtrip":
                graph = direct.to_graph()
                if method == "zx_full":
                    zx.full_reduce(graph)
                    candidate = zx.extract_circuit(graph, optimize_czs=True, optimize_cnots=2, up_to_perm=False)
                else:
                    graph = zx.teleport_reduce(graph)
                    candidate = zx.Circuit.from_graph(graph)
            V = Operator(qasm2.loads(candidate.to_basic_gates().to_qasm())).data
            channels = np.zeros((2 ** q, 10))
            channels[:, 0] = 1
            checks = runpy.run_path(str(root / "zx_verify_matrix.py"), init_globals={"U": U, "V": V, "n": 2 ** q, "channels": channels, "base": np.zeros(13)})["checks"]
            synthetic.append({"qubits": q, "angle_case": index, "method": method, **checks})
unsupported = QuantumCircuit(1)
unsupported.rx(0.1, 0)
rejected = False
try:
    runpy.run_path(str(root / "zx_exact_import_proposal.py"), init_globals={"circuit": unsupported})
except ValueError:
    rejected = True
assert rejected and len(synthetic) == 108
pd.DataFrame(synthetic).to_csv(reports / "synthetic-import-and-rewrite-checks.csv", index=False)
(reports / "import-validation-complete.json").write_text(json.dumps({"status": "PASSED_EXISTING_TOLERANCES", "frozen_sources_checked": 24, "synthetic_cases": 108, "unsupported_gate_rejected": True, "v1_modified": False, "selected_molecule_rewrites_executed": False, "resource_benchmark_rerun": False}, indent=2))
print("All24 source imports and108 synthetic cases passed unchanged tolerances.")
