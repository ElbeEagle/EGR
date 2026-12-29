"""Consumers of line–curve intersections: chord length (50, 51), parabola focal
chords (33–35), midpoint (54), slope (55), dot product (59), perpendicularity (61).

Formulas are written in point coordinates; when the points form a root pair
with recorded Vieta relations the closure reduces them symmetrically.
"""
from __future__ import annotations

import sympy as sp

from .base import Mode, NewObject, Pattern, Update, inapplicable
from .common import (coords, curves, direction, frame, has_coords, line_coefficients, segment, single,
                     two_point_role)


def _pair_elims(rep, need=("vieta_sum", "vieta_prod")):
    out = []
    for obj in rep.objects.values():
        if obj.type == "Elimination" and obj.attrs.get("pair") and all(obj.attrs.get(k) for k in need):
            out.append(obj)
    return out


def chord_length(tp):
    def bind(rep):
        out = []
        for elim in _pair_elims(rep):
            p, q = elim.attrs["pair"]
            seg = segment(rep, p, q)
            if seg is not None:
                out.append({"elim": elim.id, "segment": seg})
        return out

    def apply(rep, b):
        at = rep.get(b["elim"]).attrs
        p, q = at["pair"]
        u = at["var"]
        alpha = rep.evaluate(at["map"][0])
        up, uq = rep.quantity(p, u), rep.quantity(q, u)
        factor = sp.sqrt(1 + alpha ** 2)
        if tp == 50:
            length = factor * sp.sqrt((up + uq) ** 2 - 4 * up * uq)
            note = "|AB| = sqrt(1+k^2) sqrt((u1+u2)^2 - 4u1u2)"
        else:
            length = factor * sp.Abs(up - uq)
            note = "|AB| = sqrt(1+k^2) |u1 - u2|"
        return Update(definitions={rep.quantity(b["segment"], "len"): length}, note=note)
    return Mode("chord_length", "G2A", bind, apply)


def _focal_pairs(rep):
    """(curve, elimination, pair) for parabola chords through the focus."""
    out = []
    for g in curves(rep, "Parabola"):
        if "frame" not in rep.get(g).attrs:
            continue
        focus = single(rep, "Focus", g)
        if focus is None:
            continue
        for elim in rep.objects.values():
            if elim.type != "Elimination" or not elim.attrs.get("pair"):
                continue
            line, curve = elim.attrs["role"][1]
            if rep.find(curve) != g:
                continue
            if any(rep.find(r.args[0]) == focus for r in rep.relations_of("on", None, line)):
                out.append((g, elim, elim.attrs["pair"]))
    return out


def focal_chord(tp):
    def bind(rep):
        out = []
        for g, elim, (p, q) in _focal_pairs(rep):
            if tp == 33 and segment(rep, p, q) is None:
                continue
            out.append({"curve": g, "elim": elim.id, "p": p, "q": q})
        return out

    def apply(rep, b):
        g, p, q = b["curve"], b["p"], b["q"]
        fr = frame(rep, g)
        pp = rep.quantity(g, "p")
        ax, tr = (fr["axis"], "y" if fr["axis"] == "x" else "x")
        d = fr["dir"]
        if tp == 33:
            length = d * (rep.quantity(p, ax) + rep.quantity(q, ax)) + pp
            return Update(definitions={rep.quantity(segment(rep, p, q), "len"): length},
                          note="|AB| = u1 + u2 + p")
        if tp == 34:
            return Update(equations=[rep.quantity(p, ax) * rep.quantity(q, ax) - pp ** 2 / 4],
                          note="u1*u2 = p^2/4")
        return Update(equations=[rep.quantity(p, tr) * rep.quantity(q, tr) + pp ** 2],
                      note="v1*v2 = -p^2")
    return Mode("focal_chord", "G2A", bind, apply)


def _aliased_midpoints(rep):
    """(mid, segment) for MidPoint(seg) terms merged into a point that keeps another
    role (a focus, a vertex: MidPoint(LineSegmentOf(A, C)) = F); the stated midpoint
    survives only as an alias name."""
    out = []
    for name in sorted(rep.alias):
        if not (name.startswith("MidPoint(") and name.endswith(")")):
            continue
        mid, seg = rep.find(name), rep.find(name[len("MidPoint("):-1])
        obj = rep.get(mid)
        if obj is None or obj.type != "Point" or seg not in rep.objects:
            continue
        role = obj.attrs.get("role")
        if role and role[0] == "MidPoint":
            continue                      # already found by its role
        out.append((mid, seg))
    return out


def midpoint():
    def bind(rep):
        out = []
        for obj in rep.objects.values():
            role = obj.attrs.get("role")
            if obj.type != "Point" or not role or role[0] != "MidPoint":
                continue
            pq = two_point_role(rep, rep.find(role[1][0]))
            if pq:
                out.append({"mid": obj.id, "p": pq[0], "q": pq[1]})
        for mid, seg in _aliased_midpoints(rep):
            pq = two_point_role(rep, seg)
            if pq and mid not in pq:
                out.append({"mid": mid, "p": pq[0], "q": pq[1]})
        return out

    def apply(rep, b):
        (xm, ym), (xp, yp), (xq, yq) = (coords(rep, b[k]) for k in ("mid", "p", "q"))
        return Update(equations=[2 * xm - xp - xq, 2 * ym - yp - yq], note="M = ((x1+x2)/2, (y1+y2)/2)")
    return Mode("midpoint", "G2A", bind, apply)


