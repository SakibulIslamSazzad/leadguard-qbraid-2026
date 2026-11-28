"""Post-v1 diagnostics; no benchmark replacement or changes to v1 files."""
import hashlib
import json
import runpy
from pathlib import Path

import numpy as np
import pandas as pd
from qiskit import QuantumCircuit, qpy, transpile
from qiskit.quantum_info import Operator
from qiskit.synthesis.two_qubit.two_qubit_decompose import TwoQubitWeylDecomposition
from qiskit.transpiler import CouplingMap, generate_preset_pass_manager
from threadpoolctl import threadpool_limits

root = Path(__file__).resolve().parent
reports = root / "results/zx-followup-v2"
local = root / "data/zx-followup-v2"
freeze = json.loads((reports / "diagnostic-freeze.json").read_text())
for name, expected in freeze["sha256"].items():
    assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
assert not (reports / "fidelity-diagnostics-complete.json").exists()
threadpool_limits(limits=1)
table = pd.read_csv(root / "results/zx-pilot-v1/compilation-records.csv")
failed = table[table.status == "worker_error"].sort_values(["candidate_id", "time", "pipeline", "target", "seed"])
assert len(failed) == 24
rows = []
for row in failed.itertuples():
    key = row.candidate_id.replace(":", "-") + f"-t{row.time}"
    reference = root / "data/zx-pilot-v1/references" / key
    circuit_input = reference if row.pipeline == "standard" else root / "data/zx-pilot-v1/benchmark" / f"{key}-{row.pipeline}"
    compiled_path = root / "data/zx-pilot-v1/benchmark" / f"{key}-{row.pipeline}-{row.target}-{row.seed}" / "circuit.qpy"
    data = np.load(reference / "reference.npz")
    U = data["U"]
    with (circuit_input / "circuit.qpy").open("rb") as stream:
        source = qpy.load(stream)[0]
    with compiled_path.open("rb") as stream:
        compiled = qpy.load(stream)[0]
    variants = {"source_logical": Operator.from_circuit(source).data, "compiled_logical": Operator.from_circuit(compiled).data, "compiled_raw": Operator(compiled).data}
    record = {"candidate_id": row.candidate_id, "time": row.time, "pipeline": row.pipeline, "target": row.target, "seed": row.seed}
    for name, V in variants.items():
        aligned = V * np.exp(-1j * np.angle(np.vdot(U, V)))
        record[name + "_frobenius"] = float(np.linalg.norm(U - aligned) / np.sqrt(len(U)))
    record["layout"] = str(compiled.layout.final_index_layout())
    rows.append(record)
pd.DataFrame(rows).to_csv(reports / "all24-failure-reconciliation.csv", index=False)

# Fixed causal controls on the first standard-baseline failure; not resource selection.
case = failed[failed.pipeline == "standard"].iloc[0]
key = case.candidate_id.replace(":", "-") + f"-t{case.time}"
reference = root / "data/zx-pilot-v1/references" / key
data = np.load(reference / "reference.npz")
U, n, q = data["U"], int(data["n"]), int(data["q"])
with (reference / "circuit.qpy").open("rb") as stream:
    source = qpy.load(stream)[0]
coupling = CouplingMap()
for a in range(q):
    coupling.add_physical_qubit(a)
for a in range(q):
    for b in range(q):
        if a != b and (case.target == "all_to_all" or abs(a - b) == 1):
            coupling.add_edge(a, b)
controls = [("reproduce_level3", 3, True, False), ("level3_nonzero_inputs", 3, False, False), ("level3_without_final_optimization", 3, True, True), ("level0", 0, True, False), ("level1", 1, True, False), ("level2", 2, True, False)]
control_rows = []
for label, level, zero, omit in controls:
    manager = generate_preset_pass_manager(optimization_level=level, basis_gates=["rz", "sx", "x", "cx"], coupling_map=coupling, initial_layout=list(range(q)), routing_method="sabre", approximation_degree=1.0, seed_transpiler=int(case.seed), qubits_initially_zero=zero)
    if omit:
        manager.optimization = None
    candidate = manager.run(source, num_processes=1)
    with (local / (label + ".qpy")).open("wb") as stream:
        qpy.dump(candidate, stream)
    V = Operator.from_circuit(candidate).data
    phase = np.angle(np.vdot(U, V))
    error = float(np.linalg.norm(U - V * np.exp(-1j * phase)) / np.sqrt(len(U)))
    passed = True
    try:
        values = runpy.run_path(str(root / "zx_verify_matrix.py"), init_globals={"U": U, "V": V, "n": n, "channels": data["channels"], "base": data["base"]})["checks"]
    except AssertionError:
        passed = False
    control_rows.append({"control": label, "candidate_id": case.candidate_id, "time": int(case.time), "target": case.target, "seed": int(case.seed), "normalized_frobenius": error, "all_frozen_tolerances_pass": passed})
    print(label, error, passed, flush=True)
pd.DataFrame(control_rows).to_csv(reports / "fixed-compiler-controls.csv", index=False)

# Independent tiny two-qubit gates distinguish fidelity specialization from wire layout.
synthetic_rows = []
for angle in [1e-7, 1e-5, 1e-4, 1e-3]:
    for kind in ["rzz_near_identity", "cnot_with_small_rzz"]:
        circuit = QuantumCircuit(2)
        if kind == "cnot_with_small_rzz":
            circuit.cx(0, 1)
        circuit.rzz(angle, 0, 1)
        target = Operator(circuit).data
        for fidelity in ["default", "none"]:
            decomposition = TwoQubitWeylDecomposition(target) if fidelity == "default" else TwoQubitWeylDecomposition(target, fidelity=None)
            candidate = Operator(decomposition.circuit()).data
            phase = np.angle(np.vdot(target, candidate))
            error = float(np.linalg.norm(target - candidate * np.exp(-1j * phase)) / 2)
            synthetic_rows.append({"angle": angle, "kind": kind, "method": "Weyl_" + fidelity, "normalized_frobenius": error, "passes_matrix_frobenius": error <= 1e-8})
        for level in [0, 3]:
            candidate = transpile(circuit, basis_gates=["rz", "sx", "x", "cx"], optimization_level=level, approximation_degree=1.0, qubits_initially_zero=False, seed_transpiler=1, num_processes=1)
            V = Operator.from_circuit(candidate).data
            phase = np.angle(np.vdot(target, V))
            error = float(np.linalg.norm(target - V * np.exp(-1j * phase)) / 2)
            synthetic_rows.append({"angle": angle, "kind": kind, "method": f"transpile_level{level}", "normalized_frobenius": error, "passes_matrix_frobenius": error <= 1e-8})
pd.DataFrame(synthetic_rows).to_csv(reports / "synthetic-small-angle-controls.csv", index=False)
(reports / "fidelity-diagnostics-complete.json").write_text(json.dumps({"status": "COMPLETE", "saved_failure_cases": 24, "compiler_controls": len(control_rows), "synthetic_controls": len(synthetic_rows), "v1_modified": False, "resource_benchmark_rerun": False}, indent=2))
