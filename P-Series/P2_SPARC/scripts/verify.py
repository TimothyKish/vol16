#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================
import os
import sys

PROBE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPO = os.path.abspath(os.path.join(PROBE_DIR, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "engine_vectorpull"))

from run_pipeline_vectorpull import verify_sealed  # noqa: E402


def main():
    ok, root, problems = verify_sealed(os.path.join(PROBE_DIR, "lake", "sealed"))
    if not ok:
        raise SystemExit(f"VERIFY FAILED: {problems}")
    print(f"[VERIFY] PASS — root_digest = {root}")


if __name__ == "__main__":
    main()