"""Line–curve intersection family: TP 78 (substitution), 72 (point-slope line),
41–43 (Vieta), 65–67 (discriminant, tangency, two common points).

TP 78 is used as the general line–curve substitution pattern (D1): mode
``substitute`` eliminates one coordinate from a line with an equation;
mode ``parameterize`` first writes a line through a known point as
x = t(y - y0) + x0.  The result is an ``Elimination`` object holding the
quadratic coefficients, the root pair and the line map v = alpha*u + beta.
"""
from __future__ import annotations

import sympy as sp

from ..representation.model import X, Y
from .base import MISSED_CASE, Mode, NewObject, Pattern, Rejection, Update, inapplicable, undetermined
from .common import (CONIC_TYPES, curve_equation, eliminate, elimination, goal_presupposes_slope, holds,
                     intersection_sets, line_curve_links, real_root_count, tangent_point, through_points, PENDING)


def _pair_for(rep, line, curve):
    for _, l, c, mem in intersection_sets(rep):
        if l == line and c == curve and len(mem) >= 2:
            return tuple(mem[:2])
    return None


def _elim_update(rep, line, curve, line_eq, note, extra=None):
    var, coeffs, mapping = eliminate(line_eq, curve_equation(rep, curve))
    eid = f"Elim({line},{curve})"
    pair = _pair_for(rep, line, curve)
    u = extra or Update()
    attrs = {"role": ("Elimination", (line, curve)), "var": var, "coeffs": coeffs, "map": mapping}
    if pair:
        attrs["pair"] = pair
    u.objects.append(NewObject(eid, "Elimination", attrs))
    A, B, C = coeffs
    uu = X if var == "x" else Y
    u.note = f"{note}: {sp.Eq(A * uu ** 2 + B * uu + C, 0)}"
    return u


def substitute():
    def bind(rep):
        out = []
        for line, curve in line_curve_links(rep):
            if rep.equation_of(line) is not None and rep.equation_of(curve) is not None \
                    and elimination(rep, line, curve) is None:
                out.append({"line": line, "curve": curve})
        return out

    def apply(rep, b):
        eq = rep.evaluate(rep.equation_of(b["line"]))
        return _elim_update(rep, b["line"], b["curve"], eq, "substitute line into curve")
    return Mode("substitute", "G2A", bind, apply)


def _coverage(rep, line, curve, missing_line, var, text):
    """Assumption text when the direction missed by a parameterisation cannot be excluded.

    Whether the missed line would itself satisfy the line–curve relation depends on
    that relation: two common points need two distinct real roots, tangency a
    repeated real root, exactly one common point a single distinct real root.
    """
    if _direction_excluded(rep, line, var) or _midpoint_excludes(rep, line, curve, var):
        return []
    expr = sp.expand(curve_equation(rep, curve).subs(missing_line))
    n = real_root_count(expr, var)
    if n is None:
        return [text]
    tangent = bool(rep.relations_of("tangent", line, curve))
    count = _count(rep, line, curve)
    if tangent:
        poly = sp.Poly(expr, var)
        repeated = poly.degree() >= 2 and sp.degree(sp.sqf_part(poly.as_expr()), var) < poly.degree()
        hit = n >= 1 and repeated
    elif count == 1:
        hit = n == 1
    elif count == 2 or _two_point_set(rep, line, curve):
        hit = n >= 2
    else:
        hit = n >= 1
    case = ", ".join(f"{k} = {v}" for k, v in missing_line.items())
    return [f"{text} {MISSED_CASE} {case} satisfies the relation)"] if hit else []


def _direction_excluded(rep, line, var):
    """Facts already in the state that rule out the missed direction of ``line``.

    var == Y: the slope form misses the vertical line; var == X: the x-on-y form
    misses the horizontal line.  Only values present before this step are used,
    so nothing derived from the parameterised equation itself can exclude it.
    """
    def known(attr):
        if not rep.has_quantity(line, attr):
            return None
        v = rep.evaluate(rep.quantity(line, attr))
        return v if rep.is_determined(rep.quantity(line, attr)) else None
    theta, k, t = known("inclination"), known("slope"), known("inv_slope")
    if var == Y:                                     # vertical line missed
        if goal_presupposes_slope(rep, line):
            return True
        return k is not None or (theta is not None and sp.simplify(theta - sp.pi / 2) != 0)
    return t is not None or (k is not None and k != 0) or (theta is not None and sp.simplify(theta) != 0)


