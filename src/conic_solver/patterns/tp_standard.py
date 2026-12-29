"""TP 3–10: standard equations.

``read_*`` (A2G, the forward mode): reading a given standard equation establishes
the curve's frame (centre/vertex, focal axis or opening direction), its intrinsic
parameters a, b (or p) and the coordinates of focus/vertex/centre objects.

``write_*`` (G2A, P2-F): for a curve without an equation whose type and focal axis
(opening direction) are fixed, write the standard form in the curve's own a, b (or p)
and establish the same frame; the parameters are found later by other patterns and
the closure.  An undecidable axis gives no binding (never a choice).
"""
from __future__ import annotations

import sympy as sp

from ..representation.model import X, Y
from .base import Mode, NewObject, Pattern, Rejection, Update, inapplicable, undetermined
from .common import (GENERIC_CURVES, PARABOLA_STANDARD_POSITION, STANDARD_POSITION, centered_conic, curve_equation,
                     curves, equation_nonzero, focal_axis, holds, members, parabola_form, parabola_opening,
                     positive_root, read_focal_axis, read_kind, sign_of, single, standard_centre)

NAMED = {
    # op: (axis, sign) for which the named point exists
    "LeftFocus": ("x", -1), "RightFocus": ("x", 1), "UpperFocus": ("y", 1), "LowerFocus": ("y", -1),
    "LeftVertex": ("x", -1), "RightVertex": ("x", 1), "UpperVertex": ("y", 1), "LowerVertex": ("y", -1),
}


def _param_equation(rep, sym, square):
    root = positive_root(rep, square)
    return sym - root if root is not None else sym ** 2 - square


def _attach_pair(rep, curve, group_op, axis, dist, update, minor=None):
    """Record coordinates of the two points (foci or vertices) at ±dist on ``axis``.

    For vertices, ``minor`` is the semi-minor length: Upper/Lower vertices of an
    x-axis ellipse (Left/Right of a y-axis one) are the minor-axis endpoints.
    """
    named, off_axis = {}, set()
    for op, (ax, sgn) in NAMED.items():
        if not op.endswith(group_op):
            continue
        oid = single(rep, op, curve)
        if oid is None:
            continue
        if ax == axis:
            named[oid] = sgn
            continue
        off_axis.add(oid)
        if minor is not None:
            other_u, other_v = ("x", "y") if ax == "x" else ("y", "x")
            update.equations += [rep.quantity(oid, other_u) - sgn * minor, rep.quantity(oid, other_v)]
    group = single(rep, group_op, curve)
    pts = members(rep, group) if group else []
    u_attr, v_attr = ("x", "y") if axis == "x" else ("y", "x")
    if group is not None and not pts and not named and not off_axis and rep.get(group).type.endswith("Set"):
        # the set is mentioned but none of its points is named: instantiate them
        # (anonymous members, so explicit coordinates fix no naming choice);
        # an ellipse has four vertices, including the minor-axis endpoints.
        spots = [(u_attr, 1, dist), (u_attr, -1, dist)]
        if minor is not None:
            spots += [(v_attr, 1, minor), (v_attr, -1, minor)]
        for i, (along, sgn, d) in enumerate(spots, 1):
            p = f"{group}#{i}"
            update.objects.append(NewObject(p, "Point", {"role": ("Member", (group,))}, member_of=group))
            across = v_attr if along == u_attr else u_attr
            update.equations += [rep.quantity(p, along) - sgn * d, rep.quantity(p, across)]
        return
    unnamed = [p for p in pts if p not in named and p not in off_axis]
    for oid, sgn in named.items():
        update.equations += [rep.quantity(oid, u_attr) - sgn * dist, rep.quantity(oid, v_attr)]
    if minor is not None and unnamed:
        # an unnamed vertex of an ellipse is one of four: major-axis or minor-axis endpoint
        for p in unnamed:
            u, v = rep.quantity(p, u_attr), rep.quantity(p, v_attr)
            update.disjunctions.append([[sp.Eq(u ** 2, dist ** 2), sp.Eq(v, 0)],
                                        [sp.Eq(v ** 2, minor ** 2), sp.Eq(u, 0)]])
        return
    if len(unnamed) == 2 and not named:
        p1, p2 = unnamed
        u1, u2 = rep.quantity(p1, u_attr), rep.quantity(p2, u_attr)
        update.equations += [u1 + u2, u1 * u2 + dist ** 2, rep.quantity(p1, v_attr), rep.quantity(p2, v_attr)]
    elif len(unnamed) == 1 and len(named) == 1:
        (other, sgn), = named.items()
        update.equations += [rep.quantity(unnamed[0], u_attr) + sgn * dist, rep.quantity(unnamed[0], v_attr)]
    else:
        for p in unnamed:
            update.equations += [rep.quantity(p, u_attr) ** 2 - dist ** 2, rep.quantity(p, v_attr)]


