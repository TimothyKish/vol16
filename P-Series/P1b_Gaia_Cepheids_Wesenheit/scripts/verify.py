#!/usr/bin/env python3
"""Standalone seal verification for P1b_Gaia_Cepheids_Wesenheit."""
import os
import sys

PROBE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPO = os.path.abspath(os.path.join(PROBE_DIR, "..", ".."))
sys.path.insert(0, os.path.join(REPO, "engine_vectorpull"))
from run_pipeline_vectorpull import verify_sealed

ok, root, problems = verify_sealed(os.path.join(PROBE_DIR, "lake", "sealed"))
if not ok:
    raise SystemExit(f"VERIFY FAILED: {problems}")
print(f"[VERIFY] PASS — root_digest = {root}")
