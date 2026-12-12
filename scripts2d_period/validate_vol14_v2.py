#!/usr/bin/env python3
"""
validate_vol14_v2.py  --  referee-correction validator for Vol 14 v2.0
=======================================================================
Self-contained. No pipeline, no JSON, no engine. Pure re-derivation of the
resolution arithmetic the volume already defines, so every corrected number in
v2.0 can be reproduced from the spans stated in Table 6.2 by any reader.

REFEREE SECOND PASS (M. Kish). Three changes from the first draft:

  1. C_DEC is now DERIVED from the volume's primitive Delta_0 = 0.0215902
     nat/register rather than hard-coded as 0.025036, so the two cannot drift
     apart in Vol 15. (They already differed in the 6th decimal.)

  2. The two v1 raw-span lines are relabelled as an IDENTITY, not a check.
     The spans 3.36 / 8.01 dec were back-solved FROM the published M/N figures
     1.5936 / 3.7965, so reproducing those figures from those spans is circular.
     Kept for traceability, marked [id] not [ok].

  3. E14.2's combined LVK+LISA reach is no longer asserted. The 7.30 dec figure
     is a RAW MIN-MAX span across a bimodal population with a 1.82-decade empty
     desert -- the same convention error E14.1 corrects. The validator now
     reports all three support treatments and asserts only what survives:
     that stellar-mass alone cannot reach 16/pi, and that the raw figure is an
     UPPER BOUND whose break-even deflation is a razor-thin 1.139x.

    python validate_vol14_v2.py

Arithmetic (from the volume itself):
    Delta_0             = 0.0215902 nat per register        # primitive
    decades_required(N) = N^2 * Delta_0 / ln(10) * 2.67
    M/N at register N   = (span_decades / decades_required(N)) * 2.67
    resolution gate     = M/N > 2.67   <=>   span_decades > decades_required(N)
    in-family ceiling   = largest N with decades_required(N) < span_decades
"""
import sys
import math

DELTA_0 = 0.0215902            # nat per register  -- the volume's primitive
GATE    = 2.67                 # resolution gate
LN10    = math.log(10.0)
C_DEC   = DELTA_0 / LN10 * GATE   # = 0.0250353  (v1 hard-coded 0.025036)

ok = True

def check(label, got, want, tol=0.01, unit=""):
    global ok
    hit = abs(got - want) <= tol
    ok = ok and hit
    print(f"  [{'ok ' if hit else 'XX '}] {label:44s} got {got:9.4f}{unit}   expect {want:9.4f}{unit}")

def ident(label, got, want, unit=""):
    """Traceability identity, NOT an independent check -- input was back-solved
    from the expected value. Printed, never gated."""
    print(f"  [id ] {label:44s} got {got:9.4f}{unit}   (circular w/ {want:.4f}{unit})")

def dec_required(N): return N * N * C_DEC
def MN(span_dec, N): return (span_dec / dec_required(N)) * GATE
def ceiling(span_dec):
    # strict inequality, matching the gate M/N > 2.67
    N = 0
    while dec_required(N + 1) < span_dec:
        N += 1
    return N

print("=" * 76)
print(" Vol 14 v2.0  --  referee-correction validation  (second pass)")
print("=" * 76)
print(f"\n  Delta_0 = {DELTA_0} nat/register  ->  C_dec = {C_DEC:.7f} decades/register^2")
print(f"  (v1 hard-coded 0.025036; difference is immaterial but now cannot drift)")

# ---------------------------------------------------------------------------
# E14.1 -- Table 6.1 span-convention correction (velocity x luminosity)
# ---------------------------------------------------------------------------
print("\nE14.1  Pre-flight table, register N = 15 (the 15/pi promotion target)")
print(f"  decades_required(15) = {dec_required(15):.4f}\n")

print(" (a) v1 'as returned' -- RAW min-max spans [TRACEABILITY ONLY, circular]:")
ident("velocity  raw span -> M/N@15",  MN(3.36, 15), 1.5936)
ident("luminosity raw span -> M/N@15", MN(8.01, 15), 3.7965)

