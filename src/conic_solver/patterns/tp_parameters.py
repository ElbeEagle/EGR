"""TP 11–13: parameter relations and eccentricity."""
from __future__ import annotations

from .base import Mode, Pattern, Update, inapplicable
from .common import curves


def _param_curves(rep, kind, needed=2):
    out = []
    for c in curves(rep, kind):
        known = sum(rep.has_quantity(c, k) for k in ("a", "b", "c"))
        if "frame" in rep.get(c).attrs or known >= needed:
            out.append({"curve": c})
    return out


def relation(kind):
    def bind(rep):
        return _param_curves(rep, kind)

    def apply(rep, b):
        g = b["curve"]
        a, bq, c = (rep.quantity(g, k) for k in ("a", "b", "c"))
        if kind == "Ellipse":
            return Update(equations=[a ** 2 - bq ** 2 - c ** 2], note="a^2 = b^2 + c^2")
        return Update(equations=[c ** 2 - a ** 2 - bq ** 2], note="c^2 = a^2 + b^2")
    return Mode("relate", "A2A", bind, apply)


def eccentricity():
    def bind(rep):
        out = []
        for c in curves(rep, "Ellipse", "Hyperbola"):
            if rep.has_quantity(c, "e") or "frame" in rep.get(c).attrs:
                if rep.has_quantity(c, "a") or rep.has_quantity(c, "c") or rep.has_quantity(c, "e"):
                    out.append({"curve": c})
        return out

    def apply(rep, b):
        g = b["curve"]
        if not (rep.has_quantity(g, "e") or rep.has_quantity(g, "c")):
            raise inapplicable("neither eccentricity nor c is involved")
        e, a, c = (rep.quantity(g, k) for k in ("e", "a", "c"))
        return Update(equations=[e * a - c], note="e = c/a")
    return Mode("relate", "G2A", bind, apply)


PATTERNS = [
    Pattern(11, "Ellipse_Parameter_Relation", [relation("Ellipse")]),
    Pattern(12, "Hyperbola_Parameter_Relation", [relation("Hyperbola")]),
    Pattern(13, "Eccentricity_Formula", [eccentricity()]),
]
