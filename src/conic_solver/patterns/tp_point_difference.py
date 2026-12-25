"""Point-difference family: TP 44 (general), 45 (ellipse), 46 (hyperbola), 40 (ellipse
midpoint-chord slope product).

For a chord PQ of a conic, subtracting the two point-on-curve equations and dividing
by x_P - x_Q gives a relation between the chord slope k and the sums
S_x = x_P + x_Q, S_y = y_P + y_Q (= 2 x_M, 2 y_M when the midpoint M is known):

    a*S_x + c*k*S_y + d + e*k = 0      for  a x^2 + c y^2 + d x + e y + f = 0.

The division drops the vertical chord; it is excluded from known facts where
possible, otherwise recorded as an assumption or, when it provably satisfies the
problem, as a missed case (decision D3).  With numeric data the resulting line is
checked to meet the curve twice; otherwise the step is a conflict (decision D4).
"""
from __future__ import annotations

import sympy as sp

from ..representation.model import X, Y
from .base import MISSED_CASE, Mode, NewObject, Pattern, Rejection, Update, inapplicable
from .common import (CONIC_TYPES, coords, curve_equation, find_by_role, frame, goal_presupposes_slope, holds,
                     intersection_sets, real_root_count, two_point_role)


# ------------------------------------------------------------------ chords
def _midpoint_of(rep, p, q):
    for obj in rep.objects.values():
        role = obj.attrs.get("role")
        if obj.type == "Point" and role and role[0] == "MidPoint":
            pq = two_point_role(rep, rep.find(role[1][0]))
            if pq and set(pq) == {p, q}:
                return obj.id
    return None


def _on(rep, point, curve):
    return bool(rep.relations_of("on", point, curve))


def chords(rep):
    """(curve, p, q, line or None, midpoint or None) for chords of conics with equations."""
    out, seen = [], set()

    def add(curve, p, q, line):
        curve, p, q = rep.find(curve), rep.find(p), rep.find(q)
        obj = rep.get(curve)
        if p == q or obj is None or obj.type not in CONIC_TYPES or rep.equation_of(curve) is None:
            return
        key = (curve, frozenset((p, q)))
        if key in seen:
            return
        seen.add(key)
        if line is None:
            line = find_by_role(rep, "LineOf", (p, q))
        out.append((curve, p, q, line, _midpoint_of(rep, p, q)))

    for _, line, curve, mem in intersection_sets(rep):
        if len(mem) >= 2:
            add(curve, mem[0], mem[1], line)
    for obj in rep.objects.values():          # midpoint of a segment whose ends lie on one curve
        role = obj.attrs.get("role")
        if obj.type == "Point" and role and role[0] == "MidPoint":
            pq = two_point_role(rep, rep.find(role[1][0]))
            if not pq:
                continue
            for r in rep.relations_of("on", pq[0]):
                curve = rep.find(r.args[1])
                if _on(rep, pq[1], curve):
                    add(curve, pq[0], pq[1], None)
    return out


def _line_update(rep, p, q, line):
    """Chord line id, creating LineOf(P, Q) when the chord has no line object yet."""
    if line is not None:
        return line, []
    key = f"LineOf({','.join(sorted((p, q)))})"
    return key, [NewObject(key, "Line", {"role": ("LineOf", (p, q))})]


def _sums(rep, p, q, mid):
    if mid is not None:
        xm, ym = coords(rep, mid)
        return 2 * xm, 2 * ym
    (xp, yp), (xq, yq) = coords(rep, p), coords(rep, q)
    return xp + xq, yp + yq


def _quadratic(rep, curve):
    """(a, c, d, e, f) of a x^2 + c y^2 + d x + e y + f = 0 (no xy term)."""
    try:
        poly = sp.Poly(sp.expand(curve_equation(rep, curve)), X, Y)
    except sp.PolynomialError:
        raise inapplicable("curve equation is not polynomial in x, y")
    if poly.total_degree() != 2 or poly.coeff_monomial(X * Y) != 0:
        raise inapplicable("not a conic without an xy term")
    a, c = poly.coeff_monomial(X ** 2), poly.coeff_monomial(Y ** 2)
    if a == 0 and c == 0:
        raise inapplicable("no square term")
    return a, c, poly.coeff_monomial(X), poly.coeff_monomial(Y), poly.coeff_monomial(1)


