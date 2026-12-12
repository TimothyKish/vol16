# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""Directional statistics for the compass. Headless/axial by default (|dot|), so +v and -v are
the same datum. The headline is the lattice-alignment A, always reported against the null, never raw."""
import numpy as np

def unit(v):
    return v / np.linalg.norm(v, axis=1, keepdims=True)

def mean_resultant(dirs):
    """R in [0,1]; 0 isotropic, 1 fully aligned. (Dipole sensitive; vanishes for axial data.)"""
    return float(np.linalg.norm(dirs.mean(axis=0)))

def orientation_tensor_eigs(dirs):
    """Eigenvalues tau1>=tau2>=tau3 of T = mean(v v^T). Isotropy => all 1/d."""
    d = dirs.shape[1]
    T = (dirs[:, :, None] * dirs[:, None, :]).mean(axis=0)
    w = np.linalg.eigvalsh(T)
    return np.sort(w)[::-1]

def lattice_alignment(dirs, axes):
    """A = mean_j max_k |vhat_j . n_k|, in [0,1]. The sharp, lattice-specific statistic."""
    dots = np.abs(dirs @ axes.T)          # [n, K]
    return float(dots.max(axis=1).mean())
