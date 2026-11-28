"""One reference/rewrite/compile stage, called only through the supervisor."""
import argparse
import json
import runpy
import time
from pathlib import Path

import numpy as np
import pyzx as zx
from qiskit import QuantumCircuit, qasm2, qpy, transpile
from qiskit.quantum_info import Operator
from qiskit.transpiler import CouplingMap
from rdkit import Chem
from scipy.linalg import expm
from threadpoolctl import threadpool_limits

parser = argparse.ArgumentParser()
parser.add_argument("--request", type=Path, required=True)
args = parser.parse_args()
request = json.loads(args.request.read_text())
root = Path(__file__).resolve().parent
output = Path(request["output"])
output.mkdir(parents=True, exist_ok=True)
assert not (output / "result.json").exists(), "Preserve worker output"
threadpool_limits(limits=1)
stage = request["stage"]
times = {}
started = time.perf_counter()
if stage == "reference":
    mol = Chem.MolFromSmiles(request["smiles"])
    assert mol is not None
    n = mol.GetNumAtoms()
    q = max(1, (n - 1).bit_length())
    adjacency = Chem.GetAdjacencyMatrix(mol, useBO=True).astype(float)
    degree = adjacency.sum(axis=1)
    h = (np.diag(degree) - adjacency) / max(1, degree.max())
    padded = np.zeros((2 ** q, 2 ** q))
    padded[:n, :n] = h
    values, vectors = np.linalg.eigh(padded)
    U = (vectors * np.exp(-1j * request["time"] * values)) @ vectors.T
    assert np.allclose(U, expm(-1j * request["time"] * padded), atol=1e-11)
    channels = np.zeros((n, 10))
    atom_mapping = []
    for i, atom in enumerate(mol.GetAtoms()):
        number = atom.GetAtomicNum()
        channel = {6: 0, 7: 1, 8: 2, 16: 3, 15: 4}.get(number, 5 if number in [9, 17, 35, 53, 85] else 6)
        channels[i, channel] = 1
        channels[i, 7:] = [atom.GetIsAromatic(), atom.GetFormalCharge() > 0, atom.GetFormalCharge() < 0]
        atom_mapping.append({"atom": i, "atomic_number": number, "formal_charge": atom.GetFormalCharge(), "aromatic": atom.GetIsAromatic(), "position_bitstring_msb_first": format(i, f"0{q}b")})
    base = np.r_[channels.sum(axis=0) / n, np.log1p([n, mol.GetNumBonds(), len(Chem.GetMolFrags(mol))])]
    times["matrix_seconds"] = time.perf_counter() - started
    tick = time.perf_counter()
    source = QuantumCircuit(q)
    source.unitary(U, list(range(q)))
    circuit = transpile(source, basis_gates=["rz", "h", "cx"], optimization_level=0, approximation_degree=1.0, unitary_synthesis_method="default", seed_transpiler=0, num_processes=1)
    times["synthesis_seconds"] = time.perf_counter() - tick
    np.savez_compressed(output / "reference.npz", U=U, H=padded, channels=channels, base=base, n=n, q=q)
    (output / "atom-mapping.json").write_text(json.dumps(atom_mapping, indent=2))
    (output / "circuit.qasm").write_text(qasm2.dumps(circuit))
    with (output / "circuit.qpy").open("wb") as stream:
        qpy.dump(circuit, stream)
