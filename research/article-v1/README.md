# Full research article draft v1

`leadguard-research-article.pdf` is the complete journal-neutral manuscript draft, including abstract, introduction/related work, cohort/protocol details, methods, mathematical lemmas/theorem and proofs, predictive and compiler results, four figures with captions, discussion, limitations, declarations, thirteen references, three algorithms and a formal declaration map.

Author names are **Md Asif Iqbal and Md Sakibul Islam**, in the supplied order. Affiliations, corresponding-author details, author roles, funding and competing interests require author confirmation. The draft has not been submitted or independently peer reviewed. Verified formal statements do not by themselves establish research novelty or quantum advantage.

## Verified scope

The additive `../formal-residual-v1/` module checks 16 theorems, importing the unchanged 36-theorem foundation (52 total). It proves a residual-aware matrix-to-raw-summary contract for arbitrary finite complex matrices, including nonzero Gram/normalization residuals on both sides and a unit-modulus global phase. See its verification receipt, theorem register and internal review report.

The internal review used a second event-inequality derivation, 320 synthetic cases and Lean kernel verification. It is not external peer review or certified floating-point arithmetic. The manuscript preserves all frozen negative empirical findings and does not claim that compiler outputs generated the predictive study's CPU features.

## Editable sources

- `main.tex`: manuscript prose, equations, figure inclusions and captions.
- `primary_table.tex`: generated from the frozen aggregate contrast CSV.
- `formal_map.tex`, `verified_counts.tex`: generated only after the residual proof receipt passes source-hash checks.
- `references.bib`, `references.tex`: audited reference records and formatted bibliography.
- `prepare_manuscript.py`: direct executable preparation script; no fitting or holdout access.
- `review_layout.py`: PDF extraction/contact-sheet checks using bundled pypdf/Pillow; render pages with Poppler first.

The LaTeX file references the existing vector figures and algorithms in `../publication-v1/`. Keep those sibling folders when compiling. No fonts are redistributed. The manuscript uses Times New Roman text; mathematical fonts follow the TeX math setup. All result plots retain Times New Roman, the blue/red/green palette and their separate PDF/SVG/PNG exports.

From the repository root, prepare sources with `.\.venv\Scripts\python.exe research\article-v1\prepare_manuscript.py`, then compile `main.tex` using the LaTeX plugin's `compile_latex.py` and pinned available tooling. Tectonic may need its user cache/network access. A stale PDF after a failed compile is not a successful build; require exit code zero in the build receipt. Generated caches, page renders and intermediate logs are under `build/` and excluded from sharing.

## Next submission work

Obtain independent domain/formal-methods review, confirm the author metadata and declarations, deepen abstract-only literature comparisons, choose a venue and arrange reviewer access/data/code archiving according to its rules. No manuscript, repository or data is published automatically. Any new confirmatory predictive experiment requires a fresh assay-compatible holdout and a separately frozen protocol.
