# ZX interoperability and verification followup proposal

The completed version-1 run retains all 432 planned final records: 336 valid, 72 blocked by failed rewrite stages and 24 rejected after final compilation. The primary engineering criterion was not met. Do not replace that result with successful-case-only gate reductions.

Two distinct issues need investigation before a separately versioned rerun:

1. **Import compatibility and precision.** Twelve rewrite stages rejected scientific-notation QASM phase literals, blocking 72 downstream cases. Expanding a literal into exact decimal text avoids the lexical issue, but synthetic testing showed that PyZX's phase parsing can also introduce excessive small-angle error. The decimal-only shortcut was rejected. A direct common-basis gate import using non-denominator-limited `Fraction` phases passed four synthetic angle cases at 1e-12 normalized matrix error. This is an unactivated proposal, not a validated replacement on the selected molecules or a demonstrated optimization improvement.
2. **Final compilation fidelity.** Twenty-four final cases failed the frozen matrix/feature verifier: twelve standard, three ZX full and nine ZX teleport. The root cause has not been established. Inspect stage-wise matrices, layout interpretation and final compiler transformations using independent synthetic reproductions. Do not attribute these failures exclusively to ZX, relax tolerances or assume that a parser change fixes them.

Proposed next stage: preserve all version-1 files; reproduce each failure class synthetically; validate import, layout and final-compilation semantics; then document and freeze a version-2 compatibility amendment before any selected-molecule comparison is rerun. Retain the same molecules, times, compiler targets/seeds, primary pipeline, aggregation and tolerances unless a separate scientific justification is recorded. State explicitly that version 2 follows inspection of version-1 outcomes.

The candidate helpers `zx_decimal_adapter_proposal.py`, `zx_exact_import_proposal.py` and `validate_zx_decimal_proposal.py` do not participate in the frozen benchmark. The synthetic regression report is local under `data/zx-pilot-v1/decimal-proposal-regression.json`. Its tests do not read selected-molecule circuits or labels. No version-2 benchmark has been executed.

For submission, retain the completed predictive study's negative result and describe this pilot as a compiler interoperability/correctness finding. Startup eligibility remains pending the organizers' response reported by the user; no eligibility approval has been received in this conversation.
