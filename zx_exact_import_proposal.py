"""Unactivated adapter proposal for the frozen common-source rz/h/cx basis."""
from fractions import Fraction
import math

import pyzx as zx

zx_circuit = zx.Circuit(circuit.num_qubits)
for instruction in circuit.data:
    wires = [circuit.find_bit(bit).index for bit in instruction.qubits]
    name = instruction.operation.name
    if name == "h":
        zx_circuit.add_gate("HAD", wires[0])
    elif name == "cx":
        zx_circuit.add_gate("CNOT", wires[0], wires[1])
    elif name == "rz":
        # Preserve the binary-float angle/pi ratio as a Fraction, without denominator limiting.
        phase = Fraction(float(instruction.operation.params[0]) / math.pi)
        zx_circuit.add_gate("ZPhase", wires[0], phase=phase)
    else:
        raise ValueError("Unexpected common-source gate: " + name)
# Global phase is deliberately omitted; every comparison explicitly aligns it.
