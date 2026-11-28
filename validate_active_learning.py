"""Synthetic-only end-to-end validation, with no study labels or study fitting."""
import ast
import hashlib
import json
import runpy
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.linalg import expm
from sklearn.metrics.pairwise import rbf_kernel
from sklearn.preprocessing import StandardScaler

root = Path(__file__).resolve().parent
stamp = str(time.time_ns())
fixture = root / "data/active-learning-validation" / stamp
fixture.mkdir(parents=True)
(fixture / "SYNTHETIC.json").write_text(json.dumps({"synthetic": True, "purpose": "software validation only; not scientific performance", "changes": "one seed,40 test rows,10 RF trees,100 bootstrap replicates; all nine arms, full grids and three checkpoints retained"}))
scripts = ["al_features.py", "al_fit_step.py", "al_label_broker.py", "run_active_learning.py", "evaluate_active_learning.py", "validate_active_learning.py", "freeze_active_learning_implementation.py"]
checks = []
for name in scripts:
    tree = ast.parse((root / name).read_text())
    assert not any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)) for node in ast.walk(tree)), name
checks.append("seven scripts contain no custom functions/classes/lambdas")
smiles = ["CC", "CCO", "OCC", "c1ccccc1", "CCN", "CC(=O)O", "C[NH3+]", "CC.Cl", "CCS", "C1CCCCC1"]
small = pd.DataFrame({"smiles": smiles})
features = runpy.run_path(str(root / "al_features.py"), init_globals={"frame": small})
for key in ["chem8", "quantum", "diffusion"]:
    array = features["features"][key]
    assert np.allclose(array[1], array[2], atol=1e-10)
checks.append("atom-order permutation invariance for chem8 and both walk summaries")
two = np.array([[1., -1.], [-1., 1.]])
for index, t in enumerate([1, 2, 4]):
    q = abs(expm(-1j * t * two)) ** 2
    d = expm(-t * two)
    assert np.allclose(q.sum(axis=0), 1) and np.allclose(d.sum(axis=0), 1)
    assert np.isclose(q[1, 0], np.sin(t) ** 2)
    assert np.isclose(d[1, 0], (1 - np.exp(-2 * t)) / 2)
    assert np.isclose(features["features"]["quantum"][0, 13 + index * 111 + 110], q[0, 0])
    assert np.isclose(features["features"]["diffusion"][0, 13 + index * 111 + 110], d[0, 0])
checks.append("production feature summaries agree with two-node analytic/expm oracle")
for depth in range(4):
    gram = (features["wl"][depth] @ features["wl"][depth].T).toarray()
    assert np.linalg.eigvalsh(gram).min() > -1e-8
    assert np.allclose(gram[1], gram[2]) and np.allclose(np.diag(gram), 1)
checks.append("four WL kernels PSD, unit diagonal and atom-order invariant")
shared = {"features": features["features"], "wl": features["wl"], "tanimoto": features["tanimoto"], "trees": 10, "seed": 1, "fit_rows": np.array([0, 1, 3, 4, 5, 6]), "fit_labels": np.array([0, 1, 0, 1, 0, 1]), "score_rows": np.arange(10), "option": 0, "c": 1}
anchor = runpy.run_path(str(root / "al_fit_step.py"), init_globals=dict(shared, model="chem8"))
for model in ["quantum_mix", "diffusion_mix"]:
    result = runpy.run_path(str(root / "al_fit_step.py"), init_globals=dict(shared, model=model))
    assert np.allclose(result["scores"], anchor["scores"])
checks.append("alpha zero exactly recovers chem8 decisions for both mixtures")
baseline = runpy.run_path(str(root / "al_fit_step.py"), init_globals=dict(shared, model="chem8"))
altered = {key: value.copy() for key, value in features["features"].items()}
altered["chem8"][[2, 7, 8, 9]] *= 100000
perturbed = runpy.run_path(str(root / "al_fit_step.py"), init_globals=dict(shared, features=altered, model="chem8"))
assert np.allclose(baseline["scores"][shared["fit_rows"]], perturbed["scores"][shared["fit_rows"]])
checks.append("held-out feature perturbation cannot change training preprocessing/fit")
for script in ["run_active_learning.py", "evaluate_active_learning.py"]:
    result = subprocess.run([sys.executable, str(root / script)], capture_output=True, text=True)
    assert result.returncode != 0 and "Explicit --execute" in result.stderr
checks.append("default runner/evaluator invocation refuses study fitting/scoring")
rows = []
for i in range(360):
    partition = "test" if i < 40 else "calibration" if i < 72 else "initial_train" if i < 136 else "pool"
    rows.append({"candidate_id": f"synthetic:{i}", "component": i, "partition": partition, "smiles": smiles[i % len(smiles)], "scaffold": f"synthetic-group-{i}", "document_ids": f"synthetic-doc-{i}"})