AXIS_ENDPOINTS = {"MajorAxis": "major", "RealAxis": "major", "MinorAxis": "minor", "ImageinaryAxis": "minor"}


def _attach_axis_endpoints(rep, curve, axis, a, b, update):
    """Endpoints of the major / real axis lie at ±a on the focal axis, those of the
    minor / imaginary axis at ±b across it (``Endpoint(MajorAxis(G)) = {M, N}``)."""
    from .common import find_by_role
    u_attr, v_attr = ("x", "y") if axis == "x" else ("y", "x")
    for op, which in AXIS_ENDPOINTS.items():
        seg = single(rep, op, curve)
        group = find_by_role(rep, "Endpoint", (seg,), ordered=True) if seg is not None else None
        pts = members(rep, group) if group is not None else []
        along, across, dist = (u_attr, v_attr, a) if which == "major" else (v_attr, u_attr, b)
        if len(pts) == 2:
            p1, p2 = pts
            s1, s2 = rep.quantity(p1, along), rep.quantity(p2, along)
            update.equations += [s1 + s2, s1 * s2 + dist ** 2, rep.quantity(p1, across), rep.quantity(p2, across)]
        elif len(pts) == 1:
            update.equations += [rep.quantity(pts[0], along) ** 2 - dist ** 2, rep.quantity(pts[0], across)]


def _center(rep, curve, update):
    c = single(rep, "Center", curve)
    if c is not None:
        update.equations += [rep.quantity(c, "x"), rep.quantity(c, "y")]


def _unread(rep, kinds):
    """Curves of the given kinds (and Curve / ConicSection objects, P2-G) with an
    equation and no frame."""
    return [{"curve": c} for c in curves(rep, *kinds, *GENERIC_CURVES)
            if rep.equation_of(c) is not None and "frame" not in rep.get(c).attrs]


def _central_reading(rep, g, curve_type):
    """(A, B, axis, implied conditions) for reading g's centred standard form as curve_type:
    a Curve / ConicSection is typed by its equation alone; the focal axis comes from the
    equation (denominators nonzero by its meaning) and the focal-axis hints (P2-G)."""
    A, B = centered_conic(curve_equation(rep, g))
    nonzero = equation_nonzero(rep, g)
    if rep.get(g).type in GENERIC_CURVES:
        kind = read_kind(rep, g, A, B, nonzero)
        if kind is None:
            raise undetermined("curve type not established by its equation")
        if kind != curve_type:
            raise inapplicable(f"equation is not a {curve_type.lower()}")
    axis, implied = read_focal_axis(rep, g, curve_type, A, B, nonzero)
    return A, B, axis, implied


def central(curve_type, axis):
    def bind(rep):
        return _unread(rep, (curve_type,))

    def apply(rep, b):
        g = b["curve"]
        A, B, found, implied = _central_reading(rep, g, curve_type)
        if found != axis:
            raise inapplicable(f"focal axis is not {axis}")
        major, minor = (A, B) if axis == "x" else (B, A)
        a, bq, c = (rep.quantity(g, k) for k in ("a", "b", "c"))
        u = Update(note=f"{curve_type} on {axis}-axis: a^2={major}, b^2={abs(minor) if minor.is_number else -minor if curve_type == 'Hyperbola' else minor}")
        u.inequalities += implied
        u.equations.append(_param_equation(rep, a, major))
        u.equations.append(_param_equation(rep, bq, minor if curve_type == "Ellipse" else -minor))
        u.attrs.append((g, "frame", {"kind": curve_type, "axis": axis, "center": (0, 0)}))
        _attach_pair(rep, g, "Focus", axis, c, u)
        _attach_pair(rep, g, "Vertex", axis, a, u, minor=bq if curve_type == "Ellipse" else None)
        _attach_axis_endpoints(rep, g, axis, a, bq, u)
        _center(rep, g, u)
        return u
    return Mode(f"read_{axis}", "A2G", bind, apply)


