# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""The compass nulls. isotropic = is the sky non-random at all (FOOLABLE by a footprint).
rotation = is the alignment specific to the LATTICE frame, not just any frame.
(scramble, the magnitude<->direction coupling spine, enters with the vector lock; the
direction-only calibration here exercises isotropic + rotation.)"""
import numpy as np
from stats import lattice_alignment

def _rand_unit(n, d, rng):
    g = rng.standard_normal((n, d))
    return g / np.linalg.norm(g, axis=1, keepdims=True)

def _rand_rotation(d, rng):
    q, r = np.linalg.qr(rng.standard_normal((d, d)))
    q = q @ np.diag(np.sign(np.diag(r)))          # fix signs -> Haar O(d)
    if np.linalg.det(q) < 0:                        # force SO(d)
        q[:, 0] = -q[:, 0]
    return q

def isotropic_null(dirs, axes, n_draws, rng):
    """Distribution of A for isotropic directions matched in n. Returns (A_iso_mean, samples)."""
    n, d = dirs.shape
    samples = np.array([lattice_alignment(_rand_unit(n, d, rng), axes) for _ in range(n_draws)])
    return float(samples.mean()), samples

def rotation_null(dirs, axes, n_frames, rng):
    """Distribution of A when the AXES are randomly reoriented. Data fixed. Returns samples."""
    return np.array([lattice_alignment(dirs, axes @ _rand_rotation(axes.shape[1], rng).T)
                     for _ in range(n_frames)])

def z_against(value, samples):
    s = samples.std()
    return float((value - samples.mean()) / s) if s > 0 else float("inf")
