# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""SHA-256 sealing and verification for directories (configs, receipts).
Carried lesson: a lake or config that changed since it was sealed is not the artifact that was
filed, and the engine must refuse to run on it. (Per Mondy's AM-LAKE-01 ruling, MD5 is
collision-broken and disqualifying for tamper evidence; SHA-256 everywhere. Lakes are sealed by
tools/seal.py + tools/verify.py, which also emit a DOI root digest.)"""
import hashlib, json, os

MANIFEST_NAME = "MANIFEST.sha256.json"

def md5_of(path, chunk=1 << 20):   # name kept for callers; now SHA-256
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()

def build_manifest(root):
    """Return {relpath: md5} for every file under root, excluding existing manifests."""
    manifest = {}
    for dirpath, _, files in os.walk(root):
        for fn in sorted(files):
            if fn == MANIFEST_NAME:
                continue
            full = os.path.join(dirpath, fn)
            manifest[os.path.relpath(full, root)] = md5_of(full)
    return manifest

def write_manifest(root):
    manifest = build_manifest(root)
    out = os.path.join(root, MANIFEST_NAME)
    with open(out, "w") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
    return out, manifest

def verify_manifest(root):
    """Return (ok, problems). ok=False if any file changed, vanished, or appeared unsealed."""
    mpath = os.path.join(root, MANIFEST_NAME)
    if not os.path.exists(mpath):
        return False, [f"no {MANIFEST_NAME} — nothing is sealed"]
    sealed = json.load(open(mpath))
    current = build_manifest(root)
    problems = []
    for rel, h in sealed.items():
        if rel not in current:
            problems.append(f"MISSING: {rel}")
        elif current[rel] != h:
            problems.append(f"CHANGED: {rel}")
    for rel in current:
        if rel not in sealed:
            problems.append(f"UNSEALED (new): {rel}")
    return (len(problems) == 0), problems
