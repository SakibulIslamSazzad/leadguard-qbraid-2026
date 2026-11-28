"""Synthetic regression only; never read or rewrite the frozen selected circuits."""
import hashlib
import json
import runpy
from pathlib import Path

import numpy as np
import pyzx as zx
from qiskit import qasm2
from qiskit.quantum_info import Operator

root = Path(__file__).resolve().parent
cases = ["7.404875611363715e-05", "-2.3e-07", "1e-12", "3.7E+01"]
results = []
for literal in cases:
    qasm = 'OPENQASM 2.0;\ninclude "qelib1.inc";\nqreg q[2];\nh q[0];\nrz(' + literal + ') q[0];\ncx q[0],q[1];\n'
    reference = Operator(qasm2.loads(qasm)).data
    unadapted_parses = True
    try:
        zx.Circuit.from_qasm(qasm)
    except (TypeError, ValueError):
        unadapted_parses = False
    adapted = runpy.run_path(str(root / "zx_decimal_adapter_proposal.py"), init_globals={"qasm": qasm})
    parsed = zx.Circuit.from_qasm(adapted["qasm"])
    candidate = Operator(qasm2.loads(parsed.to_basic_gates().to_qasm())).data
    phase = np.angle(np.vdot(reference, candidate))
    error = float(np.linalg.norm(reference - np.exp(-1j * phase) * candidate) / np.sqrt(len(reference)))
    assert adapted["replaced_literals"] == 1
    direct = runpy.run_path(str(root / "zx_exact_import_proposal.py"), init_globals={"circuit": qasm2.loads(qasm)})["zx_circuit"]
    direct_matrix = Operator(qasm2.loads(direct.to_basic_gates().to_qasm())).data
    direct_phase = np.angle(np.vdot(reference, direct_matrix))
    direct_error = float(np.linalg.norm(reference - np.exp(-1j * direct_phase) * direct_matrix) / np.sqrt(len(reference)))
    assert direct_error <= 1e-12
    results.append({"synthetic_literal": literal, "unadapted_parses": unadapted_parses, "decimal_adapted_parses": True, "decimal_normalized_frobenius_error": error, "decimal_meets_frozen_tolerance": bool(error <= 1e-8), "direct_import_normalized_frobenius_error": direct_error})
report = {"status": "DECIMAL_SHORTCUT_REJECTED_DIRECT_IMPORT_SYNTHETIC_ONLY_NOT_ACTIVATED", "cases": results, "frozen_benchmark_modified": False, "selected_molecule_circuits_read": False, "proposal_sha256": hashlib.sha256((root / "zx_decimal_adapter_proposal.py").read_bytes()).hexdigest(), "direct_import_proposal_sha256": hashlib.sha256((root / "zx_exact_import_proposal.py").read_bytes()).hexdigest(), "validation_script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
(root / "data/zx-pilot-v1/decimal-proposal-regression.json").write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