def classify(curve_type):
    """Curve-type conditions of a centred standard form whose focal axis is not yet known.

    x^2/A + y^2/B = 1 is an ellipse only if A > 0, B > 0 and A != B, a hyperbola only
    if A*B < 0.  Recorded as inequalities implied by the declared type; no frame is
    set, so the read_x / read_y modes still decide the axis later (decision D6).
    Not used once the axis is decidable (same judgment as read_x / read_y, P2-G)."""
    def bind(rep):
        return [b for b in _unread(rep, (curve_type,)) if rep.get(b["curve"]).type == curve_type]

    def apply(rep, b):
        g = b["curve"]
        A, B = centered_conic(curve_equation(rep, g))
        nonzero = equation_nonzero(rep, g)
        try:
            read_focal_axis(rep, g, curve_type, A, B, nonzero)
        except Rejection:
            pass
        else:
            raise inapplicable("focal axis already decidable: use read_x / read_y")
        conds = [sp.Gt(A, 0), sp.Gt(B, 0), sp.Ne(A, B)] if curve_type == "Ellipse" else [sp.Lt(A * B, 0)]
        new = [c for c in conds if holds(c, rep) is not True]
        if not new:
            raise inapplicable("curve-type conditions already established")
        return Update(inequalities=new,
                      note=f"{curve_type} type: " + ", ".join(str(c) for c in new))
    return Mode("classify", "A2A", bind, apply)


PARABOLA = {7: ("x", 1, "right"), 8: ("x", -1, "left"), 9: ("y", 1, "up"), 10: ("y", -1, "down")}


def parabola(tp):
    axis, sgn, name = PARABOLA[tp]

    def bind(rep):
        return _unread(rep, ("Parabola",))

    def apply(rep, b):
        g = b["curve"]
        k = parabola_form(curve_equation(rep, g), axis)
        nonzero = equation_nonzero(rep, g)
        s = sign_of(k, rep, nonzero)
        s = s if s in (1, -1) else None
        hint = parabola_opening(rep, g, axis)
        if hint is not None and hint[0] != axis:
            raise undetermined(f"opening hints point along the {hint[0]}-axis")
        h = hint[1] if hint is not None else None
        if s is not None and h is not None and s != h:
            raise undetermined("equation and opening hints disagree")
        found = s if s is not None else h
        if found is None:
            raise undetermined("opening direction not established")
        if found != sgn:
            raise inapplicable(f"parabola does not open {name}")
        p = rep.quantity(g, "p")
        u = Update(note=f"parabola opening {name}: 2p={sgn * k}")
        if sign_of(k, rep) not in (1, -1):
            u.inequalities.append(sp.Gt(sgn * k, 0))        # opening fixed by hints or nonzero denominators
        u.equations.append(p - sgn * k / 2)
        u.attrs.append((g, "frame", {"kind": "Parabola", "axis": axis, "dir": sgn, "vertex": (0, 0)}))
        focus = single(rep, "Focus", g)
        if focus is None:
            focus = f"Focus({g})"
            u.objects.append(NewObject(focus, "Point", {"role": ("Focus", (g,))}))
        fx, fy = rep.quantity(focus, "x"), rep.quantity(focus, "y")
        u.equations += ([fx - sgn * p / 2, fy] if axis == "x" else [fx, fy - sgn * p / 2])
        vertex = single(rep, "Vertex", g)
        if vertex is not None:
            u.equations += [rep.quantity(vertex, "x"), rep.quantity(vertex, "y")]
        return u
    return Mode(f"read_{name}", "A2G", bind, apply)


# ------------------------------------------------------------------ write (P2-F)
def _unwritten(rep, kinds):
    """Curves of the given types with neither an equation nor a frame whose centre
    (vertex) is not provably off the origin, sorted by id."""
    return [g for g in sorted(curves(rep, *kinds))
            if rep.equation_of(g) is None and "frame" not in rep.get(g).attrs and standard_centre(rep, g) is not False]


