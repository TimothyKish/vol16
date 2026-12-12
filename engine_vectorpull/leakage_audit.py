# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""Leakage audit (gate B1) -- COMPUTED, and four-armed (per Mondy's ruling on AM-LAKE-01).

Leakage is informational, not nominal, AND it can be algebraic. Physical identities are power laws,
and a power law is linear in logs: log(v^2/R) = 2 log v - log R. A single tree-based learner in
native space understates algebraic leakage -- it scored only ~0.96 on an exact v^2/R identity and
would have passed the schema retired at 0.9996. So the gate runs FOUR arms -- {linear, trees} x
{native, log} -- and takes the MAX. Folds are grouped by the lake's unit of independence so a galaxy
(or pulsar) never splits across train and test. The measured R^2 -- never a literal -- is what goes
into PROVENANCE.json."""
import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GroupKFold, KFold
from sklearn.metrics import r2_score

def measure_leakage_r2(X, y, groups=None, n_splits=5, random_state=0):
    X, y = np.asarray(X, float), np.asarray(y, float)
    if X.ndim == 1:
        X = X[:, None]
    if groups is not None:
        groups = np.asarray(groups)
        n_splits = min(n_splits, len(np.unique(groups)))
        folds = list(GroupKFold(n_splits=n_splits).split(X, y, groups))
    else:
        folds = list(KFold(n_splits=n_splits, shuffle=True, random_state=random_state).split(X))
    spaces = {"native": (X, y)}
    if np.all(X > 0) and np.all(y > 0):
        spaces["log"] = (np.log(X), np.log(y))
    models = {"linear": LinearRegression, "trees": lambda: GradientBoostingRegressor(random_state=random_state)}
    detail = {}
    for sname, (Xs, ys) in spaces.items():
        for mname, mk in models.items():
            sc = [r2_score(ys[te], mk().fit(Xs[tr], ys[tr]).predict(Xs[te])) for tr, te in folds]
            detail[f"{mname}_{sname}"] = float(np.mean(sc))
    return max(detail.values()), detail

def audit(X, y, threshold, groups=None, seed=0):
    r2, detail = measure_leakage_r2(X, y, groups=groups, random_state=seed)
    dead = r2 > threshold
    return {"cv_r2": round(r2, 4), "arms": {k: round(v, 4) for k, v in detail.items()},
            "threshold": threshold, "schema_dead": bool(dead),
            "verdict": "DEAD (target algebraically recoverable from features)" if dead
                       else "passes (not a tautology)"}
