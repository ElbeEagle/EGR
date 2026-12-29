"""Registry of implemented transformation patterns (ids follow model/conic_model_ids.json)."""
from __future__ import annotations

import json
from pathlib import Path

from . import (tp_chord, tp_circle, tp_collinear, tp_focal, tp_intersection, tp_latus, tp_lines, tp_metric,
               tp_parameters, tp_point_difference, tp_standard, tp_tangent, tp_triangle)

_MODULES = (tp_standard, tp_parameters, tp_lines, tp_focal, tp_metric, tp_intersection, tp_chord,
            tp_point_difference, tp_collinear, tp_triangle, tp_circle, tp_tangent, tp_latus)

PATTERNS = {}
for _m in _MODULES:
    for _p in _m.PATTERNS:
        if _p.id in PATTERNS:
            raise RuntimeError(f"duplicate TP {_p.id}")
        PATTERNS[_p.id] = _p

_IDS = json.loads((Path(__file__).resolve().parents[3] / "model" / "conic_model_ids.json").read_text())
NAMES = {v: k for k, v in _IDS.items()}

for _pid, _p in PATTERNS.items():
    if NAMES.get(_pid) != _p.name:
        raise RuntimeError(f"TP {_pid} name {_p.name} != {NAMES.get(_pid)}")


def get(pid):
    return PATTERNS.get(pid)


def implemented():
    return sorted(PATTERNS)
