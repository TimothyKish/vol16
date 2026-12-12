#!/usr/bin/env python3
# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================
"""Fetch official ENDF/B-VIII.1 (or VIII.0 / VII.1) s-wave (L=0, J^pi=1/2+)
neutron resonances for even-even 166Er (MAT 6837 — canonical Nuclear Data
Ensemble GOE positive control) from the IAEA Nuclear Data Services mirror.

    python scripts_reach01/fetch_anchor1_endf.py
    python scripts_reach01/fetch_anchor1_endf.py --local-file path/to/n_068-Er-166_6837.zip
"""
import argparse
import csv
import hashlib
import io
import json
import math
import os
import re
import zipfile
from datetime import datetime, timezone

import requests

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(REPO, "lakes_reach01", "controls", "anchor1_nuclear_goe")

IAEA_BASE = "https://www-nds.iaea.org/public/download-endf"

# IAEA NDS returns HTTP 403 to non-browser User-Agents (documented on IAEA NDS API guide)
BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "*/*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www-nds.iaea.org/public/download-endf/",
}

DIRECT_CANDIDATES = [
    ("IAEA_ENDFB_VIII.1", f"{IAEA_BASE}/ENDF-B-VIII.1/n/n_068-Er-166_6837.zip"),
    ("IAEA_ENDFB_VIII.1", f"{IAEA_BASE}/ENDF-B-VIII.1/n/n_6837_68-Er-166.zip"),
    ("IAEA_ENDFB_VIII.0", f"{IAEA_BASE}/ENDF-B-VIII.0/n/n_6837_68-Er-166.zip"),
    ("IAEA_ENDFB_VIII.0", f"{IAEA_BASE}/ENDF-B-VIII.0/n/n_068-Er-166_6837.zip"),
    ("IAEA_ENDFB_VII.1",  f"{IAEA_BASE}/ENDF-B-VII.1/n/n_6837_68-Er-166.zip"),
]

INDEX_FALLBACKS = [
    ("IAEA_ENDFB_VIII.1", f"{IAEA_BASE}/ENDF-B-VIII.1"),
    ("IAEA_ENDFB_VIII.0", f"{IAEA_BASE}/ENDF-B-VIII.0"),
    ("IAEA_ENDFB_VII.1",  f"{IAEA_BASE}/ENDF-B-VII.1"),
]


def _endf_float(field: str) -> float:
    s = field.strip()
    if not s:
        return 0.0
    # ENDF omits 'E' in exponents, e.g. ' 1.558000+1' -> '1.558000e+1'
    s = re.sub(r"(?<=\d)([+-]\d+)$", r"e\1", s)
    return float(s)


def _parse_endf_fields(line: str):
    return [_endf_float(line[i : i + 11]) for i in range(0, 66, 11)]


def _extract_endf_text(content: bytes, label: str) -> str:
    if label.lower().endswith(".zip") or content[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(content)) as zf:
            names = [n for n in zf.namelist() if not n.endswith("/")]
            if not names:
                raise ValueError("empty zip archive")
            return zf.read(names[0]).decode("utf-8", errors="replace")
    return content.decode("utf-8", errors="replace")


def _try_fetch(session: requests.Session, name: str, url: str):
    try:
        print(f"[PULL] {name}: {url}")
        r = session.get(url, timeout=60)
        if r.status_code == 200 and len(r.content) > 5000:
            return _extract_endf_text(r.content, url), name, url
        print(f"  [MISS] HTTP {r.status_code} ({len(r.content)} bytes)")
    except Exception as exc:
        print(f"  [WARN] {name}: {type(exc).__name__}: {exc}")
    return None, None, None


def fetch_endf_166er():
    session = requests.Session()
    session.headers.update(BROWSER_HEADERS)

    for name, url in DIRECT_CANDIDATES:
        txt, used_name, used_url = _try_fetch(session, name, url)
        if txt is not None:
            return txt, used_name, used_url

    # Automatic index discovery fallback if naming pattern shifted
    for name, base_url in INDEX_FALLBACKS:
        idx_url = f"{base_url}/n-index.htm"
        try:
            print(f"[INDEX] Checking {idx_url} for Er-166 ...")
            r = session.get(idx_url, timeout=60)
            if r.status_code != 200:
                print(f"  [MISS] HTTP {r.status_code}")
                continue
            m = re.search(r'href=["\']([^"\']*Er[-_]?166[^"\']*\.zip)["\']', r.text, re.I)
            if not m:
                m = re.search(r'(n/[^"\'\s<>]*Er[-_]?166[^"\'\s<>]*\.zip)', r.text, re.I)
            if m:
                rel = m.group(1).lstrip("/")
                full_url = f"{base_url}/{rel}"
                txt, used_name, used_url = _try_fetch(session, name, full_url)
                if txt is not None:
                    return txt, used_name, used_url
        except Exception as exc:
            print(f"  [WARN] index {name}: {exc}")

    raise SystemExit(
        "STRICT I/O ABORT: failed to download ENDF 166Er file from all IAEA mirrors.\n"
        "Manual browser fallback: open https://www-nds.iaea.org/public/download-endf/ENDF-B-VIII.1/n/n_068-Er-166_6837.zip\n"
        "in Chrome/Edge and run: python scripts_reach01/fetch_anchor1_endf.py --local-file <downloaded_zip>"
    )


