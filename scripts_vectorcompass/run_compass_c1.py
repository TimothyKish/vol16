#!/usr/bin/env python3
"""
vol15/scripts_vectorcompass/run_compass_c1.py (v9 — Locked 3-Paper Primary arXiv Build, Seal & Run)

Locked against the discovered LaTeX schemas from the three primary arXiv e-print bundles:
  1. Noutsos et al. (2012), MNRAS 423, 2736 (arXiv:1205.2305) -> paper.tex::table_1 & table_2
  2. Johnston et al. (2007), MNRAS 381, 1625 (arXiv:0708.4251) -> table3.tex & table1.tex
  3. Johnston et al. (2005), MNRAS 364, 1397 (arXiv:astro-ph/0510260) -> table2.tex & table1.tex

Preserves measurement errors, deduplicates by PSRJ (preferring the latest Noutsos+12
compilation where overlapping), seals with SHA-256, verifies with verify.py, and executes
the Vector Compass Rayleigh axial test.
"""
import os
import sys
import io
import re
import gzip
import tarfile
import json
import argparse
import warnings
from datetime import datetime, timezone
import requests
import numpy as np
import pandas as pd

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT_DIR, "tools"))
sys.path.insert(0, os.path.join(ROOT_DIR, "engines", "compass"))

from seal import seal_lake                            # noqa: E402
from verify import verify                              # noqa: E402
from axial_alignment import test_with_measured_null    # noqa: E402

LAKE_NAME = "C1_Pulsar_Spin_Velocity"
RAW_DIR = os.path.join(ROOT_DIR, "lakes", "raw", LAKE_NAME)
SEALED_DIR = os.path.join(ROOT_DIR, "lakes", "sealed", LAKE_NAME)
CONFIG_PATH = os.path.join(ROOT_DIR, "configs", "compass", "c1_pulsar.json")
DISCOVERY_PATH = os.path.join(ROOT_DIR, "configs", "compass", "c1_discovery.json")
RECEIPT_PATH = os.path.join(ROOT_DIR, "runs", "c1_pulsar_control_receipt.json")

ARXIV_SOURCES = {
    "Johnston2005_0510260": "https://arxiv.org/e-print/astro-ph/0510260",
    "Johnston2007_0708.4251": "https://arxiv.org/e-print/0708.4251",
    "Noutsos2012_1205.2305": "https://arxiv.org/e-print/1205.2305",
}


def fetch_arxiv_tex_sources():
    os.makedirs(RAW_DIR, exist_ok=True)
    session = requests.Session()
    session.headers.update({"User-Agent": "KishLattice-Vol15-ArXivPrimaryIngest/1.0"})

    tex_corpus = {}
    for label, url in ARXIV_SOURCES.items():
        raw_bundle_path = os.path.join(RAW_DIR, f"{label}_eprint_raw.bin")
        if os.path.isfile(raw_bundle_path) and os.path.getsize(raw_bundle_path) > 1000:
            with open(raw_bundle_path, "rb") as f:
                payload = f.read()
            print(f"[ARXIV INGEST] Using cached raw e-print bundle ({len(payload)} bytes): {raw_bundle_path}")
        else:
            print(f"[ARXIV INGEST] Fetching primary e-print source: {url} ...")
            r = session.get(url, timeout=60)
            r.raise_for_status()
            payload = r.content
            with open(raw_bundle_path, "wb") as f:
                f.write(payload)
            print(f"               -> Saved untouched payload ({len(payload)} bytes) to {raw_bundle_path}")

        tex_chunks = []
        try:
            with tarfile.open(fileobj=io.BytesIO(payload), mode="r:*") as tf:
                for member in tf.getmembers():
                    if member.isfile() and member.name.lower().endswith((".tex", ".tab", ".txt")):
                        fobj = tf.extractfile(member)
                        if fobj:
                            content = fobj.read().decode("latin-1", errors="replace")
                            tex_chunks.append((member.name, content))
                            out_tex = os.path.join(RAW_DIR, f"{label}_{os.path.basename(member.name)}")
                            with open(out_tex, "w", encoding="utf-8") as out_f:
                                out_f.write(content)
        except tarfile.ReadError:
            try:
                content = gzip.decompress(payload).decode("latin-1", errors="replace")
            except Exception:
                content = payload.decode("latin-1", errors="replace")
            tex_chunks.append((f"{label}.tex", content))
            out_tex = os.path.join(RAW_DIR, f"{label}.tex")
            with open(out_tex, "w", encoding="utf-8") as out_f:
                out_f.write(content)

        if not tex_chunks:
            raise SystemExit(f"STRICT I/O ABORT: No .tex files found inside arXiv bundle {label}")
        tex_corpus[label] = tex_chunks

    return tex_corpus


