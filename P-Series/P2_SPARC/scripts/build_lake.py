#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================
"""
STAGE 1 — build_lake.py (P2_SPARC lake layer, standalone)

Raw ingest only: download the two official Lelli, McGaugh & Schombert (2016)
SPARC machine-readable tables directly into lake/raw/ untouched. No cuts, no
derivations — that is promote.py.

    python build_lake.py
"""
import hashlib
import json
import os
from datetime import datetime, timezone

import requests

PROBE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RAW_DIR = os.path.join(PROBE_DIR, "lake", "raw")

SPARC_FILES = {
    "SPARC_Lelli2016c.mrt": [
        "http://astroweb.cwru.edu/SPARC/SPARC_Lelli2016c.mrt",
        "https://astroweb.cwru.edu/SPARC/SPARC_Lelli2016c.mrt",
    ],
    "MassModels_Lelli2016c.mrt": [
        "http://astroweb.cwru.edu/SPARC/MassModels_Lelli2016c.mrt",
        "https://astroweb.cwru.edu/SPARC/MassModels_Lelli2016c.mrt",
    ],
}


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download_file(fname, urls, out_path):
    errors = []
    for url in urls:
        try:
            print(f"[PULL] {fname} <- {url}")
            r = requests.get(url, timeout=60)
            if r.status_code != 200 or len(r.content) < 5000:
                errors.append(f"{url}: HTTP {r.status_code}, {len(r.content)} bytes")
                continue
            with open(out_path, "wb") as f:
                f.write(r.content)
            return url, len(r.content), _sha256(out_path)
        except Exception as exc:
            errors.append(f"{url}: {type(exc).__name__}: {exc}")
    raise SystemExit(f"STRICT I/O ABORT: failed to download {fname}:\n  - " + "\n  - ".join(errors))


def main():
    os.makedirs(RAW_DIR, exist_ok=True)
    manifest = {
        "lake": "P2_SPARC",
        "source": "Lelli, McGaugh & Schombert (2016), AJ 152, 157 (SPARC)",
        "pulled_utc": datetime.now(timezone.utc).isoformat(),
        "files": {},
    }
    for fname, urls in SPARC_FILES.items():
        out_path = os.path.join(RAW_DIR, fname)
        used_url, nbytes, digest = download_file(fname, urls, out_path)
        manifest["files"][fname] = {
            "url": used_url,
            "bytes": nbytes,
            "sha256": digest,
        }
        print(f"  [OK] {fname}: {nbytes:,} bytes (sha256={digest[:16]})")

    with open(os.path.join(RAW_DIR, "RAW_MANIFEST.json"), "w") as f:
        json.dump(manifest, f, indent=2)
    print("[BUILD] raw SPARC ingest complete. NEXT: validate.py --on raw, then promote.py.")


if __name__ == "__main__":
    main()