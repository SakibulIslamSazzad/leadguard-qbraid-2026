# Internal independent-route review

Scope: review of the residual-aware derivation by a second mathematical route, synthetic edge-case checks, and independent Lean kernel checking of the supplied formal statements. This is not external human peer review and does not certify scientific novelty.

## Findings

1. The proposed bound is valid under explicit nonnegative Frobenius upper bounds, without assuming either matrix unitary. The Gram residual bounds the real diagonal deviation of each column's squared norm. Its norm bound is over the full padded matrix.
2. The mass correction is essential for the half-L1 event argument. With p=(1.04), q=(1), weight=(1), event error 0.04 exceeds half-L1 0.02. The correct event inequality includes half the absolute mass difference.
3. An independent centered-weight derivation writes the event as `sum (w-1/2)(p-q) + (1/2)sum(p-q)`. Triangle inequality and |w-1/2|<=1/2 give the same event bound. Lean instead sums pointwise upper/lower inequalities; the routes agree.
4. Unit global phase preserves both squared magnitudes and Gram residual. Frobenius error may be evaluated after one such phase; there is no phase-dependent renormalization of outcomes.
5. Nonnegative source averages with max(source count,1) cannot amplify a uniform event bound. This covers absent channels. Physical masks remain zero on padding; the all-index global-return theorem must not be confused with a physical-only average.
6. Bounds apply to raw summaries. Fixed positive scaling has a separate checked scalar bound. Fitted kernels, predictors, refits and acquisition stability require additional reasoning.

## Checks and disposition

The synthetic script passed 320 deterministic cases at dimensions 1,2,3,8, including nonunitary/singular inputs, overlapping fractional channels, absent channels, masks and phases. Its floating-point tolerance is explicitly for sanity checks only and is unrelated to frozen benchmark thresholds. The Lean extension passed all 16 theorem/axiom audits with only the disclosed standard logical dependencies and no admitted proofs or added axioms. The unchanged foundation contributes 36 previously checked declarations.

**Disposition:** the conditional residual-aware matrix-to-summary theorem and normalized transfer corollary are verified mathematical artifacts. The prior proposed derivation may now be cited as checked through this module's exact statements. No claim of a verified compiler implementation, certified computed residuals, new mathematical inequality, quantum advantage, publication acceptance or independent external peer review follows. Reviewer approval of the application interpretation and novelty remains outstanding.
