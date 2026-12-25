"""TP 52 (point-to-line distance) and TP 53 (two-point distance)."""
from __future__ import annotations

import sympy as sp

from .base import Mode, Pattern, Update, inapplicable
from .common import coords, has_coords, line_coefficients


def point_line_distance():
    def bind(rep):
        out = []
        for obj in rep.objects.values():
            role = obj.attrs.get("role")
            if not role or role[0] != "Distance":
                continue
            p, l = (rep.find(a) for a in role[1])
            po, lo = rep.get(p), rep.get(l)
            if po and lo and po.type == "Point" and lo.type == "Line" and rep.equation_of(l) is not None:
                out.append({"measure": obj.id, "point": p, "line": l})
        return out

    def apply(rep, b):
        p, l = b["point"], b["line"]
        if not has_coords(rep, p):
            raise inapplicable("point coordinates not established")
        A, B, C = line_coefficients(rep.equation_of(l))
        x, y = coords(rep, p)
        d = sp.Abs(A * x + B * y + C) / sp.sqrt(A ** 2 + B ** 2)
        return Update(definitions={rep.quantity(b["measure"], "dist"): d}, note="d = |Ax0+By0+C|/sqrt(A^2+B^2)")
    return Mode("compute", "G2A", bind, apply)


def two_point_distance():
    def bind(rep):
        out = []
        for obj in rep.objects.values():
            role = obj.attrs.get("role")
            if obj.type != "LineSegment" or not role or role[0] != "LineSegmentOf":
                continue
            a, b = (rep.find(x) for x in role[1])
            if a != b and has_coords(rep, a) and has_coords(rep, b):
                out.append({"segment": obj.id, "a": a, "b": b})
        return out

    def apply(rep, bnd):
        (xa, ya), (xb, yb) = coords(rep, bnd["a"]), coords(rep, bnd["b"])
        d = sp.sqrt((xa - xb) ** 2 + (ya - yb) ** 2)
        return Update(definitions={rep.quantity(bnd["segment"], "len"): d}, note="|AB| = sqrt(dx^2+dy^2)")
    return Mode("compute", "G2A", bind, apply)


PATTERNS = [
    Pattern(52, "Point_To_Line_Distance", [point_line_distance()]),
    Pattern(53, "Two_Points_Distance", [two_point_distance()]),
]