def parse_mf2_mt151_swave(text: str):
    """Parse ENDF-6 MF=2 MT=151 resolved resonance region and extract L=0, E_r > 0."""
    lines = [
        ln for ln in text.splitlines()
        if len(ln) >= 75 and ln[70:72].strip() == "2" and ln[72:75].strip() == "151"
    ]
    if len(lines) < 10:
        raise SystemExit("STRICT I/O ABORT: MF=2 MT=151 block not found in ENDF file.")

    # Line 0: HEAD (ZA, AWR, ..., NIS)
    # Line 1: CONT (ZAI, ABN, ..., LFW, NER)
    # Line 2: CONT (EL, EH, LRU, LRF, NRO, NAPS)
    idx = 0
    _ = _parse_endf_fields(lines[idx]); idx += 1
    _ = _parse_endf_fields(lines[idx]); idx += 1
    f_range = _parse_endf_fields(lines[idx]); idx += 1
    lru = int(round(f_range[2]))
    lrf = int(round(f_range[3]))
    nro = int(round(f_range[4]))
    if lru != 1 or lrf not in (1, 2, 3):
        raise SystemExit(f"STRICT I/O ABORT: unexpected resolved format LRU={lru}, LRF={lrf}.")

    # Skip optional energy-dependent scattering radius TAB1 record if NRO != 0
    if nro != 0:
        f_tab = _parse_endf_fields(lines[idx]); idx += 1
        nr, np_pts = int(round(f_tab[4])), int(round(f_tab[5]))
        idx += math.ceil(2 * nr / 6) + math.ceil(2 * np_pts / 6)

    f_spi = _parse_endf_fields(lines[idx]); idx += 1
    spi = f_spi[0]
    nls = int(round(f_spi[4]))
    if abs(spi) > 1e-6:
        raise SystemExit(f"STRICT I/O ABORT: target spin SPI={spi} != 0 (not pure 1/2+ s-wave).")

    resonances = []
    for _ in range(nls):
        f_l = _parse_endf_fields(lines[idx]); idx += 1
        l_val = int(round(f_l[2]))
        nrs = int(round(f_l[5]))
        for _ in range(nrs):
            f_res = _parse_endf_fields(lines[idx]); idx += 1
            er_ev = f_res[0]
            j_val = abs(f_res[1])
            if l_val == 0 and er_ev > 0.0 and abs(j_val - 0.5) < 1e-6:
                resonances.append((er_ev, j_val, "+", l_val))
    resonances.sort(key=lambda t: t[0])
    return resonances


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--local-file", default=None, help="optional local .zip or .endf file path")
    args = ap.parse_args()

    os.makedirs(OUT_DIR, exist_ok=True)
    if args.local_file:
        with open(args.local_file, "rb") as f:
            raw_text = _extract_endf_text(f.read(), args.local_file)
        used_name = "LOCAL_ENDF_FILE"
        used_url = os.path.abspath(args.local_file)
    else:
        raw_text, used_name, used_url = fetch_endf_166er()

    raw_path = os.path.join(OUT_DIR, "n-068_Er_166.endf")
    with open(raw_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(raw_text)

    res = parse_mf2_mt151_swave(raw_text)
    if len(res) < 50:
        raise SystemExit(f"STRICT I/O ABORT: parsed only {len(res)} s-wave resonances.")

    csv_path = os.path.join(OUT_DIR, "Er166_swave_half_plus.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["isotope", "energy_eV", "J", "parity", "L"])
        for er, jv, par, lv in res:
            w.writerow(["166Er", f"{er:.6f}", f"{jv:.1f}", par, lv])

    csv_sha = hashlib.sha256(open(csv_path, "rb").read()).hexdigest()
    raw_sha = hashlib.sha256(open(raw_path, "rb").read()).hexdigest()
    prov = {
        "control": "Anchor 1 — Nuclear GOE Positive Control",
        "isotope": "166Er (compound 167Er, pure s-wave L=0, J^pi=1/2+)",
        "source": used_name,
        "url": used_url,
        "fetched_utc": datetime.now(timezone.utc).isoformat(),
        "n_levels": len(res),
        "energy_min_eV": res[0][0],
        "energy_max_eV": res[-1][0],
        "raw_endf_sha256": raw_sha,
        "csv_sha256": csv_sha,
    }
    with open(os.path.join(OUT_DIR, "PROVENANCE.json"), "w", encoding="utf-8") as f:
        json.dump(prov, f, indent=2)
    print(f"[OK] {len(res)} pure 1/2+ s-wave resonances ({res[0][0]:.2f}..{res[-1][0]:.1f} eV) -> {csv_path}")
    print(f"     csv_sha256 = {csv_sha[:16]}")


if __name__ == "__main__":
    main()