$ErrorActionPreference = "Stop"

Write-Host "=== GATE A: Anti-Cheat Scan (sorry / admit / axiom) ==="
$cheats = Select-String -Path "lean\KishLattice\Reach01\SpacingRatio.lean", "lean\KishLattice\Reach01\PoissonExpectation.lean" `
                        -Pattern "\b(sorry|admit|axiom)\b"
if ($cheats) {
    Write-Error "FAILED GATE A: Forbidden keyword found:`n$cheats"
    exit 1
}

Write-Host "=== GATE B: Lean 4 Kernel Build ==="
Push-Location lean
lake build KishLattice.Reach01.SpacingRatio KishLattice.Reach01.PoissonExpectation
if ($LASTEXITCODE -ne 0) { Pop-Location; exit $LASTEXITCODE }
Pop-Location

Write-Host "=== GATE C: Python Correspondence & Unit Tests ==="
pytest tests_reach01\test_reach01_correspondence.py -q
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "=== GATE D: Two-Anchor Real-Data Calibration Receipt ==="
python engine_reach01\calibrate_anchors.py --config configs_reach01\mirror_a_cal.json
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "=== ALL 4 REACH-01 / MIRROR A GATES GREEN ==="