def extract_latex_tables(tex_corpus):
    discovered_tables = []
    tab_pattern = re.compile(r"\\begin\{tabular\*?\}.*?\\end\{tabular\*?\}", re.DOTALL)

    for label, files in tex_corpus.items():
        for fname, text in files:
            matches = tab_pattern.findall(text)
            for idx, block in enumerate(matches):
                lines = [
                    ln.strip() for ln in block.splitlines()
                    if ln.strip() and not ln.strip().startswith("%")
                ]
                rows = []
                for ln in lines:
                    if "\\begin{tabular" in ln or "\\end{tabular" in ln or ln in ("\\hline", "\\hline\\hline"):
                        continue
                    row_part = ln.split("\\\\")[0]
                    if "&" in row_part:
                        cells = [c.strip() for c in row_part.split("&")]
                        rows.append(cells)
                if rows:
                    discovered_tables.append({
                        "table_id": f"{label}::{fname}::table_{idx+1}",
                        "source_label": label,
                        "file": fname,
                        "n_rows": len(rows),
                        "n_cols": max(len(r) for r in rows),
                        "rows": rows,
                    })
    return discovered_tables


def parse_latex_val_and_err(cell_str):
    """
    Parses astrophysical LaTeX notation with parenthetical last-digit uncertainty:
      '294(3)'      -> (294.0, 3.0)
      '$-$81.7(1)'  -> (-81.7, 0.1)
      '301.0(1)'    -> (301.0, 0.1)
      '12.0(12)'    -> (12.0, 1.2)
    Returns (np.nan, np.nan) if missing or non-numeric.
    """
    if not cell_str or "\\multicolumn" in cell_str:
        return np.nan, np.nan
    s = cell_str.replace("$-$", "-").replace("$-$ ", "-")
    s = re.sub(r"\\hspace\{[^}]*\}", "", s)
    s = re.sub(r"\$\^\{\\rm[^}]*\}\$", "", s)
    s = re.sub(r"\^\{\\rm[^}]*\}", "", s)
    s = s.replace("$", "").replace("\\", "").replace("{", "").replace("}", "").strip()
    if not s or s in ("-", "--", "---", "...") or "prev" in s.lower():
        return np.nan, np.nan

    m = re.match(r"^([+-]?\d+(?:\.(\d+))?)(?:\((\d+)\))?", s)
    if not m:
        return np.nan, np.nan
    val_str, dec_str, err_digits = m.group(1), m.group(2), m.group(3)
    try:
        val = float(val_str)
    except ValueError:
        return np.nan, np.nan

    if err_digits is not None:
        n_dec = len(dec_str) if dec_str else 0
        err = float(err_digits) * (10.0 ** (-n_dec))
    else:
        err = np.nan
    return val, err


def parse_psr_jname(cell_str):
    if not cell_str or "\\multicolumn" in cell_str:
        return ""
    s = cell_str.replace("$-$", "-").replace("$-$ ", "-")
    s = s.replace("$", "").replace("{", "").replace("}", "").strip()
    m = re.search(r"([JB]\d{4}[+-]\d{2,4}[A-Z]?)", s)
    return m.group(1) if m else ""


