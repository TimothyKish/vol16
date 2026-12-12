# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================
"""Weights Ledger & SHA-256 Freeze Proof (Vol 16 Ch. 3).

Writes the model's native serialised state twice (pre-freeze and post-freeze),
verifies H_pre == H_post (throwing out the run if any dial moved between
settling and scoring), and dumps shared-bin residual before/after histograms
plus scramble-null bands so any third party can audit both the data and the
model without trusting prose.
"""
import hashlib
import json
import os
from datetime import datetime, timezone

import numpy as np


class FreezeProofError(RuntimeError):
    """Raised when H_pre != H_post — the run is cryptographically VOID."""


def canonical_json_bytes(obj) -> bytes:
    """Deterministic UTF-8 JSON encoding for reproducible SHA-256 hashing."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def sha256_bytes(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def histogram_dump(values, bin_edges=None, n_bins=30):
    """Return a JSON-serializable histogram + summary stats for a 1D residual array."""
    arr = np.asarray(values, dtype=float)
    arr = arr[np.isfinite(arr)]
    if arr.size == 0:
        raise ValueError("histogram_dump received empty/non-finite array")

    if bin_edges is None:
        lo, hi = float(np.min(arr)), float(np.max(arr))
        if hi <= lo:
            lo, hi = lo - 1e-6, hi + 1e-6
        edges = np.linspace(lo, hi, int(n_bins) + 1)
    else:
        edges = np.asarray(bin_edges, dtype=float)

    counts, edges = np.histogram(arr, bins=edges)
    return {
        "n": int(arr.size),
        "mean": round(float(np.mean(arr)), 6),
        "std": round(float(np.std(arr)), 6),
        "rms": round(float(np.sqrt(np.mean(arr ** 2))), 6),
        "quantiles": {
            "p05": round(float(np.quantile(arr, 0.05)), 6),
            "p25": round(float(np.quantile(arr, 0.25)), 6),
            "p50": round(float(np.quantile(arr, 0.50)), 6),
            "p75": round(float(np.quantile(arr, 0.75)), 6),
            "p95": round(float(np.quantile(arr, 0.95)), 6),
        },
        "bin_edges": [round(float(x), 6) for x in edges],
        "counts": [int(c) for c in counts],
    }


def residual_before_after_histograms(resid_before, resid_after, null_band=None, n_bins=30):
    """Compute before/after residual histograms on IDENTICAL bin edges for clean overlay."""
    b = np.asarray(resid_before, dtype=float)
    a = np.asarray(resid_after, dtype=float)
    combined = np.concatenate([b[np.isfinite(b)], a[np.isfinite(a)]])
    lo, hi = float(np.min(combined)), float(np.max(combined))
    if hi <= lo:
        lo, hi = lo - 1e-6, hi + 1e-6
    shared_edges = np.linspace(lo, hi, int(n_bins) + 1)

    out = {
        "n_bins": int(n_bins),
        "before": histogram_dump(b, bin_edges=shared_edges),
        "after": histogram_dump(a, bin_edges=shared_edges),
        "delta": histogram_dump(b - a, n_bins=n_bins),
    }
    if null_band is not None:
        out["scramble_null_band"] = null_band
    return out


class WeightsLedger:
    """Manages pre-freeze dump, post-freeze verification, and ledger JSON emission."""

    def __init__(self, out_dir: str, run_id: str):
        self.out_dir = out_dir
        self.run_id = run_id
        os.makedirs(self.out_dir, exist_ok=True)
        self.h_pre = None
        self.h_post = None
        self.pre_path = os.path.join(self.out_dir, f"{run_id}.pre_freeze.state.json")
        self.post_path = os.path.join(self.out_dir, f"{run_id}.post_freeze.state.json")
        self.ledger_path = os.path.join(self.out_dir, f"{run_id}.weights_ledger.json")
        self._histograms = None

    def record_pre_freeze(self, state_dict: dict) -> str:
        """Serialize model state immediately after training and stamp H_pre."""
        blob = canonical_json_bytes(state_dict)
        self.h_pre = sha256_bytes(blob)
        with open(self.pre_path, "wb") as f:
            f.write(blob)
        return self.h_pre

    def verify_post_freeze(self, state_dict: dict) -> str:
        """Serialize model state after held-out scoring and assert H_post == H_pre."""
        if self.h_pre is None:
            raise FreezeProofError("verify_post_freeze called before record_pre_freeze")
        blob = canonical_json_bytes(state_dict)
        self.h_post = sha256_bytes(blob)
        with open(self.post_path, "wb") as f:
            f.write(blob)
        if self.h_post != self.h_pre:
            raise FreezeProofError(
                f"FREEZE_PROOF_VIOLATION: H_pre ({self.h_pre[:16]}) != "
                f"H_post ({self.h_post[:16]}) — model state mutated after freeze; run is VOID."
            )
        return self.h_post

    def attach_residual_histograms(self, resid_before, resid_after, null_band=None, n_bins=30):
        self._histograms = residual_before_after_histograms(
            resid_before, resid_after, null_band=null_band, n_bins=n_bins
        )
        return self._histograms

    def write_ledger(self, metadata: dict) -> str:
        """Emit the combined weights-and-deltas ledger JSON."""
        if self.h_pre is None or self.h_post is None:
            raise FreezeProofError("cannot write ledger before both pre- and post-freeze hashes exist")
        doc = {
            "run_id": self.run_id,
            "written_utc": datetime.now(timezone.utc).isoformat(),
            "freeze_proof": {
                "H_pre_sha256": self.h_pre,
                "H_post_sha256": self.h_post,
                "verified_identical": bool(self.h_pre == self.h_post),
                "pre_freeze_state_file": os.path.basename(self.pre_path),
                "post_freeze_state_file": os.path.basename(self.post_path),
            },
            "metadata": metadata,
            "residual_histograms": self._histograms,
        }
        with open(self.ledger_path, "w", encoding="utf-8") as f:
            json.dump(doc, f, indent=2)
        return self.ledger_path