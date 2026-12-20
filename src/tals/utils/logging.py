"""JSON logging helpers for exact fractions and NumPy scalar values."""
import json
from fractions import Fraction
from pathlib import Path
import numpy as np


def json_default(obj):
    if isinstance(obj, Fraction):
        return str(obj)

    if isinstance(obj, np.generic):
        return obj.item()

    if isinstance(obj, Path):
        return str(obj)

    raise TypeError(f"Cannot serialize {type(obj)}")


def write_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, default=json_default, indent=2, allow_nan=False) + "\n", encoding="utf-8")
