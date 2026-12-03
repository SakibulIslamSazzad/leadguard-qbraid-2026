"""Synthetic internal cross-checks; not a floating-point certificate or benchmark."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

folder = Path(__file__).resolve().parent
rng = np.random.default_rng(20261128)
rows = []
for m in [1, 2, 3, 8]:
    for residual_scale in [0, .01, .2, 1.0]:
        for perturbation in [0, 1e-10, 1e-5, .03, .5]:
            for repeat in range(4):
                raw = rng.normal(size=(m, m)) + 1j*rng.normal(size=(m, m))
                unitary, _ = np.linalg.qr(raw)
                U = unitary @ np.diag(np.linspace(1-residual_scale, 1+residual_scale, m))
                W = U + perturbation*(rng.normal(size=(m, m)) + 1j*rng.normal(size=(m, m)))/np.sqrt(2*m)
                W *= np.exp(1j*rng.uniform(-np.pi, np.pi))
                overlap = np.vdot(U, W)
                z = np.exp(-1j*np.angle(overlap)) if abs(overlap) else 1
                aligned = z*W
                eps = np.linalg.norm(U-aligned)
                eta_u = np.linalg.norm(U.conj().T@U-np.eye(m))
                eta_w = np.linalg.norm(W.conj().T@W-np.eye(m))
                B = (eps*(np.sqrt(1+eta_u)+np.sqrt(1+eta_w))+eta_u+eta_w)/2
                p, q = abs(U)**2, abs(W)**2
                M = rng.uniform(size=(m, 5))
                M[:, 4] = 0  # absent source/destination channel
                if m > 1:
                    M[-1] = 0  # physical mask on a larger padded space
                denominator = np.maximum(M.sum(axis=0), 1)
                feature_error = np.max(abs(M.T@(p-q)@M/denominator[None, :]))
                column_l1 = abs(p-q).sum(axis=0)
                mass = (p-q).sum(axis=0)
                l1_limit = eps*(np.sqrt(1+eta_u)+np.sqrt(1+eta_w))
                tolerance = 1e-10*max(1, B, l1_limit)
                assert column_l1.max() <= l1_limit+tolerance
                assert abs(mass).max() <= eta_u+eta_w+tolerance
                assert feature_error <= B+tolerance
                centered = (M-.5).T@(p-q)
                direct = M.T@(p-q)
                assert np.max(abs(direct-centered-.5*mass[None, :])) <= tolerance
                assert np.max(abs(direct)) <= .5*(column_l1+abs(mass)).max()+tolerance
                rows.append({'dimension': m, 'residual_scale': residual_scale, 'perturbation': perturbation,
                    'repeat': repeat, 'epsilon': eps, 'eta_U': eta_u, 'eta_W': eta_w,
                    'bound_B': B, 'maximum_raw_transfer_error': feature_error,
                    'maximum_column_L1': column_l1.max(), 'l1_bound': l1_limit,
                    'bound_minus_error': B-feature_error})
frame = pd.DataFrame(rows)
frame.to_csv(folder/'synthetic-review.csv', index=False)
review = {'scope': 'Internal second-derivation and synthetic numerical cross-check, not external peer review',
    'cases': len(frame), 'dimensions': [1, 2, 3, 8], 'seed': 20261128,
    'checks': ['centered-event identity', 'unequal-mass event bound', 'column L1 and mass bounds',
        'masked overlapping channels', 'absent channels', 'global-phase alignment', 'nonunitary matrices including singular examples'],
    'counterexample_to_omitting_mass_term': {'p': [1.04], 'q': [1.0], 'event_weight': [1],
        'event_error': .04, 'half_L1': .02, 'conclusion': 'half-L1 alone is insufficient for unequal masses'},
    'rounding_tolerance': '1e-10 times max(1,B,L1-bound), for synthetic sanity checks only',
    'minimum_numerical_slack': float(frame.bound_minus_error.min()),
    'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'claim': 'No counterexample found in these cases; Lean proof, not testing, establishes the conditional theorem'}
(folder/'synthetic-review.json').write_text(json.dumps(review, indent=2), encoding='utf-8')
print(json.dumps({'cases': len(frame), 'status': 'passed', 'scope': review['scope']}, indent=2))
