#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""
STAGE 4 (check) — verify.py  (lake layer, standalone)

Re-hash every file in lake/sealed/ and compare against MANIFEST.sha256.json, then
recompute the root digest and compare against SEAL.json. Reports MODIFIED / MISSING /
UNSEALED-EXTRA separately — an added file is as much a provenance break as a changed one.
Exit 0 only if the lake is byte-identical to its seal.

    python verify.py [--expect <root_digest>]
"""
import argparse
import hashlib
import json
import os
import sys

PROBE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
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
    ap = argparse.ArgumentParser()
    ap.add_argument("--expect", default=None, help="root digest recorded in the DOI")
    args = ap.parse_args()

    mpath, spath = os.path.join(SEALED, MANIFEST), os.path.join(SEALED, SEALFILE)
    for p in (mpath, spath):
        if not os.path.isfile(p):
            print(f"VERIFY FAIL: {os.path.basename(p)} missing — lake is unsealed.")
            return 1
    manifest, seal = json.load(open(mpath)), json.load(open(spath))

    on_disk = {}
    for dp, _, files in os.walk(SEALED):
        for fn in files:
            if fn in SKIP:
                continue
            fp = os.path.join(dp, fn)
            on_disk[os.path.relpath(fp, SEALED).replace(os.sep, "/")] = sha256_file(fp)

    modified = sorted(k for k in manifest if k in on_disk and on_disk[k] != manifest[k])
    missing = sorted(k for k in manifest if k not in on_disk)
    extra = sorted(k for k in on_disk if k not in manifest)
    recomputed = hashlib.sha256(json.dumps(manifest, indent=2, sort_keys=True).encode()).hexdigest()
    digest_ok = recomputed == seal.get("root_digest")
    expect_ok = args.expect is None or args.expect == seal.get("root_digest")

    print(f"lake          : {os.path.basename(PROBE_DIR)}")
    print(f"files in seal : {len(manifest)}   on disk: {len(on_disk)}")
    print(f"root digest   : {seal.get('root_digest')}")
    print(f"  recomputed  : {'MATCH' if digest_ok else 'MISMATCH — manifest was edited'}")
    if args.expect is not None:
        print(f"  vs DOI value: {'MATCH' if expect_ok else 'MISMATCH — not the sealed lake'}")
    for label, lst in (("MODIFIED", modified), ("MISSING", missing), ("UNSEALED EXTRA", extra)):
        if lst:
            print(f"  {label}: {lst}")

    ok = digest_ok and expect_ok and not (modified or missing or extra)
    print("VERIFY PASS — lake is byte-identical to its seal." if ok
          else "VERIFY FAIL — do not use this lake.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
