#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""
engine_vectorpull/run_pipeline_vectorpull.py

The Vector Pull orchestrator — P1 Leavitt POSITIVE-CONTROL path. Same shape as
run_pipeline_vectorcompass: read a SEALED lake, refuse to run unless byte-identical to its
seal, run the config-selected control, write an audited receipt + sidecar to runs/.

Stages (all logged):
    VERIFY_SEAL   -> refuse an unsealed/altered lake
    VECTORIZE     -> strict load; X = features_X (log10_P), y = target_y (abs_mag)
    LEAKAGE_GATE  -> B1: MAX 4-arm CV R^2 on the declared X (must be < kill threshold, ~0.9 is
                     Leavitt succeeding) + the Check-B self-test: abs_mag reconstructs from its
                     ingredients [G, plx_term, A_G] at R^2~1.0 (proves the gate WOULD fire if
                     ingredients leaked into X)
    ENGINE_RUN    -> Leavitt OLS: slope, R^2, t-stat
    NULLS_GATES   -> scramble null: permute y vs X, refit OLS, p = P(R^2_scr >= R^2_obs)
    RECEIPT       -> runs/<run_id>.receipt.json  (+ optional regression diff)

The real SPARC/P2 discriminating run stays gated in pull_engine.assert_sealed_or_refuse; this
runner is the pre-seal Cepheid control only.

Usage:
    python run_pipeline_vectorpull.py \
        --probe ../lakes_vectorpull/P1_Gaia_Cepheids \
        --config ../configs_vectorpull/p1_cepheids.json \
        --runs ../runs [--regression ../configs_vectorpull/p1_regression.json] [--no-verify]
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
sys.path.insert(0, HERE)

from config_loader import Config                 # noqa: E402
import strict_io                                  # noqa: E402
from leakage_gate import measure_leakage_r2       # noqa: E402

SKIP_IN_SEAL = {"MANIFEST.sha256.json", "SEAL.json"}


def _sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def verify_sealed(sealed_dir):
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
    root = hashlib.sha256(json.dumps(manifest, indent=2, sort_keys=True).encode()).hexdigest()
    problems = []
    if root != seal.get("root_digest"):
        problems.append("root_digest MISMATCH — sealed lake was altered")
    if "PROVENANCE.json" not in manifest:
        problems.append("PROVENANCE.json not under seal")
    return (len(problems) == 0), root, problems


