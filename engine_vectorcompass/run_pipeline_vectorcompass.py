#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""
engine_vectorcompass/run_pipeline_vectorcompass.py

The Vector Compass orchestrator. One entry point, familiar shape (cf. engine1d_period/
run_pipeline_period.py): it reads a SEALED lake, verifies it is byte-identical to its seal
before it will compute anything, runs the config-selected statistic, and writes an audited
receipt + a sidecar trail to runs/.

Stages (all logged to the sidecar):
    VERIFY_SEAL  -> refuse to run on an unsealed or altered lake
    VECTORIZE    -> strict load; build the per-pulsar arrays the statistic consumes
    ENGINE_RUN   -> the config-named statistic (C1: Rayleigh on doubled angles)
    NULLS_GATES  -> measured isotropic null + the OPM 4-fold diagnostic (AM-COMPASS-02)
    RECEIPT      -> write runs/<run_id>.receipt.json  (+ optional regression diff)

Usage:
    python run_pipeline_vectorcompass.py \
        --probe ../lakes_vectorcompass/C1_Pulsar_Spin_Velocity \
        --config ../configs_vectorcompass/c1_pulsar.json \
        --runs   ../runs \
        [--regression ../configs_vectorcompass/c1_regression.json] [--no-verify]
"""
import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)  # flat engine imports (axial_alignment, strict_io, config_loader)

from config_loader import Config                      # noqa: E402
import strict_io                                       # noqa: E402
from axial_alignment import test_with_measured_null    # noqa: E402

SKIP_IN_SEAL = {"MANIFEST.sha256.json", "SEAL.json"}


# --------------------------------------------------------------------------- #
# Seal verification (engine-layer copy; same rule as lake-layer tools/verify) #
# --------------------------------------------------------------------------- #
def _sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def verify_sealed(sealed_dir):
    """Return (ok, root_digest, problems). Byte-identical-to-seal or it does not run."""
    seal_path = os.path.join(sealed_dir, "SEAL.json")
    if not os.path.isfile(seal_path):
        return False, None, ["SEAL.json missing — lake is unsealed"]
    seal = json.load(open(seal_path))
    manifest = {}
    for dp, _, files in os.walk(sealed_dir):
        for fn in sorted(files):
            if fn in SKIP_IN_SEAL:
                continue
            fp = os.path.join(dp, fn)
            manifest[os.path.relpath(fp, sealed_dir).replace(os.sep, "/")] = _sha256(fp)
    canon = json.dumps(manifest, indent=2, sort_keys=True).encode()
    root = hashlib.sha256(canon).hexdigest()
    problems = []
    if root != seal.get("root_digest"):
        problems.append("root_digest MISMATCH — sealed lake was altered")
    if "PROVENANCE.json" not in manifest:
        problems.append("PROVENANCE.json not under seal")
    return (len(problems) == 0), root, problems


# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description="Vector Compass pipeline (sealed-lake runner).")
    ap.add_argument("--probe", required=True, help="probe dir, e.g. lakes_vectorcompass/C1_Pulsar_Spin_Velocity")
    ap.add_argument("--config", required=True, help="configs_vectorcompass/<target>.json")
    ap.add_argument("--runs", default=None, help="receipts dir (default: <repo>/runs)")
    ap.add_argument("--regression", default=None, help="optional regression pin to diff against")
    ap.add_argument("--no-verify", action="store_true", help="skip seal verification (NOT for science)")
    ap.add_argument("--no-report", action="store_true", help="skip the figures/report stage")
    args = ap.parse_args()

    probe = os.path.abspath(args.probe)
    sealed_dir = os.path.join(probe, "lake", "sealed")
    runs_dir = os.path.abspath(args.runs) if args.runs else os.path.join(HERE, "..", "runs")
    cfg = Config.load(args.config)
    lake_name = cfg.require("lake")
    run_id = cfg.require("run_id")

    # late import so the engine has no hard dep on sidecar location
    from sidecar_vectorcompass import Sidecar
    sc = Sidecar(runs_dir, run_id)
    sc.event("CONFIG", path=os.path.relpath(args.config), md5=cfg.hash()[:12], lake=lake_name)

    # ---- VERIFY_SEAL ----
    sc.stage("VERIFY_SEAL")
    if args.no_verify:
        sc.event("WARN", msg="seal verification SKIPPED by flag")
        root = None
    else:
        ok, root, problems = verify_sealed(sealed_dir)
        sc.event("SEAL", ok=ok, root_digest=(root or "none")[:16])
        if not ok:
            for p in problems:
                sc.event("SEAL_PROBLEM", detail=p)
            sc.close("ABORT_UNSEALED")
            raise SystemExit(f"ABORT: {lake_name} failed seal verification: {problems}")

    # ---- VECTORIZE ----
    sc.stage("VECTORIZE")
    lake_csv = os.path.join(sealed_dir, cfg.require("lake_file"))
    required = cfg.require("completeness_policy.strict_non_null")
    strict_io.load_lake(lake_csv, required)  # sovereign strict gate: abort on any null in a required field
    sc.input_file("sealed_lake", lake_csv)
    df = pd.read_csv(lake_csv)
    n = len(df)
    sc.event("LOADED", rows=n, columns=",".join(df.columns))

    space = cfg.require("space")
    if space != "S2_onsky_2D":
        sc.close("ABORT_SPACE")
        raise SystemExit(f"this runner build wires S2_onsky_2D (C1). Config space={space} (C2/C3 path: vector_engine).")

    pa_spin = df["PA_spin_deg"].to_numpy(float)
    ux, uy = df["ux_sky"].to_numpy(float), df["uy_sky"].to_numpy(float)
    dth = df["dtheta_deg"].to_numpy(float)

    # ---- ENGINE_RUN ----
    sc.stage("ENGINE_RUN")
    ndraws = int(cfg.require("null.n_draws"))
    seed = int(cfg.require("null.seed"))
    res = test_with_measured_null(pa_spin, ux, uy, n_draws=ndraws, seed=seed)  # S = |mean exp(2i*dtheta)|
    sc.event("S2", value=round(res["S"], 6), phase_deg=res["mean_phase_deg"], config=res["config"])

    # ---- NULLS_GATES ----
    sc.stage("NULLS_GATES")
    S4 = float(abs(np.mean(np.exp(4j * np.deg2rad(dth)))))  # OPM-invariant 4-fold (AM-COMPASS-02)
    below_bar = res["S"] <= res["null_S_95"]
    sc.event("NULL_BAR", S_95=round(res["null_S_95"], 6), S_99=round(res["null_S_99"], 6))
    sc.event("S4_OPM", value=round(S4, 6), note="sense-blind: 90-periodic only, not alignment")
    sc.event("P_VALUE", empirical=round(res["p_empirical"], 6), analytic=round(res["p_analytic"], 6))

    # verdict honors AM-COMPASS-02: 2-fold is the alignment test; S4 cannot bless alignment
    if not below_bar and res["config"] == "aligned":
        verdict = "ALIGNMENT RECOVERED (S2 above bar, phase~0)"
    elif below_bar:
        verdict = ("NULL on 2-fold alignment (resolution-limited; not falsified). "
                   "S4 fired but is sense-blind." if S4 > res["null_S_95"] else
                   "NULL on 2-fold alignment (resolution-limited; not falsified).")
    else:
        verdict = f"2-fold above bar but phase={res['mean_phase_deg']}deg ({res['config']}) — not aligned"

    # ---- RECEIPT ----
    sc.stage("RECEIPT")
    receipt = {
        "run_id": run_id,
        "executed_utc": datetime.now(timezone.utc).isoformat(),
        "lake": lake_name,
        "lake_sealed_root_digest": root,
        "config_md5": cfg.hash(),
        "n": int(res["n"]),
        "S2_rayleigh_doubled": round(res["S"], 6),
        "S4_opm_fourfold": round(S4, 6),
        "mean_phase_deg": res["mean_phase_deg"],
        "phase_config": res["config"],
        "null_S_95": round(res["null_S_95"], 6),
        "null_S_99": round(res["null_S_99"], 6),
        "p_empirical": round(res["p_empirical"], 6),
        "p_analytic": round(res["p_analytic"], 6),
        "verdict": verdict,
        "control_status": "OUTSTANDING — not blessed (AM-COMPASS-02 Rev 2)",
    }
    os.makedirs(runs_dir, exist_ok=True)
    receipt_path = os.path.join(runs_dir, f"{run_id}.receipt.json")
    with open(receipt_path, "w") as f:
        json.dump(receipt, f, indent=2)
    sc.event("RECEIPT_WRITTEN", path=os.path.relpath(receipt_path))

    print("\n" + "=" * 70)
    print(f"C1 RECEIPT — {lake_name}")
    print("=" * 70)
    print(f"  n = {res['n']}   S2 = {res['S']:.6f}   S4 = {S4:.6f}")
    print(f"  95% bar = {res['null_S_95']:.6f}   p_emp = {res['p_empirical']:.4f}   phase = {res['mean_phase_deg']} ({res['config']})")
    print(f"  verdict: {verdict}")
    print("=" * 70)

    # ---- REPORT (figures stage; auto-runs all plugins over every target) ----
    if not args.no_report:
        sc.stage("REPORT")
        try:
            import generate_figures
            generate_figures.run(os.path.abspath(os.path.join(HERE, "..")), "vectorcompass", sidecar=sc)
        except Exception as e:
            sc.event("REPORT_WARN", error=str(e))

    # ---- optional REGRESSION diff ----
    status = "OK"
    if args.regression:
        sc.stage("REGRESSION")
        reg = json.load(open(args.regression))
        tol = reg["tolerance"]
        pins = reg["first_light"]
        checks = {
            "n": (int(res["n"]), int(pins["n"]), 0),
            "S2": (float(res["S"]), float(pins["S2"]), float(tol["S2"])),
            "S4": (float(S4), float(pins["S4"]), float(tol["S4"])),
        }
        all_ok = True
        print("\nREGRESSION vs first light:")
        for k, (got, want, t) in checks.items():
            ok = abs(got - want) <= t
            all_ok &= ok
            print(f"  {k:3s}: got {got:.6f}  pin {want:.6f}  tol {t:.0e}  -> {'PASS' if ok else 'FAIL'}")
            sc.event("REG_CHECK", key=k, got=round(got, 6), pin=want, ok=ok)
        print(f"  REGRESSION: {'GREEN' if all_ok else 'RED'}")
        status = "REGRESSION_GREEN" if all_ok else "REGRESSION_RED"
        sc.close(status)
        raise SystemExit(0 if all_ok else 2)

    sc.close(status)


if __name__ == "__main__":
    main()