frame = pd.DataFrame(rows)
frame.to_csv(fixture / "seed-1-structures.csv", index=False)
vault = frame[["candidate_id", "partition"]].copy()
vault["label"] = np.arange(len(frame)) % 2
vault.to_csv(fixture / "seed-1-labels-QUARANTINE.csv", index=False)
request = fixture / "forbidden-request.json"
request.write_text(json.dumps({"seed": 1, "role": "initial", "candidate_ids": ["synthetic:0"]}))
denial = subprocess.run([sys.executable, str(root / "al_label_broker.py"), str(fixture), str(request)], capture_output=True, text=True)
assert denial.returncode != 0 and "rejected" in denial.stderr
checks.append("broker refuses held-out label requests")
request.write_text(json.dumps({"seed": 1, "role": "acquisition", "batch": 1, "candidate_ids": frame.iloc[:32].candidate_id.tolist()}))
denial = subprocess.run([sys.executable, str(root / "al_label_broker.py"), str(fixture), str(request)], capture_output=True, text=True)
assert denial.returncode != 0 and "rejected" in denial.stderr
checks.append("broker rejects disguised 32-ID acquisition of test labels")
request.write_text(json.dumps({"seed": 1, "role": "initial", "candidate_ids": frame.loc[frame.partition.isin(["initial_train", "calibration"]), "candidate_id"].tolist()}))
first_response = subprocess.run([sys.executable, str(root / "al_label_broker.py"), str(fixture), str(request)], capture_output=True, text=True, check=True)
vault.loc[vault.partition == "test", "label"] = 1 - vault.loc[vault.partition == "test", "label"]
vault.to_csv(fixture / "seed-1-labels-QUARANTINE.csv", index=False)
second_response = subprocess.run([sys.executable, str(root / "al_label_broker.py"), str(fixture), str(request)], capture_output=True, text=True, check=True)
assert first_response.stdout == second_response.stdout
checks.append("changing only test labels leaves permitted broker responses unchanged")
print("Synthetic unit checks passed; running all nine arms and three checkpoints", flush=True)
log = fixture / "runner.log"
with log.open("w") as stream:
    result = subprocess.run([sys.executable, str(root / "run_active_learning.py"), "--synthetic", str(fixture)], stdout=stream, stderr=subprocess.STDOUT)
assert result.returncode == 0, log.read_text()
checks.append("full-grid synthetic runner completed all nine arms and three checkpoints")
prediction_manifest = json.loads((fixture / "run/predictions-freeze.json").read_text())
assert prediction_manifest["rows"] == 1080 and prediction_manifest["test_metrics_computed"] is False
predictions = pd.read_csv(fixture / "run/test-predictions.csv")
assert predictions.p.between(0, 1).all() and len(predictions) == 1080
checks.append("1080 complete synthetic probabilities frozen without test scoring")
tuning = pd.read_csv(fixture / "run/tuning.csv")
for arm in json.loads((root / "active_learning_protocol.json").read_text())["arms"]:
    expected = 36 if arm["model"] in ["wl", "quantum_mix", "diffusion_mix"] else 9
    assert tuning[tuning.arm == arm["id"]].groupby("budget").size().to_dict() == {96: expected, 128: expected, 160: expected}
checks.append("every synthetic checkpoint exercised the complete prespecified candidate grid")
# Hash rejection must occur before labels are joined or an evaluation folder is created.
prediction_path = fixture / "run/test-predictions.csv"
original_bytes = prediction_path.read_bytes()
prediction_path.write_bytes(original_bytes + b'\n')
tampered = subprocess.run([sys.executable, str(root / "evaluate_active_learning.py"), "--synthetic", str(fixture)], capture_output=True, text=True)
prediction_path.write_bytes(original_bytes)
assert tampered.returncode != 0 and "test-predictions.csv" in tampered.stderr
assert not (fixture / "evaluation").exists()
checks.append("tampered predictions rejected before any held-out evaluation")
with (fixture / "evaluator.log").open("w") as stream:
    result = subprocess.run([sys.executable, str(root / "evaluate_active_learning.py"), "--synthetic", str(fixture)], stdout=stream, stderr=subprocess.STDOUT)
assert result.returncode == 0, (fixture / "evaluator.log").read_text()
checks.append("separate evaluator verifies requests, budgets, random pairing and weighted AP oracle")
contrast = pd.read_csv(fixture / "evaluation/primary-contrasts.csv")
assert len(contrast) == 5
summary = json.loads((fixture / "evaluation/evaluation-complete.json").read_text())
assert summary["synthetic"] and summary["valid_bootstrap_replicates"] >= 95
assert not summary["exploratory_success"]
checks.append("five contrasts and paired component bootstrap complete; synthetic success claims disabled")
repeat = subprocess.run([sys.executable, str(root / "evaluate_active_learning.py"), "--synthetic", str(fixture)], capture_output=True, text=True)
assert repeat.returncode != 0 and "Preserve existing evaluation" in repeat.stderr
checks.append("completed evaluation cannot be overwritten")
repeat_runner = subprocess.run([sys.executable, str(root / "run_active_learning.py"), "--synthetic", str(fixture)], capture_output=True, text=True)
assert repeat_runner.returncode != 0 and "Preserve completed predictions" in repeat_runner.stderr
checks.append("completed prediction batch cannot be overwritten")
report = {"status": "passed", "synthetic_only": True, "study_models_fitted": False, "study_test_metrics_computed": False, "fixture": fixture.relative_to(root).as_posix(), "checks": checks, "script_sha256": {}, "fixture_prediction_manifest_sha256": hashlib.sha256((fixture / "run/predictions-freeze.json").read_bytes()).hexdigest()}
for name in scripts:
    report["script_sha256"][name] = hashlib.sha256((root / name).read_bytes()).hexdigest()
report_path = root / "results/active-learning-v1/implementation-validation.json"
assert not (root / "results/active-learning-v1/implementation-freeze.json").exists(), "Do not replace frozen validation"
report_path.write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2))