def write_locked_config():
    cfg = {
        "lake": LAKE_NAME,
        "geometry_scope": "2-D on-sky projected axial test (NOT 3-D S^2 sphere)",
        "sources": [
            "arXiv:1205.2305 (Noutsos et al. 2012, MNRAS 423, 2736) paper.tex::table_1 & table_2",
            "arXiv:0708.4251 (Johnston et al. 2007, MNRAS 381, 1625) table3.tex & table1.tex",
            "arXiv:astro-ph/0510260 (Johnston et al. 2005, MNRAS 364, 1397) table2.tex & table1.tex",
        ],
        "ingest_note": (
            "Incident amendment 2026-11-14: CDS/VizieR down; ingested directly from "
            "author-submitted LaTeX source tarballs on arXiv.org across all 3 series papers."
        ),
        "schema_fields": [
            "PSRJ", "PA_vel_deg", "PA_vel_err_deg",
            "PA_spin_deg", "PA_spin_err_deg", "source_table"
        ],
        "completeness_policy": {"strict_non_null": ["PSRJ", "PA_vel_deg", "PA_spin_deg"]},
        "cuts": [
            "PA_vel_deg IS NOT NULL",
            "PA_spin_deg IS NOT NULL",
            "Deduplicated by PSRJ (priority: Noutsos2012 -> Johnston2007 -> Johnston2005)"
        ],
        "derived_columns": {
            "dtheta_deg": "(PA_vel_deg - PA_spin_deg) mod 180",
            "psi_opm_folded_deg": "min(dtheta_deg mod 90, 90 - (dtheta_deg mod 90))",
            "axial_double_angle_rad": "2 * deg2rad(PA_vel_deg - PA_spin_deg)",
        },
        "statistic": "Rayleigh on doubled angles S_2 = |(1/n) sum exp(2i * dtheta)| (plus OPM-quadrupled S_4 diagnostic)",
        "null_baseline": "Measured isotropic uniform on [0, pi) (200,000 MC draws, seed=0)",
        "unit_of_independence": "per-pulsar (deduplicated by PSRJ)",
        "power_table_5pct_bar": {
            "n=20":  {"S_crit": 0.385, "f=0.3": 0.30, "f=0.5": 0.71, "f=0.65": 0.93},
            "n=30":  {"S_crit": 0.315, "f=0.3": 0.43, "f=0.5": 0.88, "f=0.65": 0.99},
            "n=50":  {"S_crit": 0.243, "f=0.3": 0.65, "f=0.5": 0.98, "f=0.65": 1.00},
            "n=100": {"S_crit": 0.174, "f=0.3": 0.92, "f=0.5": 1.00, "f=0.65": 1.00},
        },
        "latex_table_map": [
            {
                "name": "Noutsos2012_table1",
                "table_id": "Noutsos2012_1205.2305::paper.tex::table_1",
                "psr_col_idx": 0, "pa_vel_col_idx": 2, "pa_spin_col_idx": 4
            },
            {
                "name": "Noutsos2012_table2",
                "table_id": "Noutsos2012_1205.2305::paper.tex::table_2",
                "psr_col_idx": 0, "pa_vel_col_idx": 2, "pa_spin_col_idx": 4
            },
            {
                "name": "Johnston2007_table3",
                "table_id": "Johnston2007_0708.4251::table3.tex::table_1",
                "psr_col_idx": 0, "pa_vel_col_idx": 4, "pa_spin_col_idx": 5
            },
            {
                "name": "Johnston2007_table1",
                "table_id": "Johnston2007_0708.4251::table1.tex::table_1",
                "psr_col_idx": 0, "pa_vel_col_idx": 7, "pa_spin_col_idx": 10
            },
            {
                "name": "Johnston2005_table2",
                "table_id": "Johnston2005_0510260::table2.tex::table_1",
                "psr_col_idx": 0, "pa_vel_col_idx": 2, "pa_spin_col_idx": 3
            },
            {
                "name": "Johnston2005_table1",
                "table_id": "Johnston2005_0510260::table1.tex::table_1",
                "psr_col_idx": 0, "pa_vel_col_idx": 7, "pa_spin_col_idx": 11
            },
        ],
    }
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    return cfg