def write_central(curve_type, axis):
    """x^2/a^2 ± y^2/b^2 = 1 (axis x) or y^2/a^2 ± x^2/b^2 = 1 (axis y) in the curve's a, b."""
    def bind(rep):
        return [{"curve": g} for g in _unwritten(rep, (curve_type,)) if focal_axis(rep, g) == axis]

    def apply(rep, b):
        g = b["curve"]
        a, bq, c = (rep.quantity(g, k) for k in ("a", "b", "c"))
        u_, v_ = (X, Y) if axis == "x" else (Y, X)
        sgn = 1 if curve_type == "Ellipse" else -1
        u = Update(note=f"{curve_type} with foci on the {axis}-axis: standard form in a, b")
        u.attrs.append((g, "equation", u_ ** 2 / a ** 2 + sgn * v_ ** 2 / bq ** 2 - 1))
        u.attrs.append((g, "frame", {"kind": curve_type, "axis": axis, "center": (0, 0)}))
        if curve_type == "Ellipse" and holds(sp.Gt(a, bq), rep) is not True:
            u.inequalities.append(sp.Gt(a, bq))          # type definition: a > b > 0
        _attach_pair(rep, g, "Focus", axis, c, u)
        _attach_pair(rep, g, "Vertex", axis, a, u, minor=bq if curve_type == "Ellipse" else None)
        _attach_axis_endpoints(rep, g, axis, a, bq, u)
        _center(rep, g, u)
        if standard_centre(rep, g) is None:
            u.assumptions.append(STANDARD_POSITION.format(g=g))
        return u
    return Mode(f"write_{axis}", "G2A", bind, apply)


def write_parabola(tp):
    """y^2 = ±2px or x^2 = ±2py in the curve's p, vertex at the origin."""
    axis, sgn, name = PARABOLA[tp]

    def bind(rep):
        return [{"curve": g} for g in _unwritten(rep, ("Parabola",)) if parabola_opening(rep, g) == (axis, sgn)]

    def apply(rep, b):
        g = b["curve"]
        p = rep.quantity(g, "p")
        u_, v_ = (X, Y) if axis == "x" else (Y, X)
        u = Update(note=f"parabola opening {name}: standard form in p")
        u.attrs.append((g, "equation", v_ ** 2 - 2 * sgn * p * u_))
        u.attrs.append((g, "frame", {"kind": "Parabola", "axis": axis, "dir": sgn, "vertex": (0, 0)}))
        focus = single(rep, "Focus", g)
        if focus is None:
            focus = f"Focus({g})"
            u.objects.append(NewObject(focus, "Point", {"role": ("Focus", (g,))}))
        fx, fy = rep.quantity(focus, "x"), rep.quantity(focus, "y")
        u.equations += ([fx - sgn * p / 2, fy] if axis == "x" else [fx, fy - sgn * p / 2])
        vertex = single(rep, "Vertex", g)
        if vertex is not None:
            u.equations += [rep.quantity(vertex, "x"), rep.quantity(vertex, "y")]
        if standard_centre(rep, g) is None:
            u.assumptions.append(PARABOLA_STANDARD_POSITION.format(g=g))
        return u
    return Mode(f"write_{name}", "G2A", bind, apply)


PATTERNS = [
    Pattern(3, "Ellipse_Equation_Standard_X", [central("Ellipse", "x"), classify("Ellipse"), write_central("Ellipse", "x")]),
    Pattern(4, "Ellipse_Equation_Standard_Y", [central("Ellipse", "y"), write_central("Ellipse", "y")]),
    Pattern(5, "Hyperbola_Equation_Standard_X", [central("Hyperbola", "x"), classify("Hyperbola"),
                                                 write_central("Hyperbola", "x")]),
    Pattern(6, "Hyperbola_Equation_Standard_Y", [central("Hyperbola", "y"), write_central("Hyperbola", "y")]),
] + [Pattern(tp, f"Parabola_Equation_Standard_{PARABOLA[tp][2].title()}", [parabola(tp), write_parabola(tp)])
     for tp in (7, 8, 9, 10)]
