import hashlib
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parent
output = root / "deliverables"
output.mkdir(exist_ok=True)
names = [".gitignore", "README.md", "RESULTS.md", "TEAM_SETUP.md", "requirements.txt", "requirements-lock.txt", "environment-check.json", "baseline_protocol.json", "fetch_benchmark.py", "audit_dataset.py", "run_baselines.py", "summarize_results.py", "smoke_check.py", "build_handoff.py", "vendor/tdc_scaffold.py", "vendor/TDC-LICENSE.txt"]
names.extend([".gitattributes", "learning_curve_protocol.json", "run_learning_curves.py", "summarize_learning_curves.py", "LEARNING_CURVES.md"])
names.extend(["plot_learning_curves.py", "quantum_kernel_protocol.json", "run_quantum_kernels.py", "summarize_quantum_results.py", "plot_quantum_results.py", "QUANTUM_RESULTS.md", "FIGURE_STYLE.md"])
names.append("verify_figure_fonts.py")
names.extend(["assay_audit_protocol.json", "fetch_chembl_assay_audit.py", "initialize_assay_audit.py", "audit_chembl_assays.py", "verify_chembl_assay_audit.py", "fetch_assay_review_sources.py", "ASSAY_DATASET_AUDIT.md"])
names.extend(["LITERATURE_METHODOLOGY.md", "literature-study.json", "research_methodology_proposal.json"])
names.extend(["walk_validation_protocol.json", "build_walk_features.py", "run_walk_validation.py", "summarize_walk_validation.py"])
names.append("audit_endpoint_sources.py")
names.extend(["run_external_predictions.py", "summarize_external_validation.py", "plot_external_validation.py"])
names.extend(["external_validation_protocol.json", "fetch_external_validation.py", "prepare_external_validation.py", "EXTERNAL_VALIDATION.md"])
names.extend(["feature_validation_protocol.json", "run_feature_validation.py", "summarize_feature_validation.py", "plot_feature_validation.py", "FEATURE_VALIDATION.md"])
for path in sorted((root / "results").rglob("*")):
    if path.is_file() and path.suffix in [".json", ".csv", ".png", ".pdf", ".svg", ".txt"]:
        names.append(path.relative_to(root).as_posix())
archive = output / "leadguard-team-source.zip"
with ZipFile(archive, "w", compression=ZIP_DEFLATED) as bundle:
    for name in names:
        assert (root / name).is_file(), "Missing handoff file: " + name
        assert "data/" not in name and ".venv/" not in name
        bundle.write(root / name, arcname=name)
with ZipFile(archive) as bundle:
    assert bundle.testzip() is None
    assert ".gitignore" in bundle.namelist()
manifest = {"archive": str(archive), "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(), "size_bytes": archive.stat().st_size, "files": names, "exclusions": ["raw dataset", "row-level predictions", "fitted models", "Python environment", "credentials", "unrelated projects"]}
(output / "handoff-manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
print(json.dumps(manifest, indent=2))
