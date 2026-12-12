#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""
generate_figures.py  --  the REPORT / figures stage (Vector engines).

Mirrors the main engine's Vol 11 Visual Suite Executor: auto-discovers report_*.py plugins in
reports_<engine>/reports/, builds a context dict from the pipeline artifacts (every target config
in configs_<engine>/ plus its receipt and sealed lake), and calls each plugin's generate(context)
in sequence. Writes a sidecar heartbeat between plugins and a figures_index.json at the end. Reports
can be turned off by moving them into reports_<engine>/disabled_reports/ (only reports/ is scanned).

As lakes are added, drop a config into configs_<engine>/ (with run_id + lake) and this stage reports
against it automatically. run_pipeline_<engine> calls run() as its final stage.

Plugins implement:   def generate(context: dict) -> list[str]   (paths created)

context = {
  "engine", "root_path", "configs_dir", "runs_dir", "lakes_dir",
  "output_dir"  (reports_<engine>/output/run_TIMESTAMP),
  "run_timestamp", "heartbeat"(fn pct,action),
  "targets": [ {config_path, config, run_id, lake, lake_file, receipt_path, receipt|None,
                sealed_lake|None} ... ]   # one per target config, regression pins excluded
}

    python generate_figures.py --engine vectorcompass            # standalone
"""
import argparse
import importlib.util
import json
import os
import time
from datetime import datetime, timezone


def utc_now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def _load_json(path):
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return None


def build_targets(root, engine):
    configs_dir = os.path.join(root, f"configs_{engine}")
    runs_dir = os.path.join(root, "runs")
    lakes_dir = os.path.join(root, f"lakes_{engine}")
    targets = []
    if not os.path.isdir(configs_dir):
        return targets, configs_dir, runs_dir, lakes_dir
    for fn in sorted(os.listdir(configs_dir)):
        if not fn.endswith(".json") or fn.endswith("_regression.json"):
            continue
        cfg = _load_json(os.path.join(configs_dir, fn))
        if not cfg or "run_id" not in cfg or "lake" not in cfg:
            continue  # helper config (nulls.json, gates.json, pull_sparc.json): not a target
        run_id, lake, lake_file = cfg["run_id"], cfg["lake"], cfg.get("lake_file", "")
        receipt_path = os.path.join(runs_dir, f"{run_id}.receipt.json")
        sealed = os.path.join(lakes_dir, lake, "lake", "sealed", lake_file)
        targets.append({
            "config_path": os.path.join(configs_dir, fn), "config": cfg,
            "run_id": run_id, "lake": lake, "lake_file": lake_file,
            "receipt_path": receipt_path, "receipt": _load_json(receipt_path),
            "sealed_lake": sealed if os.path.isfile(sealed) else None,
        })
    return targets, configs_dir, runs_dir, lakes_dir


def discover_plugins(reports_dir):
    if not os.path.isdir(reports_dir):
        return []
    return [os.path.join(reports_dir, f) for f in sorted(os.listdir(reports_dir))
            if f.startswith("report_") and f.endswith(".py")]


def _load_plugin(path):
    spec = importlib.util.spec_from_file_location(os.path.splitext(os.path.basename(path))[0], path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(root, engine, sidecar=None):
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    reports_base = os.path.join(root, f"reports_{engine}")
    reports_dir = os.path.join(reports_base, "reports")
    output_dir = os.path.join(reports_base, "output", f"run_{ts}")
    os.makedirs(output_dir, exist_ok=True)
    hb_path = os.path.join(reports_base, "output", "figures_heartbeat.json")

    targets, configs_dir, runs_dir, lakes_dir = build_targets(root, engine)
    plugins = discover_plugins(reports_dir)
    n_targets_with_receipt = sum(1 for t in targets if t["receipt"])

    def heartbeat(pct, action):
        try:
            json.dump({"timestamp_utc": utc_now(), "progress_pct": round(pct, 1),
                       "current_action": action}, open(hb_path, "w"))
        except Exception:
            pass
        if sidecar:
            sidecar.event("FIGURES_HB", pct=round(pct, 1), action=action)

    print(f"\n[{utc_now()}] FIGURES ({engine}): {len(plugins)} plugin(s), "
          f"{len(targets)} target(s) ({n_targets_with_receipt} with a receipt)")
    for t in targets:
        print(f"    target {t['lake']:28s} receipt={'yes' if t['receipt'] else 'MISSING'}")
    if not plugins:
        print(f"    [INFO] no report_*.py in {reports_dir} (add plugins or move them out of disabled_reports/)")

    context = {"engine": engine, "root_path": root, "configs_dir": configs_dir,
               "runs_dir": runs_dir, "lakes_dir": lakes_dir, "output_dir": output_dir,
               "run_timestamp": ts, "targets": targets, "heartbeat": heartbeat}

    all_files, results = [], []
    t0 = time.time()
    for i, pp in enumerate(plugins):
        name = os.path.splitext(os.path.basename(pp))[0]
        heartbeat(100.0 * i / max(1, len(plugins)), f"{i+1}/{len(plugins)}: {name}")
        try:
            mod = _load_plugin(pp)
            if not hasattr(mod, "generate"):
                results.append({"plugin": name, "status": "skipped (no generate)"}); continue
            made = mod.generate(context) or []
            made = [str(x) for x in made]
            all_files += made
            results.append({"plugin": name, "status": "ok", "files": made})
            print(f"    [{name}] OK — {len(made)} file(s)")
        except Exception as e:
            import traceback
            results.append({"plugin": name, "status": "error", "error": str(e)})
            print(f"    [{name}] FAIL: {e}")
            traceback.print_exc()

    heartbeat(100.0, "complete")
    index = {"engine": engine, "run_timestamp": ts, "generated_utc": utc_now(),
             "elapsed_s": round(time.time() - t0, 2), "n_targets": len(targets),
             "plugins": results, "files": all_files}
    json.dump(index, open(os.path.join(output_dir, "figures_index.json"), "w"), indent=2)
    print(f"[{utc_now()}] FIGURES complete — {len(all_files)} file(s) -> {output_dir}")
    return index


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", choices=["vectorcompass", "vectorpull"], required=True)
    ap.add_argument("--root", default=None, help="vol15 root (default: parent of this engine dir)")
    args = ap.parse_args()
    root = os.path.abspath(args.root) if args.root else os.path.abspath(
        os.path.join(os.path.dirname(__file__), ".."))
    run(root, args.engine)


if __name__ == "__main__":
    main()