else:
    reference = Path(request["reference"])
    data = np.load(reference / "reference.npz")
    U, channels, base = data["U"], data["channels"], data["base"]
    n, q = int(data["n"]), int(data["q"])
    if stage == "rewrite":
        tick = time.perf_counter()
        zx_circuit = zx.Circuit.from_qasm((reference / "circuit.qasm").read_text())
        roundtrip = qasm2.loads(zx_circuit.to_basic_gates().to_qasm())
        runpy.run_path(str(root / "zx_verify_matrix.py"), init_globals={"U": U, "V": Operator(roundtrip).data, "n": n, "channels": channels, "base": base})
        times["conversion_seconds"] = time.perf_counter() - tick
        graph = zx_circuit.to_graph()
        graph_before = {"vertices": graph.num_vertices(), "edges": graph.num_edges()}
        tick = time.perf_counter()
        if request["pipeline"] == "zx_full":
            zx.full_reduce(graph)
        else:
            assert request["pipeline"] == "zx_teleport"
            graph = zx.teleport_reduce(graph)
        times["rewrite_seconds"] = time.perf_counter() - tick
        graph_after = {"vertices": graph.num_vertices(), "edges": graph.num_edges()}
        tick = time.perf_counter()
        if request["pipeline"] == "zx_full":
            rewritten = zx.extract_circuit(graph, optimize_czs=True, optimize_cnots=2, up_to_perm=False)
        else:
            rewritten = zx.Circuit.from_graph(graph)
        circuit = qasm2.loads(rewritten.to_basic_gates().to_qasm())
        times["extraction_seconds"] = time.perf_counter() - tick
        (output / "zx-graph-counts.json").write_text(json.dumps({"before": graph_before, "after": graph_after}))
    elif stage == "compile":
        input_folder = Path(request["circuit_input"])
        with (input_folder / "circuit.qpy").open("rb") as stream:
            source = qpy.load(stream)[0]
        coupling = CouplingMap()
        for qubit in range(q):
            coupling.add_physical_qubit(qubit)
        for a in range(q):
            for b in range(q):
                if a != b and (request["target"] == "all_to_all" or abs(a - b) == 1):
                    coupling.add_edge(a, b)
        pre_routing_cx = int(source.count_ops().get("cx", 0))
        tick = time.perf_counter()
        circuit = transpile(source, basis_gates=["rz", "sx", "x", "cx"], coupling_map=coupling, initial_layout=list(range(q)), routing_method="sabre", optimization_level=3, approximation_degree=1.0, seed_transpiler=request["seed"], num_processes=1)
        times["final_compile_seconds"] = time.perf_counter() - tick
        assert circuit.num_qubits == q
        assert set(circuit.count_ops()).issubset({"rz", "sx", "x", "cx"})
        layers = [0] * q
        for instruction in circuit.data:
            wires = [circuit.find_bit(bit).index for bit in instruction.qubits]
            if len(wires) == 2:
                assert tuple(wires) in set(coupling.get_edges())
                layer = max(layers[wires[0]], layers[wires[1]]) + 1
                layers[wires[0]] = layers[wires[1]] = layer
        (output / "resource-counts.json").write_text(json.dumps({"operations": dict(circuit.count_ops()), "total_depth": circuit.depth(), "two_qubit_depth": max(layers), "pre_routing_cx": pre_routing_cx, "localized_starts": n, "end_to_end_all_starts_X_preparation_gates": sum(i.bit_count() for i in range(n)), "end_to_end_all_starts_evolution_cx": n * int(circuit.count_ops().get("cx", 0)), "end_to_end_all_starts_measurements": n * q, "shots_projected_per_start": 8192, "final_layout": circuit.layout.final_index_layout() if circuit.layout else list(range(q))}, indent=2))
    else:
        raise ValueError("Unknown stage")
    (output / "circuit.qasm").write_text(qasm2.dumps(circuit))
    with (output / "circuit.qpy").open("wb") as stream:
        qpy.dump(circuit, stream)
tick = time.perf_counter()
V = Operator.from_circuit(circuit).data
verification = runpy.run_path(str(root / "zx_verify_matrix.py"), init_globals={"U": U, "V": V, "n": n, "channels": channels, "base": base})["checks"]
times["verification_seconds"] = time.perf_counter() - tick
result = {"status": "ok", "stage": stage, "atoms": n, "qubits": q, "seconds": time.perf_counter() - started, "timing": times, "verification": verification}
(output / "result.json").write_text(json.dumps(result, indent=2))
