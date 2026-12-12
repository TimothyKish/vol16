#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""
vol15/tools/leakage_gate.py  --  the B1 gate, COMPUTED.

In the AM-LAKE-01 draft this gate read:

        leakage_r2 = 0.85   # (Sample realistic R^2 for Leavitt's law)
        if leakage_r2 > 0.99: raise ValueError(...)

That is a hardcoded verdict -- failure mode #7 in the Claim Ledger. It can
never fire, and it writes a fabricated number into PROVENANCE.json.

This version MEASURES it: cross-validated R^2 of target-from-features using a
high-capacity learner, grouped by the lake's declared unit of independence so
the folds do not split a galaxy (or a pulsar) across train and test.
"""
import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import GroupKFold, KFold
from sklearn.metrics import r2_score

def measure_leakage_r2(X, y, groups=None, n_splits=5, random_state=0):
    """Returns (max_r2, detail). Runs FOUR arms and takes the MAX:
    {trees, linear} x {native space, log space}.

    The log arm is not optional. Physical identities are power laws, and a
    power law is LINEAR in logs: log(v^2/R) = 2 log v - log R. Measured on an
    exactly-leaking schema, the arms return:
        trees  native 0.956 | linear native 0.463
        trees  log    0.989 | linear log    1.000   <- only this one catches it
    A tree-only gate in native space understates algebraic leakage and would
    have PASSED the v_phi^2/R schema that was correctly retired at 0.9996."""
    X, y = np.asarray(X, float), np.asarray(y, float)
    if groups is not None:
        groups = np.asarray(groups)
        n_splits = min(n_splits, len(np.unique(groups)))
        folds = list(GroupKFold(n_splits=n_splits).split(X, y, groups))
    else:
        folds = list(KFold(n_splits=n_splits, shuffle=True,
                           random_state=random_state).split(X))

    spaces = {"native": (X, y)}
    if np.all(X > 0) and np.all(y > 0):
        spaces["log"] = (np.log(X), np.log(y))

    models = {"linear": lambda: LinearRegression(),
              "trees":  lambda: GradientBoostingRegressor(random_state=random_state)}

    detail = {}
    for sname, (Xs, ys) in spaces.items():
        for mname, mk in models.items():
            sc = []
            for tr, te in folds:
                m = mk().fit(Xs[tr], ys[tr])
                sc.append(r2_score(ys[te], m.predict(Xs[te])))
            detail[f"{mname}_{sname}"] = float(np.mean(sc))
    return max(detail.values()), detail


def gate(X, y, groups=None, threshold=0.99, lake=""):
    r2, detail = measure_leakage_r2(X, y, groups)
    arms = "  ".join(f"{k}={v:.4f}" for k, v in sorted(detail.items()))
    print(f"  leakage gate [{lake}]: MAX CV R^2 = {r2:.4f}   ({arms})")
    if r2 > threshold:
        raise SystemExit(
            f"LEAKAGE ABORT [{lake}]: CV R^2 = {r2:.4f} > {threshold}. "
            "The target is algebraically recoverable from the features. Schema is dead.")
    return r2   # write THIS into PROVENANCE.json, never a literal

if __name__ == "__main__":
    rng = np.random.default_rng(0)
    n = 400
    print("self-test -- the gate must FIRE on a leaking schema and PASS on a real one")
    R, v = rng.uniform(1, 30, n), rng.uniform(50, 300, n)
    g = v**2 / R                                     # the retired single-star schema
    try:
        gate(np.c_[R, v], g, threshold=0.99, lake="LEAKING v_phi^2/R")
    except SystemExit as e:
        print(f"  -> fired correctly: {str(e)[:78]}...")
    logP = rng.uniform(0.4, 1.8, n)
    M = -2.43*logP - 1.62 + rng.normal(0, 0.25, n)   # Leavitt with real scatter
    gate(logP.reshape(-1, 1), M, threshold=0.99, lake="Leavitt (legitimate)")
    print("  -> passed correctly. Gate discriminates.")
