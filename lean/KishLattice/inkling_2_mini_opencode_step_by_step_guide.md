# Step-by-Step Guide: Running `llama-server` (Inkling 2 Mini) + `opencode`

Think of this as a simple **two-window setup**:

* **Window 1 (`llama-server`)** is the **brain**—it holds `Inkling-2-Mini` in memory and listens quietly on `127.0.0.1:9931`. You start it once and leave it minimized.
* **Window 2 (`opencode`)** is the **hands**—it sits inside your `vol16` folder, sends prompts to Window 1, edits files inside `*_reach01`, and runs `lake build` and `pytest`.

---

## Window 1 — Start `llama-server` (Fixed Single-Slot + 64K Context)

If an older `llama-server` is running in Window 1, press **`Ctrl+C`** to stop it, then start it with these exact flags:

```powershell
llama-server `
  -hf unsloth/Inkling-2-Mini-GGUF:UD-Q4_K_M `
  --alias inkling-2-mini `
  --no-op-offload `
  --jinja `
  --no-reasoning-preserve `
  -np 1 `
  -c 65536 `
  --host 127.0.0.1 `
  --port 9931
```

**Why those three new flags matter:**
* **`-np 1`** — Forces 1 active slot so OpenCode's background requests queue cleanly instead of colliding in a shared KV cache and triggering `Context size has been exceeded`.
* **`--no-reasoning-preserve`** — Prevents old `<thought>` blocks from piling up in the prompt on every turn (keeps prompts small and speeds up every turn).
* **`-c 65536`** — Gives the single slot a full **64K context** (plenty of headroom on your 64 GB RAM).

Wait until Window 1 prints `listening on http://127.0.0.1:9931`, then leave Window 1 open.

---

## Window 2 — Update `opencode.json` to 64K & Relaunch `opencode`

Run this quick one-liner in Window 2 (from `vol16`) to bump `opencode.json`'s context limit to `65536` to match, then check `SpacingRatio.lean`:

```powershell
(Get-Content opencode.json -Raw) -replace '"context": 32768', '"context": 65536' | Set-Content opencode.json -NoNewline
Get-Content lean\KishLattice\Reach01\SpacingRatio.lean
```

Then start a **fresh** OpenCode session (press `Ctrl+C` twice if the old one is still open, then run `opencode` again so it starts with a clean 0% context):

```powershell
opencode
```

---

## Inside `opencode` — Your Clean Task Prompts

Confirm the bottom bar says **`Inkling-2-Mini`**, then run one task per fresh session (`/new` between tasks keeps context tiny and fast):

* **Task 1 (if `SpacingRatio.lean` still has `sorry`):**
  > `Read AGENTS.md and TASKS.md. Do ONLY Task 1 right now: prove all 4 theorems in lean/KishLattice/Reach01/SpacingRatio.lean without changing any signatures or leaving sorry/axiom, then run "cd lean && lake build KishLattice.Reach01.SpacingRatio" and report the exact exit code.`

* **Task 2 (type `/new` first for a fresh context):**
  > `Read AGENTS.md and TASKS.md. Do ONLY Task 2 right now: prove both theorems in lean/KishLattice/Reach01/PoissonExpectation.lean without changing any signatures or leaving sorry/axiom, then run "cd lean && lake build KishLattice.Reach01.PoissonExpectation" and report the exact exit code.`

* **Task 3 (type `/new` first for a fresh context):**
  > `Read AGENTS.md and TASKS.md. Do ONLY Task 3 right now: build engine_reach01/spacing_ratio.py, tests_reach01/test_reach01_correspondence.py, and engine_reach01/calibrate_anchors.py, then run "powershell -File scripts_reach01\verify_reach01.ps1" and report the exact exit code and receipt values.`