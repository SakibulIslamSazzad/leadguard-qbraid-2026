"""Matrix/feature checks with explicit U,V,n,channels,base inputs; no file access."""
import numpy as np

assert U.shape == V.shape and U.shape[0] == U.shape[1]
assert np.isfinite(U).all() and np.isfinite(V).all()
dimension = len(U)
unitarity = float(np.linalg.norm(V.conj().T @ V - np.eye(dimension)) / np.sqrt(dimension))
reference_unitarity = float(np.linalg.norm(U.conj().T @ U - np.eye(dimension)) / np.sqrt(dimension))
overlap = np.vdot(U, V)
assert abs(overlap) > 1e-12, "Near-zero unitary overlap"
aligned = V * np.exp(-1j * np.angle(overlap))
delta = U - aligned
frobenius = float(np.linalg.norm(delta) / np.sqrt(dimension))
spectral = float(np.linalg.norm(delta, ord=2))
reference_p = abs(U[:, :n]) ** 2
candidate_p = abs(V[:, :n]) ** 2
tv = float(np.max(abs(reference_p - candidate_p).sum(axis=0) / 2))
leakage = float(candidate_p[n:].sum(axis=0).max(initial=0))
summaries = []
for p in [reference_p[:n], candidate_p[:n]]:
    denominator = np.maximum(channels.sum(axis=0), 1)
    summaries.append(np.r_[base, (channels.T @ p @ channels / denominator[None, :]).ravel(), np.diag(p) @ channels / denominator, np.trace(p) / n])
feature_error = float(np.max(abs(summaries[0] - summaries[1])))
checks = {"unitarity": unitarity, "reference_unitarity": reference_unitarity, "normalized_frobenius": frobenius, "spectral": spectral, "maximum_start_tv": tv, "maximum_padding_leakage": leakage, "maximum_feature_error": feature_error}
assert max(unitarity, reference_unitarity) <= 1e-8, checks
assert frobenius <= 1e-8 and spectral <= 1e-7, checks
assert tv <= 1e-7 and leakage <= 1e-10 and feature_error <= 1e-6, checks
