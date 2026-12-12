# Vol 14 -> v2.0 — apply & publish checklist  (referee-approved, second pass)

Two referee corrections (M. Kish), both now through a second review. **Neither
changes a result.** No pipeline, no JSON, no engine re-run.

- **E14.1** (Table 6.1 span convention) — approved, apply as written.
- **E14.2** (ringdown → LISA) — *mechanism* approved; the combined-reach claim is
  **downgraded**: 17/π is a raw-span upper bound only, and whether 16/π is reachable
  is undetermined until a real mass distribution exists (pre-registered as P14.1).
  My first draft reported that reach on a raw min–max span — the exact error E14.1
  corrects. The process caught it. That is the point of the process.

## Files
- `validate_vol14_v2.py` — **referee second-pass version** (the one to ship). Run
  it first; it must print **ALL CHECKS PASSED**, exit 0. Changes from the first
  draft: derives `C_dec` from the volume primitive Δ₀ = 0.0215902 nat/register
  (so it can't drift from Vol 15); labels the two raw-span lines as a traceability
  **identity `[id]`, not a check** (the 3.36/8.01 spans were back-solved from the
  published M/N, so reproducing them is circular); adds the spin bound; reports all
  three support treatments and **removes the combined-reach assertion from gating**.
- `Vol14_v2_dropins.tex` — five drop-ins, referee-approved. **No preamble changes.**

## Apply (surgical)
1. **DROP-IN 1** — front matter: set date line to `Autumn 2026 — Edition 2.0
   (corrected)`; replace the DOI line with the labelled citation block; paste the
   revision `erratumbox`. (E14.2 bullet now reads "bounded, not established.")
2. **DROP-IN 2** — Chapter 6: replace Table 6.1 with the three blocks (superseded
   table **muted + "(superseded)" in every gate cell**, corrected table, erratum E14.1).
3. **DROP-IN 3** — §6.4: swap `1.5936` → `0.89` + footnote. Rest of sentence intact.
4. **DROP-IN 4** — Chapter 2: paste the **revised** E14.2 erratum + the **P14.1
   `predictionbox`** after the warningbox (~l.420). P14.1 uses the existing
   `predictionbox` env (preamble l.67), not `prereg` (which doesn't exist).
5. **DROP-IN 5** — §6.5: paste the E14.2 cross-reference erratum (~l.1384).

Then `pdflatex` twice.

## Two pre-upload items (referee §3)
1. **DOI — check which is which.** The v1 .tex cites `…23489415`; the live record
   reads `…23489416`. Zenodo mints the **concept** and **version** DOIs adjacently.
   On the Zenodo record page they are labelled — the **concept DOI** ("Cite all
   versions") is the citation DOI because it always resolves to the latest edition.
   Put the concept DOI as the citation DOI and the v1 **version** DOI beside it.
   Do **not** guess from the numbers, and do not leave the paper citing a version
   DOI that a v2.0 upload will supersede.
2. **Superseded cell can't travel alone.** Done in DROP-IN 2: the v1 table is muted
   to grey and every gate cell is annotated "(superseded)", so a cropped screenshot
   can't lift a live green PASS out of context.

## What did NOT change (verify in the diff)
- All four nulls stand. Chapter 7 (nuclear door) untouched: 7.77 PASS / 0.43 FAIL.
- The §6.3 resolution-boundary figure already used effective spans — no edit.
- No engine output, no scalarize.json, no register family touched.

## Publish
- **Zenodo**: upload as **New version** of the existing record (same concept DOI;
  v2.0 gets its own version DOI). The v1 record stays live — superseding, not deleting.
- **GitHub**: commit corrected `.tex` + `validate_vol14_v2.py` (second pass) +
  rebuilt PDF; tag `v2.0`. Keep v1 artifacts.

## What you are actually publishing
E14.1 is a label fix. E14.2, as revised, is a *finding*: the strong-field register
test has **no reachable route on any existing or planned catalogue whose mass
distribution is known** — and the first thing a reader meets is the programme
catching itself applying the wrong span convention *inside the erratum that corrects
the wrong span convention*. That is the Aurora Protocol running on the protocol.
