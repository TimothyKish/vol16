#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================
"""Self-test for WeightsLedger (H_pre == H_post freeze proof + residual histograms)
and Nit #3 (enforced maxsize in gplearn symbolic_collapse).

Proves both sides of the KishLattice standing rule:
  1. Clean run PASSES maxsize <= 7, H_pre == H_post, and writes residual histograms.
  2. Tampered post-freeze constant FAILS with FreezeProofError.
"""
import os
import sys
import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(REPO, "engine_vectorpull"))

from symbolic_collapse import collapse_select_and_score
from weights_ledger import WeightsLedger, FreezeProofError


def main():
    out_dir = os.path.join(REPO, "runs", "ledger_selftest")

    # 1. Clean run: enforces maxsize=7, passes H_pre == H_post, writes residual histograms
    rng = np.random.default_rng(7)
    X = rng.uniform(0.5, 3.0, size=(200, 2))
    y = 2.0 * (X[:, 0] / X[:, 1]) + rng.normal(0, 0.05, size=200)
    res = collapse_select_and_score(
        X, y, maxsize=7, population=300, generations=8, seed=7,
        ledger_dir=out_dir, run_id="SELFTEST_CLEAN",
    )
    assert res["maxsize_enforced"] and res["nodes"] <= 7, f"maxsize violated: {res['nodes']}"
    assert res["freeze_proof_ok"], "H_pre != H_post on clean run!"
    print(
        f"[CLEAN PASS] law={res['law']} | nodes={res['nodes']}<=7 | "
        f"R2_te={res['r2_heldout']} | H_pre==H_post={res['freeze_proof_ok']} | "
        f"ledger={os.path.relpath(res['weights_ledger_path'], REPO)}"
    )

    # 2. Fail-fixture: mutate a single constant after freeze -> MUST abort with FreezeProofError
    wl = WeightsLedger(out_dir, "SELFTEST_TAMPER")
    wl.record_pre_freeze({"expression": "mul(2.0, X0)", "constants": [2.0]})
    try:
        wl.verify_post_freeze({"expression": "mul(2.0001, X0)", "constants": [2.0001]})
    except FreezeProofError as e:
        print(f"[TAMPER CAUGHT — EXPECTED FAIL] {e}")
    else:
        raise SystemExit("ERROR: post-freeze tamper was NOT caught!")


if __name__ == "__main__":
    main()