"""Separate, one-time evaluator; never invoked by the fitting runner."""
import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score

parser = argparse.ArgumentParser()
parser.add_argument("--execute", action="store_true")
parser.add_argument("--synthetic", type=Path)
args = parser.parse_args()
assert args.execute or args.synthetic, "Explicit --execute required; default reads no labels"
root = Path(__file__).resolve().parent
config = json.loads((root / "active_learning_protocol.json").read_text())
if args.synthetic:
    source = args.synthetic.resolve()
    assert json.loads((source / "SYNTHETIC.json").read_text())["synthetic"] is True
    run = source / "run"
    output = source / "evaluation"
    seeds, replicates = [1], 100
else:
    source = root / "data/study-partitions-v1"
    run = root / "data/active-learning-v1/run"
    output = root / "results/active-learning-v1/evaluation"
    freeze = json.loads((root / "results/active-learning-v1/implementation-freeze.json").read_text())
    for name, expected in freeze["sha256"].items():
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected, name
    seeds, replicates = [1, 2, 3, 4, 5], 10000
assert not output.exists(), "Preserve existing evaluation; do not rescore"
manifest_path = run / "predictions-freeze.json"
manifest = json.loads(manifest_path.read_text())
assert manifest["synthetic"] == bool(args.synthetic)
for name, expected in manifest["sha256"].items():
    assert hashlib.sha256((run / name).read_bytes()).hexdigest() == expected, name
predictions = pd.read_csv(run / "test-predictions.csv")
assert predictions.p.notna().all() and predictions.p.between(0, 1).all()
assert not predictions.duplicated(["arm", "seed", "budget", "candidate_id"]).any()
arms = [arm["id"] for arm in config["arms"]]
assert set(predictions.arm) == set(arms) and set(predictions.seed) == set(seeds)
assert set(predictions.budget) == {96, 128, 160}
acquired = pd.read_csv(run / "acquisitions.csv")
fits = pd.read_csv(run / "checkpoints.csv")
assert len(fits) == 9 * len(seeds) * 3
assert (fits.training_n + fits.calibration_n == fits.budget).all()
for seed in seeds:
    frame = pd.read_csv(source / f"seed-{seed}-structures.csv", keep_default_na=False)
    test = frame[frame.partition == "test"].sort_values("candidate_id").reset_index(drop=True)
    if seed == seeds[0]:
        test_ids = test.candidate_id.tolist()
        test_components = test.component.to_numpy()
    assert test_ids == test.candidate_id.tolist()
    for arm in arms:
        for budget in [96, 128, 160]:
            block = predictions[(predictions.seed == seed) & (predictions.arm == arm) & (predictions.budget == budget)]
            assert set(block.candidate_id) == set(test_ids) and len(block) == len(test_ids)
        queries = acquired[(acquired.seed == seed) & (acquired.arm == arm)]
        assert len(queries) == 64 and queries.candidate_id.is_unique
        assert set(queries.candidate_id).issubset(frame.loc[frame.partition == "pool", "candidate_id"])
        assert queries.groupby("batch").size().to_dict() == {1: 32, 2: 32}
    first = acquired[(acquired.seed == seed) & (acquired.arm == "chem8_random")].sort_values(["batch", "rank"])
    second = acquired[(acquired.seed == seed) & (acquired.arm == "quantum_random")].sort_values(["batch", "rank"])
    assert first.candidate_id.tolist() == second.candidate_id.tolist()
for item in json.loads((run / "label-access-log.json").read_text()):
    if item["role"] == "initial":
        name = f"seed-{item['seed']}-initial-request.json"
    else:
        name = f"{item['arm']}-seed-{item['seed']}-batch-{item['batch']}-request.json"
    path = run / name
    assert hashlib.sha256(path.read_bytes()).hexdigest() == item["request_sha256"]
    request = json.loads(path.read_text())
    frame = pd.read_csv(source / f"seed-{item['seed']}-structures.csv")
    partitions = frame.set_index("candidate_id").loc[request["candidate_ids"], "partition"]
    allowed = ["initial_train", "calibration"] if item["role"] == "initial" else ["pool"]
    assert partitions.isin(allowed).all()
assert len(predictions) == 9 * len(seeds) * 3 * len(test_ids)