def extract_records_from_latex(tables, cfg):
    table_lookup = {t["table_id"]: t for t in tables}
    records = []

    for spec in cfg["latex_table_map"]:
        tid = spec["table_id"]
        if tid not in table_lookup:
            raise SystemExit(f"STRICT I/O ABORT: Expected table_id '{tid}' missing from arXiv bundles.")
        t = table_lookup[tid]
        p_idx = spec["psr_col_idx"]
        v_idx = spec["pa_vel_col_idx"]
        s_idx = spec["pa_spin_col_idx"]

        for r in t["rows"]:
            if len(r) <= max(p_idx, v_idx, s_idx):
                continue
            psr = parse_psr_jname(r[p_idx])
            if not psr:
                continue
            pa_v, pa_v_err = parse_latex_val_and_err(r[v_idx])
            pa_s, pa_s_err = parse_latex_val_and_err(r[s_idx])
            records.append({
                "PSRJ": psr,
                "PA_vel_deg": pa_v,
                "PA_vel_err_deg": pa_v_err,
                "PA_spin_deg": pa_s,
                "PA_spin_err_deg": pa_s_err,
                "source_table": spec["name"],
            })

    return pd.DataFrame(records)


def build_and_seal_c1():
    cfg = write_locked_config()
    tex_corpus = fetch_arxiv_tex_sources()
    tables = extract_latex_tables(tex_corpus)

    raw_df = extract_records_from_latex(tables, cfg)
    raw_csv_path = os.path.join(RAW_DIR, "extracted_latex_candidates_raw.csv")
    raw_df.to_csv(raw_csv_path, index=False)
    rows_raw = len(raw_df)

    valid_mask = raw_df["PA_vel_deg"].notna() & raw_df["PA_spin_deg"].notna() & (raw_df["PSRJ"].str.len() > 2)
    clean_df = raw_df[valid_mask].copy()
    rows_after_null_cut = len(clean_df)

    clean_df = clean_df.drop_duplicates(subset=["PSRJ"], keep="first").sort_values("PSRJ").reset_index(drop=True)
    rows_final = len(clean_df)

    if rows_final == 0:
        raise SystemExit("STRICT I/O ABORT: Zero valid pulsar rows survived cuts.")

    clean_df["PA_vel_deg"] = clean_df["PA_vel_deg"] % 360.0
    clean_df["PA_spin_deg"] = clean_df["PA_spin_deg"] % 360.0
    vel_rad = np.deg2rad(clean_df["PA_vel_deg"].values)
    clean_df["ux_sky"] = np.sin(vel_rad)
    clean_df["uy_sky"] = np.cos(vel_rad)

    diff_180 = (clean_df["PA_vel_deg"] - clean_df["PA_spin_deg"]) % 180.0
    clean_df["dtheta_deg"] = diff_180
    diff_90 = diff_180 % 90.0
    clean_df["psi_opm_folded_deg"] = np.minimum(diff_90, 90.0 - diff_90)

    os.makedirs(SEALED_DIR, exist_ok=True)
    clean_df.to_csv(os.path.join(SEALED_DIR, "C1_lake.csv"), index=False)

    by_source = clean_df["source_table"].value_counts().to_dict()
    prov = {
        "lake": LAKE_NAME,
        "geometry_scope": cfg["geometry_scope"],
        "sources": cfg["sources"],
        "arxiv_urls": ARXIV_SOURCES,
        "latex_table_map": cfg["latex_table_map"],
        "pulled_utc": datetime.now(timezone.utc).isoformat(),
        "rows_raw_candidates": int(rows_raw),
        "rows_after_null_cuts": int(rows_after_null_cut),
        "rows_dropped_incomplete": int(rows_raw - rows_after_null_cut),
        "rows_deduplicated_final": int(rows_final),
        "rows_by_primary_table": {k: int(v) for k, v in by_source.items()},
        "cuts_applied": cfg["cuts"],
        "unit_of_independence": cfg["unit_of_independence"],
        "required_fields": cfg["completeness_policy"]["strict_non_null"],
        "derived_columns": cfg["derived_columns"],
        "sha256_manifest": "MANIFEST.sha256.json",
    }
    with open(os.path.join(SEALED_DIR, "PROVENANCE.json"), "w", encoding="utf-8") as f:
        json.dump(prov, f, indent=2)

    print(f"\n[LAKE] Built C1 lake with n={rows_final} unique pulsars across the 3 primary arXiv papers:")
    for k, v in by_source.items():
        print(f"       - {k}: {v} pulsars")

    print("\n[SEAL] Sealing C1 lake with SHA-256 ...")
    root = seal_lake(LAKE_NAME, root=ROOT_DIR)
    print("\n[VERIFY] Running verify.py prior to engine execution ...")
    if verify(LAKE_NAME, root=ROOT_DIR, expect=root) != 0:
        raise SystemExit("VERIFY ABORT: lake failed cryptographic verification.")

    return clean_df, root, prov