def _midpoint_excludes(rep, line, curve, var):
    """A chord on ``line`` with a known midpoint M rules out the missed direction when
    every vertical (horizontal) chord has its midpoint at another height (abscissa):
    for a x^2 + c y^2 + d x + e y + f = 0 that is y = -e/(2c) (x = -d/(2a))."""
    from .tp_point_difference import _quadratic, chords
    for g, p, q, l2, mid in chords(rep):
        if mid is None or rep.find(g) != rep.find(curve) or l2 is None or rep.find(l2) != rep.find(line):
            continue
        try:
            a, c, d, e, _ = _quadratic(rep, curve)
        except Rejection:
            return False
        xm, ym = (rep.evaluate(rep.quantity(mid, k)) for k in ("x", "y"))
        if var == Y and c != 0 and holds(sp.Ne(ym, -e / (2 * c)), rep) is True:
            return True
        if var == X and a != 0 and holds(sp.Ne(xm, -d / (2 * a)), rep) is True:
            return True
    return False


def _two_point_set(rep, line, curve):
    return any(l == line and c == curve and len(mem) >= 2 for _, l, c, mem in intersection_sets(rep))


def parameterize():
    def bind(rep):
        out = []
        for _, line, curve, mem in intersection_sets(rep):
            if rep.equation_of(line) is not None or rep.equation_of(curve) is None:
                continue
            for m in through_points(rep, line, exclude=mem):
                out.append({"line": line, "curve": curve, "point": m})
        return out

    def apply(rep, b):
        line, curve, m = b["line"], b["curve"], b["point"]
        x0, y0 = (rep.evaluate(rep.quantity(m, k)) for k in ("x", "y"))
        t = rep.quantity(line, "inv_slope")
        line_eq = X - t * (Y - y0) - x0
        u = Update(attrs=[(line, "equation", line_eq), (line, "param_form", "x = t(y - y0) + x0")])
        u.assumptions += _coverage(rep, line, curve, {Y: y0}, X, f"{line} is not horizontal")
        if rep.has_quantity(line, "slope"):
            u.equations.append(rep.quantity(line, "slope") * t - 1)
        return _elim_update(rep, line, curve, line_eq, f"set {line}: x = t(y-{y0})+{x0}, substitute", u)
    return Mode("parameterize", "G2A", bind, apply)


def point_slope():
    def bind(rep):
        out = []
        linked = {l for l, _ in line_curve_links(rep)}
        for obj in rep.objects.values():
            if obj.type != "Line" or "equation" in obj.attrs:
                continue
            if not (rep.has_quantity(obj.id, "slope") or obj.id in linked):
                continue
            for m in through_points(rep, obj.id):
                out.append({"line": obj.id, "point": m})
        return out

    def apply(rep, b):
        line, m = b["line"], b["point"]
        x0, y0 = (rep.evaluate(rep.quantity(m, k)) for k in ("x", "y"))
        k = rep.quantity(line, "slope")
        u = Update(attrs=[(line, "equation", sp.expand(Y - y0 - k * (X - x0)))],
                   note=f"{line}: y - {y0} = k(x - {x0})")
        if not rep.is_determined(k):
            for l2, curve in line_curve_links(rep):
                if l2 == line and rep.equation_of(curve) is not None:
                    u.assumptions += _coverage(rep, line, curve, {X: x0}, Y, f"slope of {line} exists")
        return u
    return Mode("point_slope", "G2A", bind, apply)


def slope_intercept():
    """Line with no equation and no known point: y = k*x + m (k, m quantities of the line)."""
    def bind(rep):
        out = []
        for line, curve in line_curve_links(rep):
            if rep.equation_of(line) is None and not through_points(rep, line):
                out.append({"line": line})
        return list({b["line"]: b for b in out}.values())

    def apply(rep, b):
        line = b["line"]
        k, m = rep.quantity(line, "slope"), rep.quantity(line, "intercept_y")
        u = Update(attrs=[(line, "equation", Y - k * X - m)], note=f"{line}: y = kx + m")
        if not rep.is_determined(k):
            u.assumptions.append(f"slope of {line} exists")
        return u
    return Mode("slope_intercept", "G2A", bind, apply)


def _quadratic_elims(rep, flag=None):
    out = []
    for obj in rep.objects.values():
        if obj.type != "Elimination" or not obj.attrs.get("pair"):
            continue
        A = rep.evaluate(obj.attrs["coeffs"][0])
        if A == 0:
            continue
        if flag and obj.attrs.get(flag):
            continue
        out.append({"elim": obj.id})
    return out


def _nonzero_leading(rep, A, u):
    ok = holds(sp.Ne(A, 0), rep)
    if ok is False:
        raise inapplicable("leading coefficient is zero")
    if ok is None:
        u.inequalities.append(sp.Ne(A, 0))