def ols(x, y):
    """Leavitt OLS: returns slope, intercept, R^2, t_slope."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    n = len(x)
    slope, intercept = np.polyfit(x, y, 1)
    pred = slope * x + intercept
    ss_res = float(np.sum((y - pred) ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0
    sxx = float(np.sum((x - x.mean()) ** 2))
    se = np.sqrt((ss_res / (n - 2)) / sxx) if n > 2 and sxx > 0 else np.inf
    t = slope / se if se > 0 else np.inf
    return float(slope), float(intercept), float(r2), float(t)


def scramble_null_ols(x, y, n_reps, seed):
    """Permute y vs x, refit OLS, collect R^2. p = P(R^2_scrambled >= R^2_observed)."""
    rng = np.random.default_rng(seed)
    r2s = []
    for _ in range(n_reps):
        _, _, r2s_i, _ = ols(x, rng.permutation(y))
        r2s.append(r2s_i)
    return np.array(r2s)


def main():
    ap = argparse.ArgumentParser(description="Vector Pull pipeline — P1 Leavitt control.")
    ap.add_argument("--probe", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--runs", default=None)
    ap.add_argument("--regression", default=None)
    ap.add_argument("--no-verify", action="store_true")
    ap.add_argument("--no-report", action="store_true", help="skip the figures/report stage")
    args = ap.parse_args()

    probe = os.path.abspath(args.probe)
    sealed_dir = os.path.join(probe, "lake", "sealed")
    runs_dir = os.path.abspath(args.runs) if args.runs else os.path.join(HERE, "..", "runs")
    cfg = Config.load(args.config)
    lake_name, run_id = cfg.require("lake"), cfg.require("run_id")

    from sidecar_vectorpull import Sidecar
    sc = Sidecar(runs_dir, run_id)
    sc.event("CONFIG", path=os.path.relpath(args.config), md5=cfg.hash()[:12], lake=lake_name)

    # ---- VERIFY_SEAL ----
    sc.stage("VERIFY_SEAL")
    root = None
    if args.no_verify:
        sc.event("WARN", msg="seal verification SKIPPED by flag")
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
    strict_io.load_lake(lake_csv, cfg.require("pipeline.strict_non_null"))
    sc.input_file("sealed_lake", lake_csv)
    df = pd.read_csv(lake_csv)
    feats = cfg.require("features_X")
    target = cfg.require("target_y")
    X = df[feats].to_numpy(float)
    y = df[target].to_numpy(float)
    n = len(y)
    sc.event("LOADED", rows=n, features=",".join(feats), target=target)

    # ---- LEAKAGE_GATE (B1) ----
    sc.stage("LEAKAGE_GATE")
    thr = float(cfg.require("pipeline.leakage_threshold"))
    b1_r2, b1_arms = measure_leakage_r2(X, y, groups=None)
    sc.event("B1", max_cv_r2=round(b1_r2, 4), threshold=thr,
             verdict="PASS (not a tautology)" if b1_r2 <= thr else "DEAD")
    if b1_r2 > thr:
        sc.close("ABORT_LEAKAGE")
        raise SystemExit(f"LEAKAGE ABORT: B1 CV R^2 {b1_r2:.4f} > {thr}. Schema dead.")

    # Check-B self-test: abs_mag reconstructs from its ingredients -> R^2 ~ 1.0 (would fire)
    self_r2 = None
    st = cfg._d.get("selftest")
    if st and all(c in df.columns for c in (st["mag_col"], st["parallax_col"], st["extinction_col"])):
        zp = st.get("parallax_zp_uas", 0) / 1000.0
        corr_plx = df[st["parallax_col"]].to_numpy(float) - zp
        plx_term = 5.0 * np.log10(np.clip(corr_plx, 1e-6, None) / 1000.0)
        Xst = np.column_stack([df[st["mag_col"]].to_numpy(float), plx_term,
                               df[st["extinction_col"]].to_numpy(float)])
        self_r2, _ = measure_leakage_r2(Xst, y, groups=None)
        sc.event("SELFTEST", ingredients_cv_r2=round(self_r2, 6),
                 note="abs_mag is definitional in [G, plx_term, A_G] -> gate WOULD abort if these leaked into X")
    else:
        sc.event("SELFTEST", status="skipped (ingredient columns not in lake)")

    # ---- ENGINE_RUN (Leavitt OLS) ----
    sc.stage("ENGINE_RUN")
    x1 = X[:, 0]
    slope, intercept, r2, t = ols(x1, y)
    sc.event("LEAVITT", slope=round(slope, 4), intercept=round(intercept, 4),
             r2=round(r2, 4), t_slope=round(t, 2))

    # ---- NULLS_GATES (scramble) ----
    sc.stage("NULLS_GATES")
    reps = int(cfg.require("pipeline.scramble_reps"))
    seed = int(cfg.require("pipeline.scramble_seed"))
    null = scramble_null_ols(x1, y, reps, seed)
    p_scr = float(np.mean(null >= r2))
    sc.event("SCRAMBLE", reps=reps, null_max=round(float(null.max()), 4),
             p_value=round(p_scr, 6), bar95=round(float(np.quantile(null, 0.95)), 4))

    # verdict (AM-LAKE-03): instrument validated iff gate passes + scramble crushed + law recovered;
    # recovery-quality bar is separate (R^2 >= recovery_r2_min)
    r2_min = float(cfg.require("pipeline.recovery_r2_min"))
    instrument_ok = (b1_r2 <= thr) and (p_scr < 0.01) and (t < -3 or t > 3)
    recovery_met = r2 >= r2_min
    verdict = (("INSTRUMENT VALIDATED" if instrument_ok else "INSTRUMENT CHECK FAILED") +
               (f"; recovery bar R^2>={r2_min} MET" if recovery_met
                else f"; recovery bar R^2>={r2_min} NOT met (observable-limited)"))

    # ---- RECEIPT ----
    sc.stage("RECEIPT")
    receipt = {
        "run_id": run_id, "executed_utc": datetime.now(timezone.utc).isoformat(),
        "lake": lake_name, "lake_sealed_root_digest": root, "config_md5": cfg.hash(),
        "n": int(n),
        "B1_max_cv_r2": round(b1_r2, 4), "B1_arms": {k: round(v, 4) for k, v in b1_arms.items()},
        "selftest_ingredients_cv_r2": (round(self_r2, 6) if self_r2 is not None else None),
        "leavitt_slope": round(slope, 4), "leavitt_r2": round(r2, 4), "leavitt_t_slope": round(t, 2),
        "scramble_p": round(p_scr, 6), "scramble_null_max": round(float(null.max()), 4),
        "recovery_r2_min": r2_min, "recovery_met": bool(recovery_met),
        "verdict": verdict,
    }
    os.makedirs(runs_dir, exist_ok=True)
    rp = os.path.join(runs_dir, f"{run_id}.receipt.json")
    json.dump(receipt, open(rp, "w"), indent=2)
    sc.event("RECEIPT_WRITTEN", path=os.path.relpath(rp))

    print("\n" + "=" * 70)
    print(f"P1 RECEIPT — {lake_name}")
    print("=" * 70)
    print(f"  n = {n}   B1 max CV R2 = {b1_r2:.4f}" +
          (f"   self-test = {self_r2:.6f}" if self_r2 is not None else ""))
    print(f"  Leavitt slope = {slope:.4f}   R2 = {r2:.4f}   t = {t:.2f}")
    print(f"  scramble p = {p_scr:.6f}  (null max {null.max():.4f})")
    print(f"  verdict: {verdict}")
    print("=" * 70)

    # ---- REPORT (figures stage; auto-runs all plugins over every target) ----
    if not args.no_report:
        sc.stage("REPORT")
        try:
            import generate_figures
            generate_figures.run(os.path.abspath(os.path.join(HERE, "..")), "vectorpull", sidecar=sc)
        except Exception as e:
            sc.event("REPORT_WARN", error=str(e))

    status = "OK"
    if args.regression:
        sc.stage("REGRESSION")
        reg = json.load(open(args.regression))
        tol, pins = reg["tolerance"], reg["first_light"]
        obs = {"n": n, "B1_max_cv_r2": b1_r2, "leavitt_slope": slope,
               "leavitt_r2": r2, "scramble_p": p_scr}
        if self_r2 is not None:
            obs["selftest_ingredients_cv_r2"] = self_r2
        all_ok = True
        print("\nREGRESSION vs first light:")
        for k, want in pins.items():
            if k.startswith("_") or k not in obs:
                continue
            t_k = tol.get(k, 0)
            ok = abs(obs[k] - want) <= t_k
            all_ok &= ok
            print(f"  {k:28s}: got {obs[k]:.6f}  pin {float(want):.6f}  tol {t_k:.0e}  -> {'PASS' if ok else 'FAIL'}")
            sc.event("REG_CHECK", key=k, got=round(obs[k], 6), pin=want, ok=ok)
        print(f"  REGRESSION: {'GREEN' if all_ok else 'RED'}")
        status = "REGRESSION_GREEN" if all_ok else "REGRESSION_RED"
        sc.close(status)
        raise SystemExit(0 if all_ok else 2)

    sc.close(status)


if __name__ == "__main__":
    main()
