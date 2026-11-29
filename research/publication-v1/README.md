# Article preparation package v1

Prepared after the completed frozen studies. This package adds literature auditing, reporting, figures and article pseudocode. It changes no empirical protocol, model, predictions, thresholds or Lean proof. It does not constitute a complete submission manuscript or an established novelty claim.

Start with:

- `LITERATURE_CONTRIBUTION_TABLE.md` and its CSV export: thirteen primary-source comparisons with access depth and bounded contribution statements.
- `MATHEMATICAL_GAP.md`: prioritize a residual-aware theorem for approximate matrices, followed by implementation correspondence and downstream decision stability. The proposed new bound is written mathematics, not one of the 36 checked Lean declarations.
- `EMPIRICAL_INTERPRETATION.md`: full co-primary contrasts, conditional uncertainty, seed dependence, assay limitations and an article-ready results paragraph.
- `article_methods.pdf`: readable methods/algorithm companion; `article_methods.tex` and `algorithms.tex` are editable sources. This is not a complete journal article.
- `figures/`: four result figures, each in PNG/PDF/SVG, with provenance in `figure-manifest.json`. Figure 4 is a suggested supplement. Captions are in `FIGURE_CAPTIONS.md`.
- `references.bib`: primary reference records; check full author lists and final publisher metadata before submission. ArXiv versions are explicitly identified.

## Reproduce figures

From the repository root:

```powershell
.\.venv\Scripts\python.exe research\publication-v1\plot_article_results.py
```

The script reads existing aggregate CSVs only, checks their internal reconciliation, and verifies that those inputs did not change. It does not invoke the study runner/evaluator or open row-level predictions or labels. Times New Roman must be installed. `build/` contains local caches/rendering checks and is excluded from source sharing.

## Algorithm correspondence

| Article algorithm | Authoritative implementation and configuration |
|---|---|
| 1: molecular walk features | `al_features.py`, `active_learning_protocol.json` representation definitions, and `build_walk_features.py` |
| 2: acquisition and separate evaluation | `run_active_learning.py`, `al_fit_step.py`, `al_label_broker.py`, `evaluate_active_learning.py`, `active_learning_protocol.json` |
| 3: separate compiler workload | `build_zx_references.py`, `run_zx_pilot.py`, `zx_worker.py`, `zx_verify_matrix.py`, `zx_pilot_protocol.json`; follow-up in `investigate_zx_v2.py` and `validate_zx_importer_v2.py` |

Algorithm blocks summarize frozen details; accompanying prose specifies calibration, CV, fallback, ties, search grids and success criteria. They do not present the older prospective methodology proposal as the executed protocol. The direct importer remains a separately validated, inactive benchmark proposal. The Lean foundation module is in `../formal/`, with its own independent verification receipt.

## Recommended next work

Independent review of the residual-aware bound and formal statements; deeper full-text/citation tracing of the closest papers; then a separately versioned Lean extension and numerical certificate design. Any new model selection or confirmatory predictive evaluation needs development-only decisions and a fresh assay-compatible holdout. Do not revise the consumed test study to improve its conclusion.
