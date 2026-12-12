# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""Symbolic collapse -- read a closed-form law out of the pull.

NOTE (AM-VLM-01-R3 Nit #4):
  - Scored discriminating runs use PySR (SymbolicRegression.jl: native maxsize
    and nonlinear constant optimization).
  - This module wraps gplearn (pure Python, Julia-free) for local plumbing
    shake-outs only; it is NOT byte-identical to the scored PySR run.

Enforces `maxsize` on the final gplearn generation (Nit #3) and integrates
with `weights_ledger.WeightsLedger` for H_pre == H_post freeze proofs and
before/after residual histogram dumps (Vol 16 Ch. 3).
"""
import numpy as np
from gplearn.genetic import SymbolicRegressor

from weights_ledger import WeightsLedger


def _serialize_gplearn_program(program, operators, maxsize, seed):
    """Canonical, machine-readable state dict of a gplearn _Program."""
    tokens = []
    constants = []
    for tok in program.program:
        if isinstance(tok, (int, np.integer)):
            tokens.append({"kind": "feature", "index": int(tok)})
        elif isinstance(tok, (float, np.floating)):
            val = float(tok)
            tokens.append({"kind": "const", "value": repr(val)})
            constants.append(val)
        else:
            tokens.append({"kind": "op", "name": getattr(tok, "name", str(tok))})
    return {
        "backend": "gplearn_local_shakeout",
        "expression": str(program),
        "nodes": int(program.length_),
        "depth": int(program.depth_),
        "maxsize": int(maxsize),
        "operators": list(operators),
        "seed": int(seed),
        "constants": constants,
        "tokens": tokens,
    }


def _enforce_maxsize(sr, maxsize):
    """Enforce hard node cap `length_ <= maxsize` on gplearn's final generation."""
    if maxsize is None:
        return sr._program
    if int(sr._program.length_) <= int(maxsize):
        return sr._program

    final_gen = [p for p in sr._programs[-1] if p is not None and int(p.length_) <= int(maxsize)]
    if not final_gen:
        raise ValueError(
            f"gplearn produced no program within maxsize={maxsize} "
            f"(best had length={sr._program.length_}). Increase generations/parsimony."
        )
    # SymbolicRegressor minimizes raw_fitness_ (default: mean absolute error)
    best_feasible = min(final_gen, key=lambda p: float(p.raw_fitness_))
    sr._program = best_feasible
    return best_feasible


def _fit(X, y, operators, maxsize, population, generations, parsimony, seed):
    sr = SymbolicRegressor(
        population_size=population,
        generations=generations,
        function_set=tuple(operators),
        parsimony_coefficient=parsimony,
        const_range=(-5, 5),
        max_samples=1.0,
        init_depth=(2, 4),
        random_state=seed,
        verbose=0,
    )
    sr.fit(X, y)
    _enforce_maxsize(sr, maxsize)
    return sr


def collapse(
    X,
    y,
    operators=("add", "sub", "mul", "div", "log", "sqrt"),
    maxsize=12,
    population=1000,
    generations=12,
    parsimony=0.01,
    seed=0,
):
    X = np.asarray(X, float)
    y = np.asarray(y, float)
    if X.ndim == 1:
        X = X[:, None]
    sr = _fit(X, y, operators, maxsize, population, generations, parsimony, seed)
    pred = sr.predict(X)
    v = np.var(y)
    r2 = 0.0 if v == 0 else (1.0 - np.var(y - pred) / v)
    state = _serialize_gplearn_program(sr._program, operators, maxsize, seed)
    return {
        "backend": "gplearn_local_shakeout",
        "law": str(sr._program),
        "nodes": int(sr._program.length_),
        "maxsize": int(maxsize),
        "maxsize_enforced": bool(int(sr._program.length_) <= int(maxsize)),
        "r2_insample": round(float(r2), 4),
        "state": state,
        "model": sr,
    }


def collapse_select_and_score(
    X,
    y,
    frac_train=0.6,
    seed=0,
    ledger_dir=None,
    run_id=None,
    input_meta=None,
    **kw,
):
    """Select the law on a training fold, freeze & hash H_pre, score ONCE on held-out,
    verify H_post == H_pre, and optionally emit the full Weights Ledger + histograms."""
    X = np.asarray(X, float)
    y = np.asarray(y, float)
    if X.ndim == 1:
        X = X[:, None]
    rng = np.random.default_rng(seed)
    idx = rng.permutation(len(y))
    cut = int(frac_train * len(y))
    tr, te = idx[:cut], idx[cut:]

    res = collapse(X[tr], y[tr], seed=seed, **kw)
    operators = kw.get("operators", ("add", "sub", "mul", "div", "log", "sqrt"))
    maxsize = kw.get("maxsize", 12)

    ledger = None
    if ledger_dir and run_id:
        ledger = WeightsLedger(ledger_dir, run_id)
        h_pre = ledger.record_pre_freeze(res["state"])
        res["H_pre_sha256"] = h_pre

    # Score ONCE on held-out fold
    pred_te = res["model"].predict(X[te])
    v_te = np.var(y[te])
    r2_te = 0.0 if v_te == 0 else (1.0 - np.var(y[te] - pred_te) / v_te)
    res["r2_heldout"] = round(float(r2_te), 4)

    if ledger is not None:
        post_state = _serialize_gplearn_program(res["model"]._program, operators, maxsize, seed)
        h_post = ledger.verify_post_freeze(post_state)
        res["H_post_sha256"] = h_post
        res["freeze_proof_ok"] = bool(h_post == res["H_pre_sha256"])

        # Dump before/after held-out residual histograms (before = raw residual y_te; after = y_te - pred_te)
        ledger.attach_residual_histograms(resid_before=y[te], resid_after=(y[te] - pred_te))
        meta = dict(input_meta or {})
        meta.update({
            "backend": res["backend"],
            "seed": int(seed),
            "frac_train": float(frac_train),
            "n_train": int(len(tr)),
            "n_heldout": int(len(te)),
            "law": res["law"],
            "nodes": res["nodes"],
            "maxsize": res["maxsize"],
            "r2_insample": res["r2_insample"],
            "r2_heldout": res["r2_heldout"],
        })
        res["weights_ledger_path"] = ledger.write_ledger(meta)

    return res
