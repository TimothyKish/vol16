# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""Build the lattice axis sets FROM the config generator rule — never a hardcoded list.
S2: the 12 cuboctahedral directions (3D shadow of the 24-cell).
S3: the 24 binary-tetrahedral unit quaternions (the 24-cell's own vertices)."""
import itertools, numpy as np

def _cuboctahedron_12():
    """Permutations of (+-1,+-1,0), normalized. 12 unit vectors on S2."""
    axes = []
    for zero_pos in range(3):
        for s0, s1 in itertools.product((+1, -1), repeat=2):
            v = [0.0, 0.0, 0.0]
            nz = [i for i in range(3) if i != zero_pos]
            v[nz[0]], v[nz[1]] = float(s0), float(s1)
            axes.append(v)
    a = np.array(axes) / np.sqrt(2.0)
    return a

def _binary_tetrahedral_24():
    """{+-1,+-i,+-j,+-k} (8) U (1/2)(+-1+-i+-j+-k) (16). 24 unit quaternions on S3."""
    axes = []
    for i in range(4):
        for s in (+1.0, -1.0):
            v = [0.0, 0.0, 0.0, 0.0]; v[i] = s; axes.append(v)
    for signs in itertools.product((+1.0, -1.0), repeat=4):
        axes.append([0.5 * s for s in signs])
    return np.array(axes)

_BUILDERS = {"cuboctahedron_12": _cuboctahedron_12,
             "binary_tetrahedral_24": _binary_tetrahedral_24}

def build_axes(cfg):
    """cfg = a loaded compass Config. Returns (axes[N,d], name). Asserts the config's declared count."""
    name = cfg.require("axis_set.name")
    count = cfg.require("axis_set.count")
    if name not in _BUILDERS:
        raise ValueError(f"no builder for axis set '{name}'")
    axes = _BUILDERS[name]()
    if axes.shape[0] != count:
        raise ValueError(f"{name}: built {axes.shape[0]} axes, config declares {count}")
    # unit-normalize defensively
    axes = axes / np.linalg.norm(axes, axis=1, keepdims=True)
    return axes, name