# Only after validating the complete frozen prediction batch, read held-out labels.
labels = pd.read_csv(source / f"seed-{seeds[0]}-labels-QUARANTINE.csv").set_index("candidate_id")
y = labels.loc[test_ids, "label"].to_numpy(int)
assert set(y) == {0, 1}
if not args.synthetic:
    assert len(test_ids) == 680 and len(predictions) == 91800
for seed in seeds[1:]:
    other = pd.read_csv(source / f"seed-{seed}-labels-QUARANTINE.csv").set_index("candidate_id")
    assert np.array_equal(y, other.loc[test_ids, "label"].to_numpy(int))
output.mkdir(parents=True)
started = time.perf_counter()
metric_rows, area_rows, bootstrap_areas = [], [], {}
components, component_index = np.unique(test_components, return_inverse=True)
rng = np.random.default_rng(20261127)
draws = rng.integers(0, len(components), size=(replicates, len(components)))
weights = np.zeros((replicates, len(components)), dtype=int)
for i, draw in enumerate(draws):
    weights[i] = np.bincount(draw, minlength=len(components))
molecule_weights = weights[:, component_index]
valid = (molecule_weights @ y > 0) & (molecule_weights @ (1 - y) > 0)
minimum_valid = 95 if args.synthetic else 9500
intervals_reliable = int(valid.sum()) >= minimum_valid
for seed in seeds:
    for arm in arms:
        checkpoint_ap, boot_ap = [], []
        for budget in [96, 128, 160]:
            block = predictions[(predictions.seed == seed) & (predictions.arm == arm) & (predictions.budget == budget)].set_index("candidate_id").loc[test_ids]
            p = block.p.to_numpy()
            ap = average_precision_score(y, p)
            checkpoint_ap.append(ap)
            metric_rows.append({"seed": seed, "arm": arm, "budget": budget, "ap": ap, "auroc": roc_auc_score(y, p), "brier": brier_score_loss(y, p), "log_loss": log_loss(y, np.clip(p, 1e-6, 1 - 1e-6)), "sensitivity": float((p[y == 1] >= 0.5).mean()), "specificity": float((p[y == 0] < 0.5).mean())})
            # Weighted AP in chunks with score ties handled as a single threshold.
            order = np.argsort(-p, kind="stable")
            starts = np.r_[0, np.flatnonzero(np.diff(p[order]) != 0) + 1]
            values = np.full(replicates, np.nan)
            for begin in range(0, replicates, 250):
                end = min(begin + 250, replicates)
                w = molecule_weights[begin:end, order]
                positive = np.add.reduceat(w * y[order][None, :], starts, axis=1)
                total = np.add.reduceat(w, starts, axis=1)
                cumulative_positive = positive.cumsum(axis=1)
                cumulative_total = total.cumsum(axis=1)
                precision = np.divide(cumulative_positive, cumulative_total, out=np.zeros_like(cumulative_positive, dtype=float), where=cumulative_total > 0)
                denominator = positive.sum(axis=1)
                values[begin:end] = np.divide((positive * precision).sum(axis=1), denominator, out=np.full(end - begin, np.nan), where=denominator > 0)
            # Independent sklearn oracle, including repeated components and tied predictions.
            for index in np.flatnonzero(valid)[:3]:
                assert np.isclose(values[index], average_precision_score(y, p, sample_weight=molecule_weights[index]), atol=1e-12)
            boot_ap.append(values)
        area = (checkpoint_ap[0] + 2 * checkpoint_ap[1] + checkpoint_ap[2]) / 4
        area_rows.append({"seed": seed, "arm": arm, "normalized_ap_area": area})
        bootstrap_areas[(seed, arm)] = (boot_ap[0] + 2 * boot_ap[1] + boot_ap[2]) / 4
areas = pd.DataFrame(area_rows)
contrast_rows = []
for comparator in config["evaluation"]["primary_comparators"]:
    differences = []
    boot = []
    for seed in seeds:
        values = areas[areas.seed == seed].set_index("arm").normalized_ap_area
        differences.append(float(values["quantum_AL"] - values[comparator]))
        boot.append(bootstrap_areas[(seed, "quantum_AL")] - bootstrap_areas[(seed, comparator)])
    mean = float(np.mean(differences))
    lo, hi = np.quantile(np.mean(boot, axis=0)[valid], [0.005, 0.995])
    leave_one_out = [float(np.mean(np.delete(differences, i))) for i in range(len(seeds))] if len(seeds) > 1 else [mean]
    passed = intervals_reliable and lo > 0 and mean >= 0.02 and sum(np.array(differences) > 0) >= 4
    contrast_rows.append({"comparator": comparator, "mean_difference": mean, "lower_99": lo, "upper_99": hi, "positive_seeds": int(sum(np.array(differences) > 0)), "leave_one_seed_out_min": min(leave_one_out), "leave_one_seed_out_max": max(leave_one_out), "passes": bool(passed)})

