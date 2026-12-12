#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================
"""STAGE 5 — seal.py (P1b Wesenheit lake layer; matches engine verify_sealed())."""
import hashlib
import json
import os
import shutil
from datetime import datetime, timezone

PROBE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROMOTED = os.path.join(PROBE_DIR, "lake", "promoted")
SEALED = os.path.join(PROBE_DIR, "lake", "sealed")
SKIP_IN_SEAL = {"MANIFEST.sha256.json", "SEAL.json"}


def _sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def main():
    if not os.path.isfile(os.path.join(PROMOTED, "P1b_lake.csv")):
        raise SystemExit("SEAL ABORT: lake/promoted/P1b_lake.csv missing. Run promote.py first.")
    os.makedirs(SEALED, exist_ok=True)
    for fn in sorted(os.listdir(PROMOTED)):
        src = os.path.join(PROMOTED, fn)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(SEALED, fn))

    manifest = {}
    for dp, _, files in os.walk(SEALED):
        for fn in sorted(files):
            if fn in SKIP_IN_SEAL:
                continue
            fp = os.path.join(dp, fn)
            manifest[os.path.relpath(fp, SEALED).replace(os.sep, "/")] = _sha256(fp)

    root = hashlib.sha256(json.dumps(manifest, indent=2, sort_keys=True).encode()).hexdigest()
    with open(os.path.join(SEALED, "MANIFEST.sha256.json"), "w") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
    with open(os.path.join(SEALED, "SEAL.json"), "w") as f:
        json.dump({
            "lake": "P1b_Gaia_Cepheids_Wesenheit",
            "sealed_utc": datetime.now(timezone.utc).isoformat(),
            "root_digest": root,
            "files": sorted(manifest.keys()),
        }, f, indent=2)
    print(f"[SEAL] P1b_Gaia_Cepheids_Wesenheit SEALED. root_digest = {root}")


if __name__ == "__main__":
    main()