def slope_two_points():
    def bind(rep):
        out = []
        for (oid, attr) in list(rep.quantities):
            if attr != "slope" or rep.get(oid) is None:
                continue
            pq = two_point_role(rep, oid)
            if pq:
                out.append({"line": oid, "p": pq[0], "q": pq[1]})
        return out

    def apply(rep, b):
        (xp, yp), (xq, yq) = coords(rep, b["p"]), coords(rep, b["q"])
        dx = rep.evaluate(xq - xp)
        if dx == 0:
            raise inapplicable("vertical segment has no slope")
        return Update(definitions={rep.quantity(b["line"], "slope"): (yq - yp) / (xq - xp)},
                      inequalities=[sp.Ne(xq - xp, 0)], note="k = (y2-y1)/(x2-x1)")
    return Mode("two_point", "G2A", bind, apply)


def slope_of_line():
    def bind(rep):
        return [{"line": oid} for (oid, attr) in list(rep.quantities)
                if attr == "slope" and rep.get(oid) is not None and rep.equation_of(oid) is not None
                and rep.get(oid).attrs.get("param_form") is None]

    def apply(rep, b):
        A, B, C = line_coefficients(rep.equation_of(b["line"]))
        if rep.evaluate(B) == 0:
            raise inapplicable("vertical line has no slope")
        k = rep.quantity(b["line"], "slope")
        if sp.simplify(rep.evaluate(k + A / B)) == 0:
            raise inapplicable("slope already in the equation")
        return Update(equations=[sp.expand(k * B + A)], note="k = -A/B")
    return Mode("line_slope", "G2A", bind, apply)


def slope_from_inclination():
    def bind(rep):
        return [{"line": oid} for (oid, attr) in list(rep.quantities)
                if attr == "inclination" and rep.get(oid) is not None]

    def apply(rep, b):
        theta = rep.evaluate(rep.quantity(b["line"], "inclination"))
        if theta.is_number and sp.simplify(theta - sp.pi / 2) == 0:
            raise inapplicable("vertical line has no slope")
        return Update(definitions={rep.quantity(b["line"], "slope"): sp.tan(theta)}, note="k = tan(θ)")
    return Mode("from_inclination", "G2A", bind, apply)


def dot_product():
    def bind(rep):
        out = []
        for obj in rep.objects.values():
            role = obj.attrs.get("role")
            if not role or role[0] != "DotProduct":
                continue
            v1, v2 = (rep.find(t) for t in role[1])
            if two_point_role(rep, v1) and two_point_role(rep, v2):
                out.append({"measure": obj.id, "v1": v1, "v2": v2})
        return out

    def apply(rep, b):
        (a, b1), (c, d) = two_point_role(rep, b["v1"]), two_point_role(rep, b["v2"])
        (xa, ya), (xb, yb), (xc, yc), (xd, yd) = (coords(rep, t) for t in (a, b1, c, d))
        dot = (xb - xa) * (xd - xc) + (yb - ya) * (yd - yc)
        return Update(definitions={rep.quantity(b["measure"], "dot"): dot}, note="a·b = x1x2 + y1y2")
    return Mode("algebraic", "G2A", bind, apply)


def perpendicular():
    def bind(rep):
        return [{"a": rep.find(r.args[0]), "b": rep.find(r.args[1])} for r in rep.relations_of("perpendicular")
                if len(r.args) == 2]

    def apply(rep, b):
        da, db = direction(rep, b["a"]), direction(rep, b["b"])
        if da is None or db is None:
            raise inapplicable("perpendicular objects need equations, two points or a slope")
        return Update(equations=[sp.expand(rep.evaluate(da[0] * db[0] + da[1] * db[1]))],
                      note="perpendicular: direction vectors have zero dot product")
    return Mode("perpendicular", "G2A", bind, apply)


PATTERNS = [
    Pattern(50, "Chord_Length_Formula", [chord_length(50)]),
    Pattern(51, "Chord_Length_Formula_With_K", [chord_length(51)]),
    Pattern(33, "Parabola_Focal_Chord_Length", [focal_chord(33)]),
    Pattern(34, "Parabola_Focal_Chord_Product_X", [focal_chord(34)]),
    Pattern(35, "Parabola_Focal_Chord_Product_Y", [focal_chord(35)]),
    Pattern(54, "Midpoint_Formula", [midpoint()]),
    Pattern(55, "Slope_Formula", [slope_two_points(), slope_of_line(), slope_from_inclination()]),
    Pattern(59, "Vector_Dot_Product_Algebraic", [dot_product()]),
    Pattern(61, "Vector_Perpendicular_Condition", [perpendicular()]),
]