def vieta(kind):
    def bind(rep):
        flag = {"sum": "vieta_sum", "product": "vieta_prod", "both": None}[kind]
        out = _quadratic_elims(rep, flag)
        if kind == "both":
            out = [b for b in out if not (rep.get(b["elim"]).attrs.get("vieta_sum")
                                          and rep.get(b["elim"]).attrs.get("vieta_prod"))]
        return out

    def apply(rep, b):
        at = rep.get(b["elim"]).attrs
        A, B, C = (rep.evaluate(k) for k in at["coeffs"])
        p, q = at["pair"]
        up, uq = rep.quantity(p, at["var"]), rep.quantity(q, at["var"])
        u = Update()
        _nonzero_leading(rep, A, u)
        notes = []
        if kind in ("sum", "both"):
            u.equations.append(A * (up + uq) + B)
            u.attrs.append((b["elim"], "vieta_sum", True))
            notes.append(f"{up}+{uq} = {sp.simplify(-B / A)}")
        if kind in ("product", "both"):
            u.equations.append(A * up * uq - C)
            u.attrs.append((b["elim"], "vieta_prod", True))
            notes.append(f"{up}*{uq} = {sp.simplify(C / A)}")
        u.note = "; ".join(notes)
        return u
    return Mode(kind, "A2A", bind, apply)


def _disc(rep, eid):
    A, B, C = (rep.evaluate(k) for k in rep.get(eid).attrs["coeffs"])
    return A, B, C, sp.expand(B ** 2 - 4 * A * C)


def discriminant():
    def bind(rep):
        return [{"elim": o.id} for o in rep.objects.values()
                if o.type == "Elimination" and not rep.has_quantity(o.id, "disc")]

    def apply(rep, b):
        A, B, C, d = _disc(rep, b["elim"])
        return Update(definitions={rep.quantity(b["elim"], "disc"): d}, note=f"Δ = {d}")
    return Mode("compute", "A2A", bind, apply)


def _count(rep, line, curve):
    for obj in rep.objects.values():
        role = obj.attrs.get("role")
        if role and role[0] == "NumIntersection" and {rep.find(t) for t in role[1]} == {line, curve}:
            v = rep.evaluate(rep.quantity(obj.id, "count"))
            if v.is_number:
                return int(v)
    return None


def two_points():
    def bind(rep):
        out = []
        for obj in rep.objects.values():
            if obj.type != "Elimination":
                continue
            line, curve = obj.attrs["role"][1]
            if obj.attrs.get("pair") or _count(rep, line, curve) == 2 or rep.relations_of("intersect", line, curve):
                out.append({"elim": obj.id})
        return out

    def apply(rep, b):
        A, B, C, d = _disc(rep, b["elim"])
        if A == 0:
            raise inapplicable("linear equation: at most one common point")
        return Update(inequalities=[sp.Ne(A, 0), sp.Gt(d, 0)], note=f"two common points: A≠0, Δ = {d} > 0")
    return Mode("two_points", "A2G", bind, apply)


def tangent():
    def bind(rep):
        out = []
        for obj in rep.objects.values():
            if obj.type != "Elimination":
                continue
            line, curve = obj.attrs["role"][1]
            if rep.relations_of("tangent", line, curve) or _count(rep, line, curve) == 1:
                out.append({"elim": obj.id})
        return out

    def apply(rep, b):
        at = rep.get(b["elim"]).attrs
        line, curve = at["role"][1]
        A, B, C, d = _disc(rep, b["elim"])
        u = Update()
        if rep.relations_of("tangent", line, curve):
            if A == 0:
                raise inapplicable("linear equation cannot describe tangency")
            u.inequalities.append(sp.Ne(A, 0))
            u.equations.append(d)
            u.note = f"tangent: Δ = {d} = 0"
            for r in rep.relations_of("tangent", line, curve):
                point, assumption = tangent_point(rep, r)
                if point == PENDING:
                    raise undetermined("tangent point not settled yet")
                if point is not None:
                    u.equations.append(2 * A * rep.quantity(point, at["var"]) + B)
                    if assumption:
                        u.assumptions.append(assumption)
        else:
            u.disjunctions.append([[sp.Ne(A, 0), sp.Eq(d, 0)], [sp.Eq(A, 0), sp.Ne(B, 0)]])
            u.note = "one common point: (A≠0, Δ=0) or (A=0, B≠0)"
        return u
    return Mode("tangent", "A2G", bind, apply)


PATTERNS = [
    Pattern(78, "Substitution_x_equals_my_plus_n", [substitute(), parameterize()]),
    Pattern(72, "Line_Point_Slope_Form", [point_slope(), slope_intercept()]),
    Pattern(41, "Vieta_Theorem", [vieta("both")]),
    Pattern(42, "Vieta_Theorem_Sum", [vieta("sum")]),
    Pattern(43, "Vieta_Theorem_Product", [vieta("product")]),
    Pattern(65, "Discriminant_Delta", [discriminant()]),
    Pattern(66, "Discriminant_Tangent_Condition", [tangent()]),
    Pattern(67, "Discriminant_Intersect_Condition", [two_points()]),
]
