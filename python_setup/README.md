# Environment Setup Guide (`python_setup`)

Step-by-step instructions to reproduce the KishLattice Python environment (and optional MIT Lean 4 verification layer) from a clean machine.

**Reference Workstation Snapshot (2026-11-22):**
- **Python:** 3.14.5 (64-bit)
- **Pip:** 26.3
- **Git:** 2.54.0
- **Lean 4:** 4.36.0 (via Elan; `lean/` mathlib builds sync automatically via `lake update`)

---

## Prerequisites

1. **Python 3.11–3.14 (64-bit):** Install from [python.org](https://www.python.org/downloads/). On Windows, check **"Add python.exe to PATH"** during installation.
2. **Git:** Install from [git-scm.com](https://git-scm.com/).
3. **Windows Only — Microsoft C++ Build Tools (if wheel compilation fails):**
   If `pip install` reports `Microsoft Visual C++ 14.0 or greater is required`, your machine needs the local C++ compiler to build performance-critical libraries from source:
   - Download and run `vs_buildtools.exe` from the official [Microsoft C++ Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/) page.
   - Check **"Desktop development with C++"** *(requires several GB of disk space)*.
   - Click **Install**, then **restart your terminal** so updated `PATH` variables load.
4. **Optional (Animations Only):** If you plan to render videos with `manim`, install [FFmpeg](https://ffmpeg.org/) and ensure it is on your `PATH`.

---

## Step 1: Clone the Repository

```bash
git clone https://github.com/TimothyKish/Holographic-Resonance-The-Geometry-of-a-Quantized-Universe.git
cd Holographic-Resonance-The-Geometry-of-a-Quantized-Universe
```

---

## Step 2: Create & Activate a Virtual Environment

Isolate project dependencies inside a virtual environment (`venv`) before installing packages.

### Windows (PowerShell)
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```
> **PowerShell Execution Policy Note:** If Windows blocks activation, run this once and retry:
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
> ```

### Windows (Git Bash)
```bash
python -m venv venv
source venv/Scripts/activate
```

### macOS / Linux
```bash
python3 -m venv venv
source venv/bin/activate
```

When active, your shell prompt will begin with `(venv)`.

---

## Step 3: Install Dependencies

Upgrade `pip` first so modern binary wheels resolve cleanly, then install the manifest:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

> **Alternative (Different Python Version or No Manim):** If you are on a different Python minor version or do not need `manim` animation rendering, install the core scientific stack instead:
> ```bash
> pip install -r requirements-core.txt
> ```

---

## Step 4: Verify Your Installation (Smoke Test)

Run this one-line check to confirm the core scientific, astronomy, gravitational-wave, materials, chemistry, and ML modules import cleanly:

```bash
python -c "import numpy, scipy, pandas, sympy, matplotlib, plotly, sklearn, astropy, astroquery, gwpy, h5py, networkx, rdkit, mp_api, pymatgen, spglib, jsonschema, yaml; print('Environment OK — NumPy', numpy.__version__, '| Astropy', astropy.__version__, '| Pymatgen', pymatgen.__version__)"
```

*(Optional animation check: `python -c "import manim; print('Manim', manim.__version__)"`)*

---

## Optional: MIT Lean 4 Formal Verification (`lean/`)

Volume 15 includes machine-checked statistical proofs (e.g., `KishLattice/Axial.lean`). To run the Lean verification gate locally:

1. **Install Elan (Lean version manager):**
   - **Windows (PowerShell):**
     ```powershell
     curl.exe -O --location https://elan.lean-lang.org/elan-init.ps1
     powershell -ExecutionPolicy Bypass -f elan-init.ps1
     Remove-Item .\elan-init.ps1
     $env:Path = "$env:USERPROFILE\.elan\bin;" + $env:Path
     ```
   - **macOS / Linux:**
     ```bash
     curl https://elan.lean-lang.org/elan-init.sh -sSf | sh
     ```
2. **Fetch Prebuilt Mathlib Cache & Build:**
   ```bash
   cd lean
   lake update          # syncs mathlib and writes matching lean-toolchain
   lake exe cache get   # downloads prebuilt mathlib oleans (avoids multi-hour compile)
   lake build           # compiles and verifies all theorems
   ```
   *(If `lake build` reports a toolchain mismatch, copy `.lake/packages/mathlib/lean-toolchain` into `lean/lean-toolchain` and re-run `lake build`.)*

---

## Troubleshooting

### 1. `Microsoft Visual C++ 14.0 or greater is required`
Install the **Desktop development with C++** workload via `vs_buildtools.exe` (see Prerequisites), restart your terminal, purge the pip cache, and re-run `pip install -r requirements.txt`.

### 2. "Ghost" Pip Cache Errors
If a previous install failed mid-build, clear the cache before retrying:
```bash
pip cache purge
pip install --no-cache-dir -r requirements.txt
```

### 3. Corrupted Git Submodule Metadata
If Git reports `Reactivating local git directory` or `branch yet to be born`, remove the stale submodule cache:
```bash
# Replace <vol_name> with the affected volume directory
rm -rf .git/modules/src/Unification/<vol_name>
```

### 4. Windows PowerShell `curl` Alias Error
Windows PowerShell 5.1 maps `curl` to `Invoke-WebRequest`. Always call `curl.exe` explicitly (or use PowerShell 7).

---

## Maintainer Note: Refreshing the Freeze

When updating the repository manifests from your active environment:

```powershell
pip freeze > requirements.txt
pip list --format=columns > modules_inventory.txt
pip list --not-required --format=columns > modules_top_level.txt
```