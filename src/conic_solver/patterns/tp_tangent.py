"""Parametric equation and tangents: TP 37 (ellipse parametrisation), 38 (ellipse
tangent), 39 (parabola tangent).

The tangent at T(x_T, y_T) is written without dividing by a slope:
x_T*x/A + y_T*y/B = 1 for x^2/A + y^2/B = 1, and v_T*v = (k/2)(u + u_T) for
v^2 = k*u, so vertical and horizontal tangents need no separate case.  The tangent
point comes from the tangency relation as settled by ``common.tangent_point``
(D4 of P2-D); when it is unknown (a tangent through an outside point, or a plain
``IsTangent``) an anonymous point with role ``TangentPoint(l, G)`` is introduced.
Mode ``contact_chord`` reads the same formula at the outside point M: both tangent
points of the two tangents from M lie on that line (D6).
"""
from __future__ import annotations

import sympy as sp

from ..representation.model import X, Y
from .base import Mode, NewObject, Pattern, Update, inapplicable
from .common import (PENDING, centered_conic, conic_kind, coords, curve_equation, find_by_role, intersection_sets,
                     line_coefficients, parabola_form, positive_root, tangencies, tangent_point)


# ------------------------------------------------------------------ forms
def _form(rep, curve, kind):
    """Callable (x0, y0) -> tangent / polar expression, and the curve's own equation
    at (x0, y0); raises inapplicable without an established standard form."""
    obj = rep.get(curve)
    fr = obj.attrs.get("frame") if obj else None
    if not fr or fr.get("kind") != kind:
        raise inapplicable(f"standard form of {curve} as {kind} not established")
    eq = curve_equation(rep, curve)
    if kind == "Ellipse":
        A, B = centered_conic(eq)

        def polar(x0, y0):
            return sp.expand(B * x0 * X + A * y0 * Y - A * B)

        def on(x0, y0):
            return sp.expand(B * x0 ** 2 + A * y0 ** 2 - A * B)
        return polar, on
    axis = fr.get("axis")
    k = parabola_form(eq, axis)
    if axis == "x":                   # y^2 = k x: y0*y = (k/2)(x + x0)
        return (lambda x0, y0: sp.expand(y0 * Y - k * (X + x0) / 2)), (lambda x0, y0: sp.expand(y0 ** 2 - k * x0))
    return (lambda x0, y0: sp.expand(x0 * X - k * (Y + y0) / 2)), (lambda x0, y0: sp.expand(x0 ** 2 - k * y0))


def _coincide(rep, line, expr):
    """The line already has an equation: the two equations are proportional."""
    a1, b1, c1 = line_coefficients(rep.evaluate(rep.equation_of(line)))
    a2, b2, c2 = line_coefficients(expr)
    return [sp.expand(a1 * b2 - a2 * b1), sp.expand(a1 * c2 - a2 * c1), sp.expand(b1 * c2 - b2 * c1)]


def _contact(rep, line, curve, rel):
    """(tangent point, assumption, is_new) for a tangency of ``line`` with ``curve``."""
    p, assumption = tangent_point(rep, rel)
    if p == PENDING:
        return PENDING, None, False
    if p is not None:
        return p, assumption, False
    t = find_by_role(rep, "TangentPoint", (line, curve), ordered=True)
    if t is not None:
        return t, None, False
    return f"TangentPoint({line},{curve})", None, True


# ------------------------------------------------------------------ TP 38 / 39
def at_point(kind):
    def bind(rep):
        out = {}
        for line, curve, rel in tangencies(rep):
            if conic_kind(rep, curve) != kind or (rep.get(curve).attrs.get("frame") or {}).get("kind") != kind:
                continue
            point, _, _ = _contact(rep, line, curve, rel)
            if point == PENDING:
                continue
            out.setdefault((line, curve), {"line": line, "curve": curve, "point": point})
        return list(out.values())

    def apply(rep, b):
        line, curve = b["line"], b["curve"]
        polar, on = _form(rep, curve, kind)
        rel = next((r for r in rep.relations_of("tangent")
                    if {rep.find(a) for a in r.args[:2]} == {line, curve}), None)
        point, assumption, new = _contact(rep, line, curve, rel) if rel is not None else (None, None, False)
        if point is None or point == PENDING or rep.find(point) != rep.find(b["point"]) and not new:
            raise inapplicable("tangent point not available")
        u = Update()
        if new:
            u.objects.append(NewObject(point, "Point", {"role": ("TangentPoint", (line, curve))}))
            u.relations += [("on", (point, line)), ("on", (point, curve))]
        if assumption:
            u.assumptions.append(assumption)
        xt, yt = coords(rep, point)
        expr = polar(xt, yt)
        u.equations.append(on(xt, yt))                      # the tangent point lies on the curve
        if rep.equation_of(line) is None:
            u.attrs.append((line, "equation", expr))
            u.note = f"tangent at {point}: {sp.Eq(expr, 0)}"
        else:
            u.equations += _coincide(rep, line, expr)
            u.note = f"{line} is the tangent at {point}: {sp.Eq(expr, 0)} (coefficients proportional)"
        return u
    return Mode("at_point", "G2A", bind, apply)


