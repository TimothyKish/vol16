# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""Vector Pull Engine (Part II, AM-VLM-01 v0.5) — CORE STUB. ON HOLD FOR DOI.

Build order when the tank fills (all pre-seal-safe EXCEPT the final real-SPARC run):
  1. residual.py        : r = g_obs - g_baseline (baseline from config; features exclude any g_obs reconstruction).
  2. leakage_audit.py   : fit r from features, publish R^2; R^2 > 0.99 => schema DEAD (configs/pull/gates.json).
  3. resolution_gate.py : measure intrinsic scatter; ceiling vs BIC bar; winnable iff ceiling > bar.
  4. nulls              : scramble(spine) at FULL production capacity; isotropic; synthetic.
  5. symbolic_collapse  : PySR on data, Pareto front, select on training fold, score once.
  6. systematics_sweep  : Upsilon*/distance/inclination; law must be stable or it is a mass-model artifact.
  7. real Cepheid control (pre-seal gate) : recover Leavitt's Law from REAL Gaia Cepheids.

WALL: run() refuses the real SPARC discriminating test until every run_gate flag in
configs/pull/pull_sparc.json is true (resolution gate, M/L sweep, real-Cepheid control, four
numbers, DOI). Harness, gates, synthetic, and the Cepheid control may run before the seal.
"""
from config_loader import Config, ConfigError

def assert_sealed_or_refuse(pull_cfg: Config):
    gate = pull_cfg.require("run_gate")
    blocking = [k for k, v in gate.items() if not str(k).startswith("_") and v is not True]
    if blocking:
        raise ConfigError(
            "real SPARC discriminating run BLOCKED until these pass: " + ", ".join(blocking)
        )
    return True

def run(*_a, **_k):
    raise NotImplementedError("pull core builds when the tank fills; real run stays gated until DOI.")