# ----------------------------------------------- vertical chord (D3), existence (D4)
def _vertical_case(rep, curve, p, q, line, mid):
    """Assumption text for the dropped vertical chord, [] when it is excluded."""
    if line is not None and rep.has_quantity(line, "slope") and rep.is_determined(rep.quantity(line, "slope")):
        return []
    if goal_presupposes_slope(rep, line):
        return []
    if line is not None and rep.equation_of(line) is not None:
        try:
            ycoef = sp.Poly(rep.evaluate(rep.equation_of(line)), X, Y).coeff_monomial(Y)
        except sp.PolynomialError:
            ycoef = None
        if ycoef is not None and holds(sp.Ne(ycoef, 0), rep) is True:
            return []                              # the line's equation is not vertical
    if line is not None and rep.has_quantity(line, "inclination"):
        theta = rep.quantity(line, "inclination")
        if rep.is_determined(theta) and sp.simplify(rep.evaluate(theta) - sp.pi / 2) != 0:
            return []
    a, c, d, e, f = _quadratic(rep, curve)
    if c == 0:
        return []                                  # a vertical line meets the curve at most once
    text = f"chord {p}{q} is not vertical"
    if mid is None:
        return [text]
    xm, ym = (rep.evaluate(t) for t in coords(rep, mid))
    centre = -e / (2 * c)                          # midpoint height of every vertical chord
    if holds(sp.Ne(ym, centre), rep) is True:
        return []
    if rep.is_determined(xm) and sp.simplify(ym - centre) == 0:
        n = real_root_count(sp.expand(curve_equation(rep, curve).subs(X, xm)), Y)
        if n is not None and n < 2:
            return []
        if n is not None:
            return [f"{text} {MISSED_CASE} x = {xm} satisfies the relation)"]
    return [text]


def _check_existence(rep, curve, mid, relation, k):
    """With numeric data, the chord line through M must meet the curve twice."""
    if mid is None:
        return
    eq = sp.expand(curve_equation(rep, curve))
    xm, ym = (rep.evaluate(t) for t in coords(rep, mid))
    rel = rep.evaluate(relation)
    if eq.free_symbols - {X, Y} or not (rep.is_determined(xm) and rep.is_determined(ym)):
        return
    if rel.free_symbols - {k}:
        return
    sols = sp.solve(rel, k)
    if len(sols) != 1 or not sols[0].is_real:
        return
    line = ym + sols[0] * (X - xm)
    n = real_root_count(sp.expand(eq.subs(Y, line)), X)
    if n is not None and n < 2:
        raise Rejection("conflict", f"no chord with midpoint ({xm}, {ym}): the line k = {sols[0]} misses the curve")


def _finish(rep, b, relation, note, extra=()):
    curve, p, q, mid = b["curve"], b["p"], b["q"], b["mid"]
    line, objs = _line_update(rep, p, q, b["line"])
    k = rep.quantity(line, "slope")
    relation = relation(k)
    _check_existence(rep, curve, mid, relation, k)
    (xp, _), (xq, _) = coords(rep, p), coords(rep, q)
    u = Update(objects=objs, equations=[relation] + list(extra), note=note)
    u.inequalities.append(sp.Ne(xp - xq, 0))
    u.assumptions += _vertical_case(rep, curve, p, q, b["line"], mid)
    return u


def _bind(types, need_frame):
    def bind(rep):
        out = []
        for curve, p, q, line, mid in chords(rep):
            if rep.get(curve).type not in types:
                continue
            if need_frame and "frame" not in rep.get(curve).attrs:
                continue
            out.append({"curve": curve, "p": p, "q": q, "line": line, "mid": mid})
        return out
    return bind


# ------------------------------------------------------------------ TP 44
def general():
    def apply(rep, b):
        a, c, d, e, _ = _quadratic(rep, b["curve"])
        sx, sy = _sums(rep, b["p"], b["q"], b["mid"])
        return _finish(rep, b, lambda k: sp.expand(a * sx + c * k * sy + d + e * k),
                       "subtract point equations: a(x1+x2) + c k (y1+y2) + d + e k = 0")
    return Mode("point_difference", "A2A", _bind(CONIC_TYPES, False), apply)