def _chord_line(rep, p, q):
    line = find_by_role(rep, "LineOf", (p, q))
    return line if line is not None else f"LineOf({','.join(sorted((p, q)))})"


def contact_chord(kind):
    """Two tangents from M touch the curve at P and Q: line PQ is the polar of M."""
    def bind(rep):
        groups = {}
        for line, curve, rel in tangencies(rep):
            via = rel.data.get("via")
            if via is None or rep.get(curve).type != kind:
                continue
            point, _, new = _contact(rep, line, curve, rel)
            if point in (None, PENDING) or new or rep.find(point) == rep.find(via):
                continue
            groups.setdefault((rep.find(via), curve), {})[line] = rep.find(point)
        out = []
        for (m, curve), touch in groups.items():
            pts = sorted(set(touch.values()))
            if len(touch) == 2 and len(pts) == 2:
                out.append({"point": m, "curve": curve, "p": pts[0], "q": pts[1]})
        return out

    def apply(rep, b):
        m, curve, p, q = b["point"], b["curve"], b["p"], b["q"]
        polar, _ = _form(rep, curve, kind)
        xm, ym = coords(rep, m)
        expr = polar(xm, ym)
        chord = _chord_line(rep, p, q)
        u = Update(note=f"chord of contact from {m}: {sp.Eq(expr, 0)}")
        if rep.get(chord) is None:
            u.objects.append(NewObject(chord, "Line", {"role": ("LineOf", tuple(sorted((p, q))))}))
            u.relations += [("on", (p, chord)), ("on", (q, chord))]
        if not any(l == rep.find(chord) and c == rep.find(curve) for _, l, c, _ in intersection_sets(rep)):
            group = f"Intersection({','.join(sorted((chord, curve)))})"
            u.objects.append(NewObject(group, "PointSet", {"member_type": "Point",
                                                           "role": ("Intersection", (chord, curve))}))
            u.objects += [NewObject(p, "Point", {}, member_of=group), NewObject(q, "Point", {}, member_of=group)]
        if rep.get(chord) is None or rep.equation_of(chord) is None:
            u.attrs.append((chord, "equation", expr))
        else:
            u.equations += _coincide(rep, chord, expr)
        return u
    return Mode("contact_chord", "G2A", bind, apply)


# ------------------------------------------------------------------ TP 37
def parametrize():
    """x = a cos t, y = b sin t for a point of an ellipse whose coordinates are open."""
    def bind(rep):
        paired = {m for _, _, _, mem in intersection_sets(rep) for m in mem}
        out = []
        for r in rep.relations_of("on"):
            p, g = (rep.find(a) for a in r.args[:2])
            po, go = rep.get(p), rep.get(g)
            if po is None or go is None or po.type != "Point" or go.type != "Ellipse" or p in paired:
                continue
            if (go.attrs.get("frame") or {}).get("kind") != "Ellipse" or po.attrs.get("origin"):
                continue
            # bind() is read-only: a coordinate without a symbol yet is open; never create it here
            if any(rep.has_quantity(p, attr) and rep.unknown_symbols(rep.quantity(p, attr)) != {rep.quantity(p, attr)}
                   for attr in ("x", "y")):
                continue                      # a coordinate is already known or tied to others
            out.append({"point": p, "curve": g})
        return out

    def apply(rep, b):
        p, g = b["point"], b["curve"]
        A, B = centered_conic(curve_equation(rep, g))
        ra, rb = positive_root(rep, A), positive_root(rep, B)
        if ra is None or rb is None:
            raise inapplicable("semi-axes are not clean square roots")
        t = rep.quantity(p, "eccentric_angle")
        xs, ys = coords(rep, p)
        return Update(definitions={xs: ra * sp.cos(t), ys: rb * sp.sin(t)},
                      note=f"{p} = ({ra} cos t, {rb} sin t)")
    return Mode("parametrize", "G2A", bind, apply)


PATTERNS = [
    Pattern(37, "Ellipse_Parametric_Equation", [parametrize()]),
    Pattern(38, "Ellipse_Tangent_Line", [at_point("Ellipse"), contact_chord("Ellipse")]),
    Pattern(39, "Parabola_Tangent_Line", [at_point("Parabola"), contact_chord("Parabola")]),
]
