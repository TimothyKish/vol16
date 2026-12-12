# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""Run receipts. Every run records what it was: config hashes, lake manifest state, timestamp,
and the engine fingerprint. A result without a receipt is not a result."""
import json, os, time

def write_receipt(run_dir, engine, config_hashes, lake_root, extra=None):
    from checksum import verify_manifest
    ok, problems = verify_manifest(lake_root) if os.path.exists(lake_root) else (False, ["no lake root"])
    receipt = {
        "engine": engine,
        "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "config_hashes": config_hashes,
        "lake_root": lake_root,
        "lake_sealed_ok": ok,
        "lake_problems": problems,
        "extra": extra or {},
    }
    os.makedirs(run_dir, exist_ok=True)
    path = os.path.join(run_dir, "RECEIPT.json")
    with open(path, "w") as f:
        json.dump(receipt, f, indent=2, sort_keys=True)
    return path, receipt
