"""Circles: standard equation (TP 75, read / construct) and tangency (TP 76: line,
tangent point, two circles).

A circle H has no object type of its own beyond ``Circle``: its centre is the point
with role ``Center`` (``Center(H)``) and its radius the quantity ``r[H]``
(decision D2 of P2-C).  A relation with a set of lines (``IsTangent(H, Asymptote(G))``)
holds for every named member of the set (decision D4).
"""
from __future__ import annotations

import sympy as sp

from ..representation.model import X, Y
from .base import Mode, NewObject, Pattern, Rejection, Update, inapplicable
from .common import coords, line_coefficients, line_members, single
from .common import PENDING
from .common import tangent_point as settled_tangent_point


def _centre(rep, h, objs):
    c = single(rep, "Center", h)
    if c is not None:
        return c
    key = f"Center({h})"
    if not any(o.id == key for o in objs):
        objs.append(NewObject(key, "Point", {"role": ("Center", (h,))}))
    return key


def _circles(rep):
    return [o.id for o in rep.objects.values() if o.type == "Circle"]


# ------------------------------------------------------------------ TP 75
def read():
    def bind(rep):
        return [{"circle": h} for h in _circles(rep)
                if rep.equation_of(h) is not None and "frame" not in rep.get(h).attrs]

    def apply(rep, b):
        h = b["circle"]
        try:
            poly = sp.Poly(sp.expand(rep.evaluate(rep.equation_of(h))), X, Y)
        except sp.PolynomialError:
            raise inapplicable("circle equation is not polynomial")
        A, C = poly.coeff_monomial(X ** 2), poly.coeff_monomial(Y ** 2)
        if poly.total_degree() != 2 or poly.coeff_monomial(X * Y) != 0 or sp.simplify(A - C) != 0 or A == 0:
            raise inapplicable("not a circle equation x^2 + y^2 + Dx + Ey + F = 0")
        D, E, F = (poly.coeff_monomial(m) / A for m in (X, Y, 1))
        cx, cy = -D / 2, -E / 2
        r2 = sp.simplify(cx ** 2 + cy ** 2 - F)
        if r2.is_number and not r2.is_positive:
            raise Rejection("conflict", f"x^2 + y^2 + Dx + Ey + F = 0 has r^2 = {r2} <= 0")
        objs = []
        c = _centre(rep, h, objs)
        u = Update(objects=objs, attrs=[(h, "frame", {"kind": "Circle"})],
                   note=f"circle: centre ({cx}, {cy}), r^2 = {r2}")
        xc, yc = rep.quantity(c, "x"), rep.quantity(c, "y")
        u.equations += [xc - cx, yc - cy, rep.quantity(h, "r") ** 2 - r2]
        if not r2.is_number:
            u.inequalities.append(sp.Gt(r2, 0))
        return u
    return Mode("read", "A2G", bind, apply)


def construct():
    def bind(rep):
        return [{"circle": h} for h in _circles(rep)
                if rep.equation_of(h) is None and single(rep, "Center", h) is not None]

    def apply(rep, b):
        h = b["circle"]
        xc, yc = coords(rep, single(rep, "Center", h))
        r = rep.quantity(h, "r")
        eq = sp.expand((X - xc) ** 2 + (Y - yc) ** 2 - r ** 2)
        return Update(attrs=[(h, "equation", eq), (h, "frame", {"kind": "Circle"})],
                      note="(x - a)^2 + (y - b)^2 = r^2")
    return Mode("construct", "G2A", bind, apply)


# ------------------------------------------------------------------ TP 76
def _tangent_pairs(rep):
    """(circle, line) pairs with a tangency relation, sets of lines expanded (D4)."""
    out = []
    for r in rep.relations_of("tangent"):
        a, b = (rep.find(t) for t in r.args[:2])
        for h, other in ((a, b), (b, a)):
            if rep.get(h) is not None and rep.get(h).type == "Circle" and rep.get(other) is not None:
                for line in line_members(rep, other):
                    if rep.get(line) is not None and rep.get(line).type == "Line":
                        out.append((h, line, r))
    return out


def line_tangent():
    def bind(rep):
        out = []
        for h, line, _ in _tangent_pairs(rep):
            if rep.equation_of(line) is not None and single(rep, "Center", h) is not None:
                out.append({"circle": h, "line": line})
        return list({(b["circle"], b["line"]): b for b in out}.values())

    def apply(rep, b):
        h, line = b["circle"], b["line"]
        A, B, C = line_coefficients(rep.evaluate(rep.equation_of(line)))
        xc, yc = coords(rep, single(rep, "Center", h))
        r = rep.quantity(h, "r")
        return Update(equations=[sp.expand((A * xc + B * yc + C) ** 2 - r ** 2 * (A ** 2 + B ** 2))],
                      note="distance from the centre to the line = r")
    return Mode("line", "A2G", bind, apply)


def tangent_point():
    def bind(rep):
        out = []
        for h, line, rel in _tangent_pairs(rep):
            if line not in (rep.find(a) for a in rel.args[:2]):
                continue              # a relation of a set of lines names no member's tangent point
            point, _ = settled_tangent_point(rep, rel)
            if point and point != PENDING and single(rep, "Center", h) is not None and rep.equation_of(line) is not None:
                out.append({"circle": h, "line": line, "point": point})
        return out

    def apply(rep, b):
        h, line, m = b["circle"], b["line"], b["point"]
        rels = [r for r in rep.relations_of("tangent") if {rep.find(a) for a in r.args[:2]} == {line, h}]
        assumption = next((settled_tangent_point(rep, r)[1] for r in rels
                           if settled_tangent_point(rep, r)[0] == m), None)
        A, B, _ = line_coefficients(rep.evaluate(rep.equation_of(line)))
        (xc, yc), (xm, ym) = coords(rep, single(rep, "Center", h)), coords(rep, m)
        r = rep.quantity(h, "r")
        return Update(equations=[sp.expand((xm - xc) * B - (ym - yc) * A),          # CM along the normal
                                 sp.expand((xm - xc) ** 2 + (ym - yc) ** 2 - r ** 2)],
                      assumptions=[assumption] if assumption else [],
                      note="radius to the tangent point is perpendicular to the tangent, |CM| = r")
    return Mode("tangent_point", "A2G", bind, apply)


def circles_tangent():
    def bind(rep):
        out = []
        for kind in ("out_tangent", "in_tangent"):
            for r in rep.relations_of(kind):
                h1, h2 = (rep.find(t) for t in r.args[:2])
                if all(rep.get(h) is not None and rep.get(h).type == "Circle" and single(rep, "Center", h)
                       for h in (h1, h2)):
                    out.append({"c1": h1, "c2": h2, "kind": kind})
        return out

    def apply(rep, b):
        (x1, y1), (x2, y2) = (coords(rep, single(rep, "Center", h)) for h in (b["c1"], b["c2"]))
        r1, r2 = rep.quantity(b["c1"], "r"), rep.quantity(b["c2"], "r")
        d2 = (x1 - x2) ** 2 + (y1 - y2) ** 2
        if b["kind"] == "out_tangent":
            return Update(equations=[sp.expand(d2 - (r1 + r2) ** 2)], note="|C1C2| = r1 + r2")
        return Update(equations=[sp.expand(d2 - (r1 - r2) ** 2)], note="|C1C2| = |r1 - r2|")
    return Mode("circles", "A2G", bind, apply)


PATTERNS = [
    Pattern(75, "Circle_Standard_Equation", [read(), construct()]),
    Pattern(76, "Circle_Tangent_Condition", [line_tangent(), tangent_point(), circles_tangent()]),
]
