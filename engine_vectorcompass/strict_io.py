# ==============================================================================
# COPYRIGHT: (c) 2026 KishLattice 16/pi Initiative LLC. FOUNDER: Timothy John Kish
# Open for scientific testing / peer review. Cite "KishLattice 16/pi Initiative".
# ==============================================================================

"""Strict I/O. Carried lesson (Vol 14, s2 rebuild): a lake built to a weaker spec than filed is
not the lake that was pre-registered. Required fields must be present AND valid, or abort.
A null is treated exactly like a missing value."""
import csv

class LakeError(RuntimeError):
    pass

def load_lake(path, required_fields):
    """Load a CSV lake, asserting every required field is present and non-null on every row.
    Returns a list of dict rows. Aborts on the first violation — no silent drop, no default."""
    rows = []
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames or []
        missing = [c for c in required_fields if c not in header]
        if missing:
            raise LakeError(f"{path}: required columns absent from header: {missing}")
        for i, row in enumerate(reader):
            for c in required_fields:
                v = row.get(c, "")
                if v is None or str(v).strip() == "" or str(v).strip().lower() == "null":
                    raise LakeError(f"{path}: row {i}: required field '{c}' is null/missing — abort")
            rows.append(row)
    if not rows:
        raise LakeError(f"{path}: lake is empty after strict load")
    return rows
