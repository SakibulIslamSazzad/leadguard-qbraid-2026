# ZX molecular-walk resource pilot, version 1

Prepared 27 November 2026. The machine-readable specification is `zx_pilot_protocol.json`. This stage freezes the question, structure-only selection and planned jobs. It does not install dependencies, synthesize circuits, fit models, read labels or run quantum hardware.

## Question and boundary

Can a fixed ZX rewrite pipeline reduce the routed two-qubit resources of molecular graph-walk circuits while preserving their unitary and molecular walk summaries? This investigates compiler feasibility, not improved hERG prediction. The completed predictive study and its consumed holdout remain unchanged. No claim of a new quantum algorithm, biological benefit, prospective drug discovery or quantum speedup follows from this pilot.

ZX rewriting can simplify circuits but extraction can also increase CNOT counts, as the [PyZX documentation](https://pyzx.readthedocs.io/en/stable/simplify.html) explains. We therefore retain every planned case, including failed conversions and increased resource costs. Existing [ZX architecture-search research](https://arxiv.org/abs/2406.01095) concerns a different intervention; our pilot preserves the computation rather than searching for a new predictive model.

## Label-free sample

Use seed-1 membership structures, restricting to initial-training and pool partitions. Exclude test and calibration structures from pilot selection. Read no label files, prediction files, acquisition histories, model settings or performance tables. Select two parents from each atom-count stratum **1–24, 25–40, 41–48 and 49–128**, using the lowest fixed SHA256 ranks of `zx-pilot-v1|candidate_id`. Stop if any stratum lacks two candidates; do not silently fill from another stratum.

Before the first freeze, the proposed 65–128 stratum had only one eligible parent and the selector stopped. The final strata have 211/2460/182/28 eligible parents, respectively. This structure-count feasibility adjustment occurred before circuit outcomes, without accessing labels or predictions. No failed selection or prior freeze was overwritten.

The sample intentionally balances sizes; it is not representative of molecule prevalence. Exact selected structures and IDs stay in ignored `data/zx-pilot-v1/`. Share aggregate eligibility and selected sizes in `results/zx-pilot-v1/selection-audit.csv`. IDs and source hashes are frozen before circuit outcomes.

## Circuit construction and comparison

Keep the previous bond-weighted normalized Laplacian and invariant atom-channel summaries. For n atoms use `max(1,ceil(log2(n)))` position qubits, zero-pad the Hamiltonian, and construct `exp(-itH)` at **t=1,2,4**. Padding evolves as identity. These are graph dynamics, not molecular electronic-structure calculations.

Produce 24 dense reference unitaries and verify eigendecomposition against independent matrix exponentiation. Synthesize each once into a shared `rz/h/cx` circuit with exact-approximation settings and a fixed synthesis seed. Freeze those references before comparing compilers. Every pipeline receives the identical shared source:

| Pipeline | Rewrite before the same final compiler |
|---|---|
| Standard | None |
| ZX full, primary | `full_reduce` then fixed circuit extraction |
| ZX teleport, secondary | `teleport_reduce` then circuit reconstruction |

Arbitrary phases must be preserved within the fixed tolerances. Do not round to Clifford+T or apply Clifford+T-only optimization routines; the [PyZX API restrictions](https://pyzx.readthedocs.io/en/stable/api.html) matter for these continuous-time circuits.

All branches finish with Qiskit level-3 compilation to `rz/sx/x/cx`, identity initial layout, SABRE routing, approximation degree 1.0 and seeds **1,2,3**. The primary target is a fixed bidirectional line; all-to-all is secondary. This follows the documented [Qiskit pass-manager controls](https://quantum.cloud.ibm.com/docs/en/api/qiskit/qiskit.transpiler.generate_preset_pass_manager). The resolved pinned environment, rather than a moving documentation version, governs execution.

There are **432 planned final compilations**: 8 molecules × 3 times × 3 pipelines × 2 targets × 3 seeds. Reuse a given ZX rewrite across its final compiler seeds/targets and disclose raw/amortized times. Common synthesis, ZX conversion/rewrite/extraction, final routing and verification are separately timed. Fixed final compiler settings do not imply equal total compilation effort.

## Correctness and resources

Check common synthesis, ZX roundtrip and final routed circuits against the intended matrix, undoing final layouts and aligning global phase. Require normalized Frobenius error at most **1e-8**, operator-norm error at most **1e-7**, every physical-start distribution's total variation error at most **1e-7**, padding leakage at most **1e-10**, and maximum walk-summary error at most **1e-6**. Verify unitarity, gate basis, topology and qubit count. Synthetic endian/layout, padding, disconnected-graph, arbitrary-angle and deliberately incorrect-circuit tests come before execution.

The primary metric is relative routed evolution-only CX reduction for ZX full versus standard on the line. Take the median across compiler seeds, mean across the three times within each molecule, then median across eight molecules. Report every case, including zero-baseline counts. A positive pilot requires all primary cases to pass correctness/resource limits, **at least 20% median CX reduction**, improvements in **at least six of eight molecules**, and median two-qubit-depth ratio **at most 1.05**. These are engineering targets; no significance or power claim is planned. ZX teleport cannot replace the primary intervention after outcomes are known.

Also report one-qubit gates, total depth, two-qubit-layer depth, pre-routing counts, ZX graph sizes, compilation time and qualified memory measurements. End-to-end accounting includes every localized atom start, its X-gate preparation and all-qubit measurement. Channel summaries average localized-start probabilities classically; there is no free coherent preparation or free feature readout. An 8192-shot-per-setting total is a projection only, not an executed experiment.

An external supervisor must enforce **300 seconds per stage**, **8 GiB per worker**, one worker and one numerical thread. Report upstream failures in all downstream planned records; no successful-case-only summary or outcome-driven substitutions. Any failed primary case prevents a primary success claim. No cloud/QPU costs are incurred in this phase.

## Freeze and next stage

`freeze_zx_pilot_protocol.py` is a top-to-bottom script with no custom functions/classes. It selects structures, writes the 432-job plan, verifies the selection and freezes hashes. Rerunning verifies existing hashes without rewriting the selection. Prior study inputs and scientific files are not modified.

Next, create an isolated `.venv-zx-pilot`, resolve and pin PyZX plus all dependencies without changing the completed study environment, implement and validate the construction/compiler/verifier/supervisor scripts, then freeze their code and the 24 reference-source artifacts **before** obtaining comparative compiler results. A compatibility problem or scientific rule change requires a dated amendment.

Noise, finite-shot and QPU experiments are outside phase 1. Any later extension must freeze its own noise channels, rates, starts, shot budgets and backend choices before outcomes. Lower CX counts alone do not establish greater fidelity or predictive benefit.

Figures, if produced later, use Times New Roman, standard blue `#2465B6`, ZX full red `#C53645`, ZX teleport green `#16815B`, with PNG 300 dpi, TrueType PDF and SVG text.
