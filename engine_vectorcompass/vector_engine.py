# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""Directional Vector Engine (Part I) — orchestration.

Config-driven: axes from the compass config, null parameters and lock thresholds from
configs/compass/nulls.json. A direction-channel lattice lock requires the real alignment A to
clear BOTH the isotropic null (structure at all) AND the rotation null (structure specific to the
lattice frame) AND the orientation tensor to show MULTI-AXIS structure (a single dipole that
happens to sit on an axis is not a lattice). The scramble spine joins with the magnitude channel
(the full vector lock)."""
import numpy as np
from axes import build_axes
import stats, nulls

def score(dirs, compass_cfg, nulls_cfg, seed=0):
    dirs = stats.unit(np.asarray(dirs, float))
    axes, axname = build_axes(compass_cfg)
    rng = np.random.default_rng(seed)
    z_lock = nulls_cfg.require("lock_rule.z_lock")
    tau1_max = nulls_cfg.require("lock_rule.multi_axis_tau1_max")

    A = stats.lattice_alignment(dirs, axes)
    R = stats.mean_resultant(dirs)
    eig = stats.orientation_tensor_eigs(dirs)

    A_iso, iso_samples = nulls.isotropic_null(dirs, axes, nulls_cfg.require("isotropic.n_draws"), rng)
    rot_samples = nulls.rotation_null(dirs, axes, nulls_cfg.require("rotation.n_frames"), rng)
    z_iso = nulls.z_against(A, iso_samples)
    z_rot = nulls.z_against(A, rot_samples)

    clears_iso = z_iso >= z_lock
    clears_rot = z_rot >= z_lock
    multi_axis = float(eig[0]) <= tau1_max
    return {
        "axis_set": axname, "A": round(A, 4), "A_iso": round(A_iso, 4),
        "excess": round(A - A_iso, 4), "mean_resultant": round(R, 4),
        "tau1": round(float(eig[0]), 4),
        "z_isotropic": round(z_iso, 2), "z_rotation": round(z_rot, 2),
        "clears_isotropic": bool(clears_iso), "clears_rotation": bool(clears_rot),
        "multi_axis": bool(multi_axis),
        "direction_lock": bool(clears_iso and clears_rot and multi_axis),
    }

def run(*_a, **_k):
    raise NotImplementedError("use score(dirs, compass_cfg, nulls_cfg); real-data wiring next.")
