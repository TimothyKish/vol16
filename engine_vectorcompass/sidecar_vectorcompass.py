#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""
engine_vectorcompass/sidecar_vectorcompass.py

The run's black box. Every stage boundary, every input hash, every parameter is
written here AS IT HAPPENS, so a reader can reconstruct exactly what the engine did
without trusting the final receipt. Carried practice from the 1D/2D engines
(sidecar_period.py, sidecar_2d_period.py): the sidecar is append-only and mirrors
to stdout, so a crashed run still leaves a readable trail up to the failure point.
"""
import hashlib
import json
import os
import sys
from datetime import datetime, timezone


def sha256_file(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


class Sidecar:
    """Append-only run log. One per pipeline invocation."""

    def __init__(self, run_dir, run_id):
        os.makedirs(run_dir, exist_ok=True)
        self.path = os.path.join(run_dir, f"{run_id}.sidecar.log")
        self.run_id = run_id
        self._fh = open(self.path, "w", encoding="utf-8")
        self.event("SIDECAR_OPEN", run_id=run_id, utc=self._now())

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    def _write(self, line):
        self._fh.write(line + "\n")
        self._fh.flush()
        print(line)
        sys.stdout.flush()

    def event(self, tag, **fields):
        payload = " ".join(f"{k}={v}" for k, v in fields.items())
        self._write(f"[{self._now()}] {tag:18s} {payload}")

    def stage(self, name):
        self._write("-" * 78)
        self.event("STAGE", name=name)

    def input_file(self, role, path):
        digest = sha256_file(path) if os.path.isfile(path) else "MISSING"
        self.event("INPUT", role=role, path=os.path.relpath(path), sha256=digest[:16])
        return digest

    def close(self, status="OK"):
        self.event("SIDECAR_CLOSE", status=status, utc=self._now())
        self._fh.close()
        return self.path
