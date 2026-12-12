#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""
STAGE 4 — seal.py  (lake layer, standalone)

Freeze lake/promoted/ into lake/sealed/ with a SHA-256 MANIFEST and a single root
digest (SEAL.json). The root digest — not the file tree — is what goes in the DOI.
Carries vol15-old tools/seal.py discipline:
  * SHA-256 (MD5 is collision-broken and disqualifying for a seal).
  * PROVENANCE.json is INSIDE the seal (it is the one file the seal exists to protect).
  * ABORTS on an empty manifest or a missing PROVENANCE.

    python seal.py              # seals this probe's promoted lake
"""
import hashlib
import json
import os
import shutil
from datetime import datetime, timezone

PROBE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROMOTED = os.path.join(PROBE_DIR, "lake", "promoted")
SEALED = os.path.join(PROBE_DIR, "lake", "sealed")
MANIFEST, SEALFILE = "MANIFEST.sha256.json", "SEAL.json"
SKIP = {MANIFEST, SEALFILE}


def sha256_file(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def main():
    if not os.path.isdir(PROMOTED) or not os.listdir(PROMOTED):
        raise SystemExit(f"SEAL ABORT: nothing in {PROMOTED}. Run promote.py first.")
    prov_src = os.path.join(PROMOTED, "PROVENANCE.json")
    if not os.path.isfile(prov_src):
        raise SystemExit("SEAL ABORT: PROVENANCE.json missing in promoted/. "
                         "A lake without provenance is not sovereign. Run promote.py.")

    # fresh sealed/ = exact copy of promoted/
    if os.path.isdir(SEALED):
        shutil.rmtree(SEALED)
    shutil.copytree(PROMOTED, SEALED)

    manifest = {}
    for dp, _, files in os.walk(SEALED):
        for fn in sorted(files):
            if fn in SKIP:
                continue
            fp = os.path.join(dp, fn)
            manifest[os.path.relpath(fp, SEALED).replace(os.sep, "/")] = sha256_file(fp)
    if not manifest:
        raise SystemExit("SEAL ABORT: zero files to seal.")
    if "PROVENANCE.json" not in manifest:
        raise SystemExit("SEAL ABORT: PROVENANCE.json not captured in manifest.")

    with open(os.path.join(SEALED, MANIFEST), "w") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
    canon = json.dumps(manifest, indent=2, sort_keys=True).encode()
    root_digest = hashlib.sha256(canon).hexdigest()
    seal = {
        "lake": os.path.basename(PROBE_DIR),
        "algorithm": "sha256",
        "n_files": len(manifest),
        "root_digest": root_digest,
        "sealed_utc": datetime.now(timezone.utc).isoformat(),
        "note": "root_digest covers every file including PROVENANCE.json. Record THIS value in the DOI.",
    }
    with open(os.path.join(SEALED, SEALFILE), "w") as f:
        json.dump(seal, f, indent=2)

    print(f"SEALED {os.path.basename(PROBE_DIR)}: {len(manifest)} files")
    for rel in sorted(manifest):
        print(f"    {manifest[rel][:16]}...  {rel}")
    print(f"ROOT DIGEST (put this in the DOI): {root_digest}")
    return root_digest


if __name__ == "__main__":
    main()
