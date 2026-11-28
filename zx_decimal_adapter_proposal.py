"""Unactivated proposal: rewrite scientific numeric literals as exact decimal strings."""
import re
from decimal import Decimal

original_qasm = qasm
numeric_literals = list(re.finditer(r"(?<![A-Za-z0-9_])[-+]?(?:\d+\.\d*|\.\d+|\d+)[eE][-+]?\d+", qasm))
for match in reversed(numeric_literals):
    replacement = format(Decimal(match.group()), "f")
    assert Decimal(replacement) == Decimal(match.group())
    qasm = qasm[:match.start()] + replacement + qasm[match.end():]
assert not re.search(r"(?<![A-Za-z0-9_])[-+]?(?:\d+\.\d*|\.\d+|\d+)[eE][-+]?\d+", qasm)
replaced_literals = len(numeric_literals)
