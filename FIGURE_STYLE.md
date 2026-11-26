# Project figure style

User preference, November 26, 2026: **Times New Roman for all plots**.

- Use Times New Roman for titles, labels, ticks, legends and annotations.
- Red `#C53645`, green `#16815B`, blue `#2465B6`; use line styles and filled/open markers so color is not the only distinction.
- Keep key results and uncertainty visible. Distinguish seed standard deviation from scaffold-bootstrap intervals.
- Export 300-dpi PNG plus vector PDF and SVG for new presentation figures. Use embedded TrueType fonts in PDFs and editable text in SVGs.
- Font files are not distributed. SVG appearance depends on the viewing system having Times New Roman installed; PDFs retain embedded fonts.
- Regenerate existing baseline, learning-curve and quantum-comparison plots with the same typography.

Current scripts: `summarize_results.py`, `plot_learning_curves.py`, `plot_quantum_results.py`. Learning-curve summary generation delegates plotting to the shared renderer.
