# Share LeadGuard with a teammate

Private team repository: https://github.com/SakibulIslamSazzad/leadguard-qbraid-2026

Clone this repository into its own folder for team work. The original local parent `Hackathons` folder is a separate Git repository containing unrelated projects; do not push that parent directory.

## Invite a teammate

The private repository has been created. Open **Settings → Collaborators → Add people**, invite your teammate by GitHub username, and send the repository link after they accept. The steps below describe a source-bundle upload if you need to recreate the project in another repository.

## Recreate the private team repository if needed

1. Open https://github.com/new?name=leadguard-qbraid-2026&visibility=private and choose **Private**. Create it with a README so the upload menu is available.
2. Extract `deliverables/leadguard-team-source.zip` into a fresh folder outside the existing `Hackathons` repository, or a new folder on your teammate's computer.
3. In the new GitHub repository choose **Add file → Upload files**. Upload the extracted files and folders; include `.gitignore`. Replace the starter README with this project's README. The ZIP is a source handoff, not a running application.
4. Go to **Settings → Collaborators → Add people**, select your teammate's GitHub username, and invite them. They must accept before the private link works.
5. Send the repository's browser URL to your teammate. Later give judges the access requested in the hackathon Discord.

Do not upload the whole `Hackathons` directory, `.venv`, raw `data`, API keys, or local fitted model files. The prepared ZIP excludes these. Each teammate downloads the official benchmark independently using the script below. Keep raw data local while its reuse terms remain ambiguous.

GitHub instructions:
- https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-new-repository
- https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/repository-access-and-collaboration/inviting-collaborators-to-a-personal-repository

## Teammate setup (Windows PowerShell, Python 3.12)

Clone the repository or download its source ZIP, enter that folder, then:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe smoke_check.py
.\.venv\Scripts\python.exe fetch_benchmark.py
.\.venv\Scripts\python.exe audit_dataset.py
```

Read `RESULTS.md` and `baseline_protocol.json` before running experiments. Baseline outputs in `results/` are the recorded initial run. `run_baselines.py` refuses to overwrite a frozen experiment. To reproduce from scratch, make a separate copy of the project that excludes `results/` and `data/models/`, then run the commands above followed by `run_baselines.py` and `summarize_results.py`. The audit will recreate `results/`.

For macOS/Linux, use `python3.12 -m venv .venv` and `.venv/bin/python` in place of the Windows interpreter path; compiled package versions may require a platform-specific lock. No qBraid credentials or paid quantum jobs are needed.

Use separate Git branches for experiments. Agree on the split-membership hash and feature pipeline before comparing quantum and classical models. Test labels have now been evaluated by the baseline run: future model development must remain validation-driven, and any later test comparison should be described as exploratory unless independently confirmed.

## Low-data learning curves

Read `LEARNING_CURVES.md`. To reproduce these curves, first reproduce the baseline in a fresh project copy (the ignored full-data fitted model files must exist). Then run `run_learning_curves.py` and `summarize_learning_curves.py`. Exclude any prior `results/learning-curves/` when creating the reproduction copy. The protocol uses shared nested 64/128/256/full training subsets and fixed additional validation labels. Existing baseline results are preserved.

The repository's `.gitattributes` preserves exact file bytes so Windows line-ending conversion does not invalidate scientific source and results checksums.

## Quantum-kernel comparison and figure style

Read `QUANTUM_RESULTS.md` and `quantum_kernel_protocol.json`. After reproducing the low-data fitted artifacts, run `run_quantum_kernels.py`, `summarize_quantum_results.py`, and `plot_quantum_results.py` in a copy without existing quantum results. Circuits are simulated locally; no credentials or paid jobs are required. Keep test-driven circuit tuning out of model development.

All figures use Times New Roman. Install that font through an authorized system source on your machine; font files are not included. `plot_learning_curves.py` regenerates the RGB learning-curve figure, and `summarize_results.py` renders the initial baseline figure. PNG, PDF and SVG exports are included. The quantum plot script requires Times New Roman explicitly rather than silently substituting another font.

## Validation-only feature study

Read `FEATURE_VALIDATION.md` and `feature_validation_protocol.json`. Run `run_feature_validation.py`, `summarize_feature_validation.py`, and `plot_feature_validation.py` in a copy without existing feature-study outputs. This study requires only the official development file, saved training/validation membership and non-outcome provenance metadata, not earlier fitted models or test files. It uses nested scaffold CV for regularization selection, then freezes classical feature selection before fixed quantum-map validation. No test evaluation is authorized by these scripts.

## Molecular graph walks (development only)

The graph-walk follow-up is documented in `QUANTUM_RESULTS.md` and `walk_validation_protocol.json`. After reproducing the development feature study and saved memberships, run `build_walk_features.py`, `run_walk_validation.py`, then `summarize_walk_validation.py` in a fresh copy without `results/walk-validation/` or `data/walk-validation/`. These scripts freeze code/inputs, check walk invariance and physics, tune only inside training folds, and reuse three verified development controls. They read no original test or external-validation data. Output includes all settings, conditional uncertainty and RGB/Times New Roman figures. Walks are simulated on the CPU; no QPU or quantum speedup is demonstrated.