def run_c1_compass_engine(clean_df, root, prov):
    print("\n[ENGINE] Running Vector Compass Axial Alignment (C1 Positive Control) ...")
    # 1. Shipped 2-fold axial test (period 180 deg: exp(2i * dtheta))
    res_2fold = test_with_measured_null(
        pa_spin_deg=clean_df["PA_spin_deg"].values,
        pmra=clean_df["ux_sky"].values,
        pmdec=clean_df["uy_sky"].values,
        n_draws=200_000,
        seed=0,
    )

    # 2. OPM-invariant 4-fold axial diagnostic (period 90 deg: exp(4i * dtheta), where 0 and 90 deg OPM align)
    dtheta_rad = np.deg2rad(clean_df["dtheta_deg"].values)
    n = len(dtheta_rad)
    S_4fold = float(np.abs(np.mean(np.exp(4j * dtheta_rad))))
    rng = np.random.default_rng(0)
    null_4 = np.abs(np.mean(np.exp(4j * rng.uniform(0, np.pi, size=(200_000, n))), axis=1))
    p_emp_4fold = float((null_4 >= S_4fold).mean())

    passed_2fold = bool(res_2fold["p_empirical"] < 0.05)
    passed_4fold = bool(p_emp_4fold < 0.05)

    receipt = {
        "run_id": "C1_PULSAR_POSITIVE_CONTROL",
        "executed_utc": datetime.now(timezone.utc).isoformat(),
        "lake": LAKE_NAME,
        "lake_root_digest_sha256": root,
        "n_pulsars": int(n),
        "rayleigh_2fold_axial_180deg": {
            "S": round(res_2fold["S"], 6),
            "p_analytic": round(res_2fold["p_analytic"], 6),
            "p_empirical_200k_mc": round(res_2fold["p_empirical"], 6),
            "null_S_95_threshold": round(res_2fold["null_S_95"], 6),
            "null_S_99_threshold": round(res_2fold["null_S_99"], 6),
            "passed_5pct": passed_2fold,
        },
        "rayleigh_4fold_opm_90deg": {
            "S_4": round(S_4fold, 6),
            "p_empirical_200k_mc": round(p_emp_4fold, 6),
            "null_S4_95_threshold": round(float(np.quantile(null_4, 0.95)), 6),
            "null_S4_99_threshold": round(float(np.quantile(null_4, 0.99)), 6),
            "passed_5pct": passed_4fold,
            "note": "Accounts for 90-deg Orthogonal Polarization Modes (OPM) in pulsar radio emission",
        },
    }
    os.makedirs(os.path.dirname(RECEIPT_PATH), exist_ok=True)
    with open(RECEIPT_PATH, "w", encoding="utf-8") as f:
        json.dump(receipt, f, indent=2)

    print("=" * 72)
    print(f"C1 POSITIVE CONTROL RECEIPT ({LAKE_NAME})")
    print("=" * 72)
    print(f"  Unique Pulsars (n)            : {n}")
    print(f"  [1] 2-Fold Axial (180° mod) S : {res_2fold['S']:.4f}  (95% bar: {res_2fold['null_S_95']:.4f}) -> p = {res_2fold['p_empirical']:.5f}")
    print(f"  [2] 4-Fold OPM   ( 90° mod) S4: {S_4fold:.4f}  (95% bar: {np.quantile(null_4, 0.95):.4f}) -> p = {p_emp_4fold:.5f}")
    print(f"  Root Digest (SHA-256)         : {root}")
    print("=" * 72)


def main():
    warnings.filterwarnings("ignore")
    df, root, prov = build_and_seal_c1()
    run_c1_compass_engine(df, root, prov)


if __name__ == "__main__":
    main()