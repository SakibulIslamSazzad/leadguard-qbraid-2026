# ZX pilot implementation

Implementation date: 28 November 2026. Scientific specification and selected structures remain those in `zx_pilot_protocol.json` and `results/zx-pilot-v1/protocol-freeze.json`.

The new `.venv-zx-pilot` is isolated from the completed prediction-study environment. `zx-pilot-requirements-lock.txt` pins the resolved installation, including PyZX 0.10.8 and the original Qiskit/RDKit/NumPy/SciPy versions. No cloud jobs or paid hardware execution are part of this stage.

All seven implementation scripts use top-to-bottom Python, with no custom functions, classes or lambdas:

| Script | Purpose |
|---|---|
| `zx_verify_matrix.py` | Check unitarity, global phase, matrix error, distributions, leakage and channel summaries |
| `zx_supervise.py` | Launch one worker, monitor wall time and process-tree memory, preserve failure records |
| `zx_worker.py` | Prepare one shared reference, rewrite one circuit, or compile one pipeline/target/seed |
| `validate_zx_pilot.py` | Synthetic analytic, conversion, layout, negative-control and supervisor tests |
| `build_zx_references.py` | Prepare and freeze all 24 common sources without comparing pipelines |
| `freeze_zx_implementation.py` | Verify dependency versions, validation evidence, protocol and reference artifacts; freeze code |
| `run_zx_pilot.py` | Explicitly gated subsequent benchmark; write all 432 planned final records |

The installed PyZX `teleport_reduce` returns the rewritten graph; the adapter explicitly uses that return value. Arbitrary phases pass through QASM roundtrips and matrix checks. Final verification uses Qiskit's logical `Operator.from_circuit`, accounting for initial and final layouts. No phase snapping or Clifford+T-only optimizer is used.

Two-qubit depth is the circuit dependency depth after ignoring one-qubit instructions: update the latest two-qubit layer on each CX's two wires. Resource accounting includes per-start preparation X gates and measurements separately from the primary evolution-only CX metric. Measurements and 8192 shots per setting are projected accounting, not executed sampling.

The external supervisor limits a stage to 300 seconds and terminates it when observed process-tree RSS exceeds 8 GiB. It polls every 50 ms; this is an enforced sampled threshold, not an operating-system hard allocation cap. Shared pages can be double-counted and transient between-poll peaks missed. Logs distinguish this sampled process-memory measure from static artifact sizes. All numerical/thread settings are fixed to one thread before worker imports; execution is sequential.

Validation uses synthetic molecules only (CC, CCO, C.C), including one-qubit, padded three-atom and disconnected zero-degree cases, all three pipelines and both targets. Independent tests cover arbitrary/irrational rotations, nonidentity layouts, little-endian localized starts, global phase, a changed rotation with unchanged basis probabilities, timeout and memory termination, and refusal to overwrite completed jobs. Synthetic compilation is software testing and is not a result on the selected eight molecules.

Common reference preparation is permitted before comparison: it creates each intended matrix, atom mapping and the shared level-0 synthesized source, verifies against independent matrix exponentiation and freezes QASM/QPY/NPZ hashes. This does not run ZX rewrites or final baseline/intervention compilations on selected molecules. A failed reference blocks implementation release.

Commands for this implementation stage:

```powershell
.\.venv-zx-pilot\Scripts\python.exe validate_zx_pilot.py
.\.venv-zx-pilot\Scripts\python.exe build_zx_references.py --prepare
.\.venv-zx-pilot\Scripts\python.exe freeze_zx_implementation.py
```

After all three stages succeed, the separately authorized comparison command is:

```powershell
.\.venv-zx-pilot\Scripts\python.exe run_zx_pilot.py --execute
```

The benchmark command is documented here, not executed by implementation preparation. It rechecks every frozen artifact and refuses an existing benchmark directory. It caches each rewrite once per common source and generates all six target/seed records per pipeline, marking upstream failures explicitly. Failed primary cases prevent a success claim; secondary teleport results cannot replace the primary pipeline.

Outputs and per-stage raw circuits stay in ignored `data/zx-pilot-v1/`. Shared reports contain aggregate validation, reference preparation and hash manifests. `HACKATHON_ALIGNMENT.md` explains why this resource pilot supports, rather than establishes, the drug-discovery application's proposed quantum contribution.
