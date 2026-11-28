"""One fold/refit, supplied explicit training rows/labels by runner; no file access."""
import warnings

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics.pairwise import rbf_kernel
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

fit_started = __import__("time").perf_counter()
if model == "rf":
    estimator = RandomForestClassifier(n_estimators=trees, max_features="sqrt", min_samples_leaf=option, class_weight="balanced", max_depth=None, bootstrap=True, n_jobs=1, random_state=seed)
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        estimator.fit(features["bits"][fit_rows], fit_labels)
    scores = estimator.predict_proba(features["bits"][score_rows])[:, 1]
    minimum_eigenvalue = None
else:
    if model == "wl":
        fit_kernel = (wl[option][fit_rows] @ wl[option][fit_rows].T).toarray()
        score_kernel = (wl[option][score_rows] @ wl[option][fit_rows].T).toarray()
    elif model == "morgan_tanimoto":
        fit_kernel = tanimoto[np.ix_(fit_rows, fit_rows)]
        score_kernel = tanimoto[np.ix_(score_rows, fit_rows)]
    else:
        scaler = StandardScaler().fit(features["chem8"][fit_rows])
        fit_x = scaler.transform(features["chem8"][fit_rows])
        score_x = scaler.transform(features["chem8"][score_rows])
        fit_kernel = rbf_kernel(fit_x, gamma=1 / fit_x.shape[1])
        score_kernel = rbf_kernel(score_x, fit_x, gamma=1 / fit_x.shape[1])
        if model in ["quantum_mix", "diffusion_mix"]:
            kind = "quantum" if model == "quantum_mix" else "diffusion"
            scaler = StandardScaler().fit(features[kind][fit_rows])
            fit_x = scaler.transform(features[kind][fit_rows])
            score_x = scaler.transform(features[kind][score_rows])
            fit_kernel = (1 - option) * fit_kernel + option * rbf_kernel(fit_x, gamma=1 / fit_x.shape[1])
            score_kernel = (1 - option) * score_kernel + option * rbf_kernel(score_x, fit_x, gamma=1 / fit_x.shape[1])
    assert np.isfinite(fit_kernel).all() and np.isfinite(score_kernel).all()
    assert np.allclose(fit_kernel, fit_kernel.T, atol=1e-10)
    minimum_eigenvalue = float(np.linalg.eigvalsh(fit_kernel).min())
    assert minimum_eigenvalue >= -1e-8, "Material non-PSD kernel"
    estimator = SVC(C=c, kernel="precomputed", class_weight="balanced", probability=False, random_state=seed, tol=0.001, shrinking=True, max_iter=-1)
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        estimator.fit(fit_kernel, fit_labels)
    scores = estimator.decision_function(score_kernel)
assert np.isfinite(scores).all()
fit_seconds = __import__("time").perf_counter() - fit_started