print("\n (b) v2.0 corrected -- EFFECTIVE 99% spans (Form F standard, Table 6.2):")
eff_v = 4.33 / LN10      # 4.33 nat  -> 1.880 decades
eff_l = 12.10 / LN10     # 12.10 nat -> 5.255 decades
check("velocity  eff span (dec)",       eff_v, 1.880, tol=0.005, unit=" dec")
check("luminosity eff span (dec)",      eff_l, 5.255, tol=0.005, unit=" dec")
check("velocity  eff -> M/N@15",        MN(eff_v, 15), 0.89, tol=0.01)
check("luminosity eff -> M/N@15",       MN(eff_l, 15), 2.49, tol=0.01)
check("velocity  in-family ceiling N",  ceiling(eff_v), 8,  tol=0.0)
check("luminosity in-family ceiling N", ceiling(eff_l), 14, tol=0.0)
v_pass, l_pass = MN(eff_v, 15) > GATE, MN(eff_l, 15) > GATE
print(f"      gate @15  velocity  : {'PASS' if v_pass else 'FAIL'}   (expect FAIL)")
print(f"      gate @15  luminosity: {'PASS' if l_pass else 'FAIL'}   (expect FAIL)")
ok = ok and (not v_pass) and (not l_pass)
print("      => outcome unchanged: still a null (both axes fail the 15/pi gate).")

# ---------------------------------------------------------------------------
# REGRESSION -- Chapter 7 must NOT move (nuclear door stays closed)
# ---------------------------------------------------------------------------
print("\nREGRESSION  Chapter 7 (must be unchanged), N = 15")
check("half-life   16.4 dec -> M/N@15",  MN(16.4, 15), 7.77, tol=0.02)
check("decay energy 0.90 dec -> M/N@15", MN(0.90, 15), 0.43, tol=0.02)
ok = ok and (MN(16.4, 15) > GATE) and (MN(0.90, 15) <= GATE)
print("      half-life PASS, decay energy FAIL -> door closed, as stated.")

# ---------------------------------------------------------------------------
# E14.2 -- deferral is to LISA, not O4/O5.  MECHANISM asserted; REACH bounded.
# ---------------------------------------------------------------------------
print("\nE14.2  Ringdown reach is set by remnant-MASS range (f220 ~ F(a)/M)")

def F_berti(a): return 1.5251 - 1.1568 * (1.0 - a) ** 0.1292

stellar = math.log10(150.0 / 5.0)
need_16 = dec_required(16)
check("stellar remnant span (dec)",      stellar, 1.48, tol=0.01, unit=" dec")
check("stellar in-family ceiling N",     ceiling(stellar), 7, tol=0.0)
check("decades needed to reach 16/pi",   need_16, 6.41, tol=0.01, unit=" dec")
ok = ok and (stellar < need_16)
print("      ASSERTED: stellar-mass band alone CANNOT reach 16/pi.")

print("\n  spin does not rescue it (and makes the mass figure conservative):")
spin_dec = math.log10(F_berti(0.99) / F_berti(0.0))
check("F(0)",                            F_berti(0.0),  0.3683, tol=0.001)
check("F(0.99)",                         F_berti(0.99), 0.8870, tol=0.001)
check("spin-only log-span (dec)",        spin_dec, 0.382, tol=0.005, unit=" dec")
check("spin-only ceiling N",             ceiling(spin_dec), 3, tol=0.0)
print("      => frequency span >= mass span. Mass range is a LOWER bound.")

print("\n  combined LVK+LISA reach -- NOT asserted (raw span is inadmissible):")
raw_comb = math.log10(1e8 / 5.0)
void     = math.log10(1e4 / 150.0)
check("raw min-max combined span (dec)", raw_comb, 7.30, tol=0.02, unit=" dec")
check("intermediate-mass desert (dec)",  void, 1.82, tol=0.01, unit=" dec")
print()
for name, eff in (("raw min-max (UPPER BOUND)",   raw_comb),
                  ("desert excised",              raw_comb - void),
                  ("optimistic IMBH fill to 1e3", raw_comb - math.log10(1e4/1e3))):
    verdict = "reached" if eff > need_16 else "NOT reached"
    print(f"   {name:30s} eff={eff:6.3f} dec  M/N@16={MN(eff,16):5.3f}  "
          f"ceiling={ceiling(eff):2d}/pi  16/pi {verdict}")
breakeven = raw_comb / need_16
check("break-even deflation factor",     breakeven, 1.139, tol=0.005, unit="x")
print(f"      NIST anchor deflated 23.04 -> 6.77 nat = {23.04/6.77:.2f}x, i.e. {23.04/6.77/breakeven:.1f}x "
      f"more than the budget.")
print("      ASSERTED: 17/pi is an UPPER BOUND only. Whether 16/pi is reachable")
print("      is UNDETERMINED until the realised mass distribution exists (P14.1).")
# deliberately NOT gated on reach16 -- that was the first-pass error.

print("\n" + "=" * 76)
print(" ALL CHECKS PASSED" if ok else " *** CHECKS FAILED ***")
print("=" * 76)
sys.exit(0 if ok else 1)