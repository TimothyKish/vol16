#!/usr/bin/env bash
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================
# lean/verify_lean.sh -- the "the math still proves" gate.
# A theorem that no longer compiles is a FAILED gate, the Lean analogue of a red regression.
# Run before a seal / in CI; NOT per-lake, NOT per-pipeline-run (it is about the engine's math).
set -e
cd "$(dirname "$0")"
echo "[LEAN] lake exe cache get (mathlib prebuilt oleans) ..."
lake exe cache get || echo "[LEAN] cache get unavailable; a from-source build may take a long time"
echo "[LEAN] lake build ..."
lake build
echo "[LEAN] PASS -- every Tier-1 theorem compiles (KishLattice.Axial)."
