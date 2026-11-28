import ast
import hashlib
import json
import runpy
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pyzx as zx
from qiskit import QuantumCircuit, qasm2, transpile
from qiskit.quantum_info import Operator
from qiskit.transpiler import CouplingMap
from scipy.linalg import expm
from threadpoolctl import threadpool_limits

root = Path(__file__).resolve().parent
folder = root / "data/zx-pilot-v1/validation" / str(time.time_ns())
folder.mkdir(parents=True)
reports = root / "results/zx-pilot-v1"
assert not (reports / "implementation-freeze.json").exists()
threadpool_limits(limits=1)
scripts = ["zx_verify_matrix.py", "zx_supervise.py", "zx_worker.py", "build_zx_references.py", "run_zx_pilot.py", "validate_zx_pilot.py", "freeze_zx_implementation.py"]
checks = []
for name in scripts:
    tree = ast.parse((root / name).read_text(encoding="utf-8"))
    assert not any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)) for node in ast.walk(tree)), name
checks.append("seven implementation scripts have no custom functions/classes/lambdas")
for name in ["build_zx_references.py", "run_zx_pilot.py"]:
    result = subprocess.run([sys.executable, str(root / name)], capture_output=True, text=True)
    assert result.returncode != 0 and "Explicit --" in result.stderr
checks.append("default source-builder and benchmark commands refuse execution")

# Independent matrix checks and negative controls.
H = np.array([[1., -1.], [-1., 1.]])
channels = np.zeros((2, 10))
channels[:, 0] = 1
base = np.zeros(13)
for t in [1, 2, 4]:
    U = expm(-1j * t * H)
    assert np.isclose(abs(U[1, 0]) ** 2, np.sin(t) ** 2)
    runpy.run_path(str(root / "zx_verify_matrix.py"), init_globals={"U": U, "V": U * np.exp(0.71j), "n": 2, "channels": channels, "base": base})
checks.append("analytic two-node walk and global-phase alignment")
bad = U @ np.diag([1, np.exp(0.01j)])
rejected = False
try:
    runpy.run_path(str(root / "zx_verify_matrix.py"), init_globals={"U": U, "V": bad, "n": 2, "channels": channels, "base": base})
except AssertionError:
    rejected = True
assert rejected
checks.append("changed rotation rejected even when computational-basis probabilities match")
U = np.eye(4, dtype=complex)
V = U.copy()
V[[2, 3]] = V[[3, 2]]
rejected = False
try:
    runpy.run_path(str(root / "zx_verify_matrix.py"), init_globals={"U": U, "V": V, "n": 3, "channels": np.ones((3, 10)), "base": base})
except AssertionError:
    rejected = True
assert rejected
checks.append("padded-state leakage and changed permutation rejected")
arbitrary = QuantumCircuit(3)
arbitrary.h(0)
arbitrary.rz(np.sqrt(2), 0)
arbitrary.cx(0, 2)
arbitrary.rz(np.pi / 7, 2)
arbitrary.h(1)
parsed = zx.Circuit.from_qasm(qasm2.dumps(arbitrary))
roundtrip = qasm2.loads(parsed.to_basic_gates().to_qasm())
assert Operator(arbitrary).equiv(Operator(roundtrip))
checks.append("irrational/arbitrary-angle QASM-PyZX roundtrip")
coupling = CouplingMap.from_line(3, bidirectional=True)
routed = transpile(arbitrary, basis_gates=["rz", "sx", "x", "cx"], coupling_map=coupling, initial_layout=[2, 0, 1], routing_method="sabre", optimization_level=3, seed_transpiler=1, num_processes=1)
assert Operator(arbitrary).equiv(Operator.from_circuit(routed))
assert routed.layout.initial_index_layout() != [0, 1, 2]
checks.append("nonidentity initial/final layout and endian handling via logical Operator")
for j in range(8):
    preparation = QuantumCircuit(3)
    for bit in range(3):
        if (j >> bit) & 1:
            preparation.x(bit)
    column = Operator(preparation).data[:, 0]
    assert np.argmax(abs(column)) == j and preparation.count_ops().get("x", 0) == j.bit_count()
checks.append("every localized start and X-gate preparation obey little-endian position encoding")

