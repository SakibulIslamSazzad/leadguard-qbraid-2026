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
names.append("PROJECT_LOCATION.md")
names.extend(["zx_pilot_protocol.json", "freeze_zx_pilot_protocol.py", "ZX_PILOT_PROTOCOL.md"])
names.extend(["zx_verify_matrix.py", "zx_supervise.py", "zx_worker.py", "build_zx_references.py", "run_zx_pilot.py", "validate_zx_pilot.py", "freeze_zx_implementation.py", "zx-pilot-requirements-lock.txt", "ZX_PILOT_IMPLEMENTATION.md", "HACKATHON_ALIGNMENT.md"])
names.extend(["summarize_zx_pilot.py", "SUBMISSION_NARRATIVE.md"])
names.extend(["plot_zx_status.py", "ZX_FOLLOWUP_PROPOSAL.md", "zx_decimal_adapter_proposal.py", "zx_exact_import_proposal.py", "validate_zx_decimal_proposal.py"])
names.extend(["DISCORD_RECRUITMENT_POST.md", "zx_followup_v2_protocol.json", "freeze_zx_followup_v2.py", "investigate_zx_v2.py", "validate_zx_importer_v2.py", "ZX_V2_DIAGNOSTICS.md"])
names.extend(["fetch_assay_methods.py", "study_partition_protocol.json", "freeze_study_partitions.py", "ASSAY_METHODS_AND_PARTITIONS.md"])
names.extend(["assay_admission_rules.json", "active_learning_protocol.json", "freeze_active_learning_protocol.py", "ACTIVE_LEARNING_PROTOCOL.md"])
names.extend(["al_features.py", "al_fit_step.py", "al_label_broker.py", "run_active_learning.py", "evaluate_active_learning.py", "validate_active_learning.py", "freeze_active_learning_implementation.py", "ACTIVE_LEARNING_IMPLEMENTATION.md"])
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