# ------------------------------------------------------------------ TP 45 / 46
def standard(curve_type):
    def apply(rep, b):
        g = b["curve"]
        fr = frame(rep, g)
        if fr.get("center", (0, 0)) != (0, 0):
            raise inapplicable("not in standard position")
        a2, b2 = rep.quantity(g, "a") ** 2, rep.quantity(g, "b") ** 2
        sx, sy = _sums(rep, b["p"], b["q"], b["mid"])
        s = 1 if curve_type == "Ellipse" else -1
        if fr["axis"] == "x":          # x^2/a^2 ± y^2/b^2 = 1
            rel = lambda k: b2 * sx + s * a2 * k * sy
            note = f"S_x/a^2 {'+' if s > 0 else '-'} k S_y/b^2 = 0"
        else:                          # y^2/a^2 ± x^2/b^2 = 1
            rel = lambda k: s * a2 * sx + b2 * k * sy
            note = f"k S_y/a^2 {'+' if s > 0 else '-'} S_x/b^2 = 0"
        return _finish(rep, b, rel, f"{curve_type} point difference: {note}")
    return Mode(curve_type.lower(), "A2A", _bind((curve_type,), True), apply)


# ------------------------------------------------------------------ TP 40 and 46 slope product
def _origin_lines(rep, g, mid):
    """LineOf(O, M) objects with a slope quantity, O the origin / centre of g."""
    out = []
    for obj in rep.objects.values():
        pq = two_point_role(rep, obj.id) if obj.type == "Line" else None
        if not pq or mid not in pq or not rep.has_quantity(obj.id, "slope"):
            continue
        o = pq[0] if pq[1] == mid else pq[1]
        oo = rep.get(o)
        if oo.type == "Origin" or rep.find(o) == rep.find(f"Center({g})"):
            out.append((obj.id, o))
        elif rep.is_determined(rep.quantity(o, "x")) and rep.is_determined(rep.quantity(o, "y")) \
                and rep.evaluate(rep.quantity(o, "x")) == 0 and rep.evaluate(rep.quantity(o, "y")) == 0:
            out.append((obj.id, o))
    return out


def slope_product(curve_type):
    def bind(rep):
        out = []
        for b in _bind((curve_type,), True)(rep):
            if b["mid"] is None or frame(rep, b["curve"]).get("center", (0, 0)) != (0, 0):
                continue
            for om, o in _origin_lines(rep, b["curve"], b["mid"]):
                out.append(dict(b, om=om))
        return out

    def apply(rep, b):
        g = b["curve"]
        fr = frame(rep, g)
        a2, b2 = rep.quantity(g, "a") ** 2, rep.quantity(g, "b") ** 2
        kom = rep.quantity(b["om"], "slope")
        s = -1 if curve_type == "Ellipse" else 1
        ratio = b2 / a2 if fr["axis"] == "x" else a2 / b2
        xm, _ = coords(rep, b["mid"])
        return _slope_update(rep, b, kom, s * ratio, xm, curve_type)
    return Mode("midpoint_slope" if curve_type == "Ellipse" else "slope_product", "A2A", bind, apply)


def _slope_update(rep, b, kom, product, xm, curve_type):
    line, objs = _line_update(rep, b["p"], b["q"], b["line"])
    k = rep.quantity(line, "slope")
    u = Update(objects=objs, equations=[sp.expand(sp.together(k * kom - product).as_numer_denom()[0])],
               note=f"{curve_type} midpoint chord: k * k_OM = {product}")
    (xp, _), (xq, _) = coords(rep, b["p"]), coords(rep, b["q"])
    u.inequalities += [sp.Ne(xp - xq, 0), sp.Ne(xm, 0)]
    u.assumptions += _vertical_case(rep, b["curve"], b["p"], b["q"], b["line"], b["mid"])
    return u


PATTERNS = [
    Pattern(40, "Ellipse_Midpoint_Chord_Slope", [slope_product("Ellipse")]),
    Pattern(44, "Point_Difference_Method", [general()]),
    Pattern(45, "Point_Difference_Method_Ellipse", [standard("Ellipse")]),
    Pattern(46, "Point_Difference_Method_Hyperbola", [standard("Hyperbola"), slope_product("Hyperbola")]),
]