# Descriptive evidence-tier and acquisition diagnostics; never redefine the primary cohort.
review = json.loads((root / "results/study-partitions-v1/assay-methods-review.json").read_text())
verified_documents = {d["document"] for d in review["documents"] if d["status"] == "original_method_partially_verified"}
test_frame = frame.set_index("candidate_id").loc[test_ids]
evidence_mask = np.array([bool(docs) and set(docs.split("|")).issubset(verified_documents) for docs in test_frame.document_ids])
sensitivity_rows = []
for name, mask in [("all_sources_at_least_B", evidence_mask), ("any_source_C", ~evidence_mask)]:
    eligible = int(mask.sum()) >= 20 and int(y[mask].sum()) >= 5 and int((1 - y[mask]).sum()) >= 5
    for seed in seeds:
        for arm in arms:
            for budget in [96, 128, 160]:
                p = predictions[(predictions.seed == seed) & (predictions.arm == arm) & (predictions.budget == budget)].set_index("candidate_id").loc[test_ids].p.to_numpy()
                sensitivity_rows.append({"subset": name, "n": int(mask.sum()), "positive": int(y[mask].sum()), "seed": seed, "arm": arm, "budget": budget, "status": "descriptive" if eligible else "insufficient_support", "ap": average_precision_score(y[mask], p[mask]) if eligible else None, "auroc": roc_auc_score(y[mask], p[mask]) if eligible else None})
diagnostics = []
for seed in seeds:
    structure = pd.read_csv(source / f"seed-{seed}-structures.csv", keep_default_na=False).set_index("candidate_id")
    vault = pd.read_csv(source / f"seed-{seed}-labels-QUARANTINE.csv").set_index("candidate_id")
    for arm in arms:
        for batch in [1, 2]:
            ids = acquired[(acquired.seed == seed) & (acquired.arm == arm) & (acquired.batch <= batch)].candidate_id.tolist()
            group = structure.loc[ids]
            docs = set()
            for item in group.document_ids:
                docs.update(item.split("|"))
            diagnostics.append({"seed": seed, "arm": arm, "through_batch": batch, "acquired": len(ids), "positive": int(vault.loc[ids, "label"].sum()), "unique_scaffolds": group.scaffold.nunique(), "unique_documents": len(docs)})
pd.DataFrame(metric_rows).to_csv(output / "checkpoint-metrics.csv", index=False)
areas.to_csv(output / "learning-curve-areas.csv", index=False)
secondary = []
for first, second in [("quantum_AL", "quantum_random"), ("chem8_AL", "chem8_random"), ("chem8_AL", "chem8_diversity")]:
    for seed in seeds:
        values = areas[areas.seed == seed].set_index("arm").normalized_ap_area
        secondary.append({"first": first, "second": second, "seed": seed, "difference": float(values[first] - values[second]), "interpretation": "descriptive_only"})
pd.DataFrame(secondary).to_csv(output / "secondary-policy-contrasts.csv", index=False)
pd.DataFrame(contrast_rows).to_csv(output / "primary-contrasts.csv", index=False)
pd.DataFrame(sensitivity_rows).to_csv(output / "evidence-sensitivity.csv", index=False)
pd.DataFrame(diagnostics).to_csv(output / "acquisition-diagnostics.csv", index=False)
summary = {"synthetic": bool(args.synthetic), "exploratory_success": bool(not args.synthetic and all(item["passes"] for item in contrast_rows)), "valid_bootstrap_replicates": int(valid.sum()), "skipped_replicates": int((~valid).sum()), "intervals_reliable": bool(intervals_reliable), "prediction_manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(), "seconds": time.perf_counter() - started, "runner_seconds": manifest["seconds"], "feature_seconds": manifest["feature_seconds"], "feature_storage_bytes": manifest["feature_storage_bytes"], "memory_scope": manifest["memory_scope"], "maximum_atoms": manifest["maximum_atoms"], "fit_count": int(fits.fit_count.sum()), "claims": "Conditional exploratory predictive comparison only; no power, QPU speedup or biological-advantage claim"}
(output / "evaluation-complete.json").write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))