# Exercise the actual workers on synthetic molecules, never selected pilot molecules.
cases = ["CC", "CCO", "C.C"]
completed_compiles = 0
for index, smiles in enumerate(cases):
    reference = folder / f"reference-{index}"
    request = {"stage": "reference", "smiles": smiles, "time": 1, "output": str(reference)}
    path = folder / f"reference-{index}-request.json"
    path.write_text(json.dumps(request))
    outcome = runpy.run_path(str(root / "zx_supervise.py"), init_globals={"request_path": path})["outcome"]
    assert outcome["status"] == "ok", (reference / "worker.log").read_text(encoding="utf-8")
    data = np.load(reference / "reference.npz")
    if smiles == "CCO":
        assert data["U"].shape == (4, 4) and np.isclose(data["U"][3, 3], 1)
    if smiles == "C.C":
        assert np.allclose(data["U"], np.eye(2))
    for pipeline in ["standard", "zx_full", "zx_teleport"]:
        circuit_input = reference
        if pipeline != "standard":
            circuit_input = folder / f"rewrite-{index}-{pipeline}"
            request = {"stage": "rewrite", "reference": str(reference), "pipeline": pipeline, "output": str(circuit_input)}
            path = folder / f"rewrite-{index}-{pipeline}-request.json"
            path.write_text(json.dumps(request))
            outcome = runpy.run_path(str(root / "zx_supervise.py"), init_globals={"request_path": path})["outcome"]
            assert outcome["status"] == "ok", (circuit_input / "worker.log").read_text(encoding="utf-8")
        for target in ["line", "all_to_all"]:
            destination = folder / f"compile-{index}-{pipeline}-{target}"
            request = {"stage": "compile", "reference": str(reference), "circuit_input": str(circuit_input), "pipeline": pipeline, "target": target, "seed": 1, "output": str(destination)}
            path = folder / f"compile-{index}-{pipeline}-{target}-request.json"
            path.write_text(json.dumps(request))
            outcome = runpy.run_path(str(root / "zx_supervise.py"), init_globals={"request_path": path})["outcome"]
            assert outcome["status"] == "ok", (destination / "worker.log").read_text(encoding="utf-8")
            result = json.loads((destination / "resource-counts.json").read_text())
            n, q = int(data["n"]), int(data["q"])
            assert result["end_to_end_all_starts_measurements"] == n * q
            assert result["end_to_end_all_starts_X_preparation_gates"] == sum(j.bit_count() for j in range(n))
            assert result["end_to_end_all_starts_evolution_cx"] == n * result["operations"].get("cx", 0)
            completed_compiles += 1
    print("Synthetic", smiles, "all pipeline/target checks passed", flush=True)
assert completed_compiles == 18
checks.extend(["three synthetic reference sources: two-node, non-power-of-two and disconnected zero-degree", "both actual ZX rewrite/extraction workers preserve the reference matrices and summaries", "all18 synthetic final compiles pass topology/basis/layout/correctness checks", "full localized-start preparation/evolution/measurement accounting"])

# Test the supervisor with disposable synthetic workers and strict test caps.
for kind in ["timeout", "memory_limit"]:
    dummy = folder / f"dummy-{kind}.py"
    dummy.write_text("import time\ntime.sleep(5)\n" if kind == "timeout" else "import time\na=bytearray(64*1024**2)\ntime.sleep(5)\n")
    destination = folder / kind
    path = folder / f"{kind}-request.json"
    path.write_text(json.dumps({"output": str(destination)}))
    context = {"request_path": path, "worker_path": dummy, "wall_limit": 0.2 if kind == "timeout" else 4, "memory_limit": 8 * 1024 ** 3 if kind == "timeout" else 32 * 1024 ** 2}
    outcome = runpy.run_path(str(root / "zx_supervise.py"), init_globals=context)["outcome"]
    assert outcome["status"] == kind, outcome
checks.append("external supervisor enforces wall timeout and sampled RSS threshold")
preserved = False
try:
    runpy.run_path(str(root / "zx_supervise.py"), init_globals=context)
except AssertionError:
    preserved = True
assert preserved
checks.append("supervisor refuses overwriting a completed job")
report = {"date": "2026-11-28", "status": "passed", "synthetic_only": True, "selected_pilot_comparisons_executed": False, "synthetic_final_compiles": completed_compiles, "fixture": folder.relative_to(root).as_posix(), "checks": checks, "script_sha256": {}}
for name in scripts:
    report["script_sha256"][name] = hashlib.sha256((root / name).read_bytes()).hexdigest()
(reports / "implementation-validation.json").write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
