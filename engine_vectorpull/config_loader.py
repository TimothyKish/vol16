# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""Config loader. Carried lesson: configs do the work. Code asks for a key and ABORTS if it is
missing — never a silent default. The loaded config is hashed so a run receipt is reproducible."""
import copy
import hashlib
import json
import math
import os


class ConfigError(RuntimeError):
    pass


class Config:
    def __init__(self, data, source):
        self._d = data
        self.source = source

    @classmethod
    def load(cls, path):
        with open(path, encoding="utf-8") as f:
            return cls(json.load(f), path)

    def require(self, dotted):
        """Fetch a nested key like 'lock_test.tolerance'. Abort if absent — no default, ever."""
        node = self._d
        for part in dotted.split("."):
            if not isinstance(node, dict) or part not in node:
                raise ConfigError(f"missing required key '{dotted}' in {self.source}")
            node = node[part]
        return node

    def hash(self):
        blob = json.dumps(self._d, sort_keys=True).encode("utf-8")
        return hashlib.sha256(blob).hexdigest()



def _deep_merge(base, override):
    out = copy.deepcopy(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def load_gates_for(run_cfg_path):
    """Load universal gates.json merged with run_cfg['gates_config'] (if declared).

    Returns a Config instance so callers get strict .require() and .hash() with zero
    silent defaults and without ever overwriting the shared gates.json file.
    """
    cfg_dir = os.path.dirname(os.path.abspath(run_cfg_path))
    run_cfg = Config.load(run_cfg_path)
    base_path = os.path.join(cfg_dir, "gates.json")
    if not os.path.isfile(base_path):
        raise ConfigError(f"missing universal gates file: {base_path}")

    with open(base_path, encoding="utf-8") as f:
        merged = json.load(f)
    source = base_path

    rel_gates = run_cfg._d.get("gates_config")
    if rel_gates:
        lake_gates_path = os.path.join(cfg_dir, rel_gates)
        if not os.path.isfile(lake_gates_path):
            raise ConfigError(f"declared gates_config missing: {lake_gates_path}")
        with open(lake_gates_path, encoding="utf-8") as f:
            merged = _deep_merge(merged, json.load(f))
        source = f"{base_path} + {lake_gates_path}"

    return Config(merged, source)


def resolve_k_geo(registers_cfg):
    """Recompute k_geo from its formula and assert agreement with the stored value.
    No constant is trusted on faith; the engine recomputes it."""
    val = registers_cfg.require("k_geo.value")
    recomputed = 16.0 / math.pi
    if abs(recomputed - val) > 1e-9:
        raise ConfigError(f"k_geo mismatch: stored {val}, formula 16/pi = {recomputed}")
    return recomputed