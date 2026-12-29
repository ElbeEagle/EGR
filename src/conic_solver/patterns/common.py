"""Shared symbolic primitives used by transformation patterns.

All functions are pure: they read the representation and return values or
raise :class:`Rejection`; none of them records anything.
"""
from __future__ import annotations

import sympy as sp

from ..representation.model import X, Y
from .base import inapplicable, undetermined

CONIC_TYPES = ("Ellipse", "Hyperbola", "Parabola", "Circle")


# ----------------------------------------------------------- truth checks
def known_signs(rep):
    """Expressions known to be positive / nonnegative from inequality constraints."""
    pos, nonneg = [], []
    for c in rep.inequalities():
        rel = rep.evaluate(c.expr)
        if rel in (sp.true, sp.false) or not hasattr(rel, "lhs"):
            continue
        if isinstance(rel, (sp.StrictGreaterThan, sp.GreaterThan)):
            diff = rel.lhs - rel.rhs
        elif isinstance(rel, (sp.StrictLessThan, sp.LessThan)):
            diff = rel.rhs - rel.lhs
        else:
            continue
        (pos if isinstance(rel, (sp.StrictGreaterThan, sp.StrictLessThan)) else nonneg).append(sp.expand(diff))
    return pos, nonneg


def _positive_combination(e, pos):
    """True when ``e`` = sum(l_i * d_i) + c with l_i >= 0, c >= 0, not all zero,
    for known-positive expressions d_i (e.g. a + b = (a - b) + 2b from a > b, b > 0)."""
    if not pos or len(pos) > 6:
        return False
    syms = set().union(*(d.free_symbols for d in pos)) | e.free_symbols
    if not syms or not e.free_symbols <= set().union(*(d.free_symbols for d in pos)):
        return False
    lam = sp.symbols(f"lam0:{len(pos) + 1}")
    resid = sp.expand(e - sum(l * d for l, d in zip(lam, pos)) - lam[-1])
    try:
        eqs = sp.Poly(resid, *sorted(syms, key=str)).coeffs()
    except sp.PolynomialError:
        return False
    sol = sp.solve(eqs, lam, dict=True)
    if len(sol) != 1:
        return False
    vals = [sol[0].get(l, sp.Integer(0)) for l in lam]
    if any(v.free_symbols for v in vals):
        vals = [v.subs({l: 0 for l in lam}) for v in vals]
    return all(v.is_nonnegative for v in vals) and any(v.is_positive for v in vals[:-1])


def sign_of(expr, rep):
    """+1 / -1 / 0 when the sign of ``expr`` is established, else None."""
    expr = sp.simplify(rep.evaluate(expr))
    if expr.is_zero:
        return 0
    if expr.is_positive:
        return 1
    if expr.is_negative:
        return -1
    pos, nonneg = known_signs(rep)
    e = sp.expand(expr)
    for d in pos:
        if sp.simplify(e - d) == 0 or (sp.simplify(e - d).is_nonnegative):
            return 1
        if sp.simplify(e + d) == 0 or (sp.simplify(-e - d).is_nonnegative):
            return -1
    # univariate: decide with reduce_inequalities
    free = e.free_symbols - {X, Y}
    if len(free) == 1:
        s = next(iter(free))
        rels = [rep.evaluate(c.expr) for c in rep.inequalities() if rep.evaluate(c.expr).free_symbols == {s}]
        try:
            if sp.reduce_inequalities(rels + [e <= 0], [s]) is sp.false:
                return 1
            if sp.reduce_inequalities(rels + [e >= 0], [s]) is sp.false:
                return -1
        except (NotImplementedError, ValueError, TypeError, AttributeError):
            pass
    # factor into parts with known signs
    num, den = sp.fraction(sp.factor(e))
    total = 1
    for part in sp.Mul.make_args(num) + sp.Mul.make_args(den):
        base, exp = part.as_base_exp()
        if exp.is_Integer and int(exp) % 2 == 0 and base.free_symbols:
            nz = sign_of(base, rep) if base != part else None
            if nz in (1, -1):
                continue
            return None
        s = 1 if part.is_positive else -1 if part.is_negative else None
        if s is None:
            pe = sp.expand(part)
            for d in pos:
                if sp.simplify(pe - d) == 0:
                    s = 1
                elif sp.simplify(pe + d) == 0:
                    s = -1
        if s is None:
            pe = sp.expand(part)
            s = 1 if _positive_combination(pe, pos) else -1 if _positive_combination(-pe, pos) else None
        if s is None:
            return None
        total *= s
    return total


def holds(rel, rep):
    """True / False when a relation is established under the representation, else None."""
    rel = rep.evaluate(rel)
    rel = sp.simplify(rel) if hasattr(rel, "simplify") else rel
    if rel in (sp.true, sp.false):
        return bool(rel)
    if isinstance(rel, (sp.StrictGreaterThan, sp.GreaterThan, sp.StrictLessThan, sp.LessThan)):
        diff = rel.lhs - rel.rhs if isinstance(rel, (sp.StrictGreaterThan, sp.GreaterThan)) else rel.rhs - rel.lhs
        s = sign_of(diff, rep)
        if s is None:
            return None
        strict = isinstance(rel, (sp.StrictGreaterThan, sp.StrictLessThan))
        return s > 0 if strict else s >= 0
    if isinstance(rel, sp.Ne):
        d = sp.expand(rel.lhs - rel.rhs)
        for c in rep.inequalities():          # a stated or recorded "≠" condition
            r = rep.evaluate(c.expr)
            if isinstance(r, sp.Ne):
                e = sp.expand(r.lhs - r.rhs)
                if sp.expand(e - d) == 0 or sp.expand(e + d) == 0:
                    return True
        s = sign_of(d, rep)
        return None if s is None else s != 0
    return None


def goal_presupposes_slope(rep, line):
    """A goal that mentions the slope of ``line`` presupposes that the slope exists."""
    goal = rep.goal
    if goal is None or line is None or not rep.has_quantity(line, "slope"):
        return False
    k = rep.quantity(line, "slope")
    for g in (goal.parts or [goal]):
        if g.expr is not None and k in getattr(g.expr, "free_symbols", set()):
            return True
    return False


# ------------------------------------------------------- curve equations
def curve_equation(rep, curve):
    eq = rep.equation_of(curve)
    if eq is None:
        raise inapplicable(f"no equation for {curve}")
    return sp.expand(rep.evaluate(eq))


def centered_conic(expr):
    """x^2/A + y^2/B = 1 form -> (A, B); A or B negative for hyperbolas."""
    try:
        poly = sp.Poly(expr, X, Y)
    except sp.PolynomialError:
        raise inapplicable("curve equation is not polynomial in x, y")
    if set(poly.monoms()) != {(2, 0), (0, 2), (0, 0)}:
        raise inapplicable("not a centred axis-aligned conic")
    const = poly.coeff_monomial(1)
    if const == 0:
        raise inapplicable("degenerate conic")
    return sp.cancel(-const / poly.coeff_monomial(X ** 2)), sp.cancel(-const / poly.coeff_monomial(Y ** 2))


def parabola_form(expr, axis):
    """v^2 = k*u with u along ``axis``; returns k."""
    u, v = (X, Y) if axis == "x" else (Y, X)
    try:
        poly = sp.Poly(expr, v, u)
    except sp.PolynomialError:
        raise inapplicable("parabola equation is not polynomial")
    if set(poly.monoms()) != {(2, 0), (0, 1)}:
        raise inapplicable(f"not an origin-vertex parabola along {axis}")
    return sp.cancel(-poly.coeff_monomial(u) / poly.coeff_monomial(v ** 2))


def frame(rep, curve):
    obj = rep.get(curve)
    fr = obj.attrs.get("frame") if obj else None
    if not fr:
        raise inapplicable(f"standard form of {curve} not established")
    return fr


def line_coefficients(expr):
    """A*x + B*y + C == 0 -> (A, B, C)."""
    try:
        poly = sp.Poly(sp.expand(expr), X, Y)
    except sp.PolynomialError:
        raise inapplicable("line equation is not polynomial")
    if poly.total_degree() != 1:
        raise inapplicable("not a line")
    return poly.coeff_monomial(X), poly.coeff_monomial(Y), poly.coeff_monomial(1)


def coords(rep, point):
    return rep.quantity(point, "x"), rep.quantity(point, "y")


def has_coords(rep, point):
    """True when at least one coordinate of ``point`` is constrained."""
    return rep.has_quantity(point, "x") or rep.has_quantity(point, "y")


def members(rep, group):
    obj = rep.get(group)
    return [rep.find(m) for m in obj.members] if obj else []


def derived(rep, op, *args):
    """Id of a derived object ``op(args)`` if it already exists."""
    key = f"{op}({','.join(args)})"
    oid = rep.find(key)
    return oid if oid in rep.objects else None


def segment_id(a, b):
    return f"LineSegmentOf({','.join(sorted((a, b)))})"


def curves(rep, *types):
    return [o.id for o in rep.objects.values() if o.type in types]


# ------------------------------------------------- role-based object lookup
def find_by_role(rep, op, args, ordered=False):
    """Existing object whose construction role is ``op(args)`` (ids resolved)."""
    want = tuple(rep.find(a) for a in args)
    for obj in rep.objects.values():
        role = obj.attrs.get("role")
        if not role or role[0] != op:
            continue
        got = role[1] if isinstance(role[1], tuple) else (role[1],)
        got = tuple(rep.find(a) for a in got)
        if (got == want) if ordered else (sorted(got) == sorted(want)):
            return obj.id
    return None


def segment(rep, a, b):
    return find_by_role(rep, "LineSegmentOf", (a, b))


def distance_measure(rep, point, line):
    return find_by_role(rep, "Distance", (point, line), ordered=True)


def single(rep, op, curve):
    """Id of a single derived object op(curve) (e.g. Focus of a parabola)."""
    oid = find_by_role(rep, op, (curve,), ordered=True)
    if oid is None:
        oid = rep.find(f"{op}({curve})")
        return oid if oid in rep.objects else None
    return oid


def points_on(rep, curve):
    out = []
    for r in rep.relations_of("on"):
        p, c = (rep.find(a) for a in r.args)
        if c == rep.find(curve) and rep.get(p) is not None and rep.get(p).type == "Point":
            out.append(p)
    return list(dict.fromkeys(out))


def positive_root(rep, square):
    """sqrt(square) simplified using established signs, or None if not clean."""
    from sympy import Abs
    root = sp.sqrt(sp.factor(square))
    root = sp.simplify(root)

    def fix(arg):
        s = sign_of(arg, rep)
        return arg if s == 1 else -arg if s == -1 else Abs(arg)
    root = root.replace(Abs, fix)
    return None if root.has(Abs) or root.has(sp.sqrt(-1)) else root


# ----------------------------------------------------- line–curve elimination
def known_point(rep, point):
    """True when both coordinates of ``point`` are determined."""
    if not (rep.has_quantity(point, "x") and rep.has_quantity(point, "y")):
        return False
    return rep.is_determined(rep.quantity(point, "x")) and rep.is_determined(rep.quantity(point, "y"))


def eliminate(line_eq, curve_eq):
    """Substitute a line into a curve equation.

    Returns (var, (A, B, C), (alpha, beta)) where the curve becomes
    A*u^2 + B*u + C = 0 in the kept variable u ('x' or 'y') and the other
    coordinate is alpha*u + beta along the line.
    """
    a, b, c = line_coefficients(line_eq)

    def nonzero(t):
        t = sp.simplify(t)
        return t.is_number and t != 0

    if nonzero(b):
        var, alpha, beta = "x", -a / b, -c / b
    elif nonzero(a):
        var, alpha, beta = "y", -b / a, -c / a
    else:
        raise undetermined("cannot decide which coordinate to eliminate")
    u, v = (X, Y) if var == "x" else (Y, X)
    expr = sp.together(sp.expand(curve_eq.subs(v, alpha * u + beta)))
    num = sp.expand(sp.numer(expr))
    try:
        poly = sp.Poly(num, u)
    except sp.PolynomialError:
        raise inapplicable("substituted curve is not polynomial")
    if poly.degree() > 2:
        raise inapplicable("substituted equation has degree > 2")
    coeffs = [poly.coeff_monomial(u ** k) for k in (2, 1, 0)]
    return var, tuple(sp.simplify(k) for k in coeffs), (sp.simplify(alpha), sp.simplify(beta))


def real_root_count(poly_expr, var):
    """Number of distinct real roots of a numeric polynomial, or None if not numeric."""
    if poly_expr.free_symbols - {var}:
        return None
    if poly_expr == 0:
        return None
    sols = sp.solveset(poly_expr, var, domain=sp.S.Reals)
    if sols is sp.S.EmptySet:
        return 0
    return len(sols) if isinstance(sols, sp.FiniteSet) else None


ELIMINABLE = CONIC_TYPES + ("Curve", "ConicSection")


def intersection_sets(rep):
    """(set id, line id, curve id, members) for Intersection sets of a line and a conic."""
    out = []
    for obj in rep.objects.values():
        role = obj.attrs.get("role")
        if not role or role[0] != "Intersection" or len(role[1]) != 2:
            continue
        a, b = (rep.find(t) for t in role[1])
        ta, tb = rep.get(a), rep.get(b)
        if ta is None or tb is None:
            continue
        if ta.type == "Line" and tb.type in ELIMINABLE:
            out.append((obj.id, a, b, members(rep, obj.id)))
        elif tb.type == "Line" and ta.type in ELIMINABLE:
            out.append((obj.id, b, a, members(rep, obj.id)))
    return out


def line_curve_links(rep):
    """All (line, curve) pairs linked by intersection, tangency or an intersection count."""
    links = {(l, c) for _, l, c, _ in intersection_sets(rep)}
    for r in rep.relations_of("tangent"):
        a, b = (rep.find(t) for t in r.args)
        if rep.get(a) and rep.get(b) and rep.get(a).type == "Line" and rep.get(b).type in ELIMINABLE:
            links.add((a, b))
    for obj in rep.objects.values():
        role = obj.attrs.get("role")
        if role and role[0] == "NumIntersection":
            a, b = (rep.find(t) for t in role[1])
            oa, ob = rep.get(a), rep.get(b)
            if oa and ob and oa.type == "Line" and ob.type in ELIMINABLE:
                links.add((a, b))
            elif oa and ob and ob.type == "Line" and oa.type in ELIMINABLE:
                links.add((b, a))
    return sorted(links)


def elimination(rep, line, curve):
    for obj in rep.objects.values():
        if obj.type == "Elimination" and obj.attrs.get("role") == ("Elimination", (rep.find(line), rep.find(curve))):
            return obj
    return None


def through_points(rep, line, exclude=()):
    """Points with determined coordinates lying on ``line`` (excluding ``exclude``)."""
    out = []
    for r in rep.relations_of("on"):
        p, l = (rep.find(t) for t in r.args)
        if l == rep.find(line) and p not in exclude and rep.get(p) and rep.get(p).type == "Point" and known_point(rep, p):
            out.append(p)
    return list(dict.fromkeys(out))


def two_point_role(rep, oid):
    """(P, Q) for objects built from two points (segments, lines through two points, vectors)."""
    obj = rep.get(oid)
    role = obj.attrs.get("role") if obj else None
    if role and role[0] in ("LineSegmentOf", "LineOf", "VectorOf") and len(role[1]) == 2:
        p, q = (rep.find(t) for t in role[1])
        if rep.get(p) and rep.get(q) and rep.get(p).type == "Point" and rep.get(q).type == "Point":
            return p, q
    return None


def line_members(rep, oid):
    """A relation with a set of lines holds for each named member (decision D4 of P2-C);
    an unnamed OneOf member stands for one of them and is left to a disjunction."""
    obj = rep.get(oid)
    if obj is not None and obj.type.endswith("Set") and obj.attrs.get("member_type") == "Line":
        return [m for m in members(rep, oid) if not (rep.get(m).term or "").startswith("OneOf(")]
    return [rep.find(oid)]


def foci(rep, curve):
    """Named or anonymous focus points of ``curve`` (Focus set members and *Focus roles)."""
    out = []
    group = single(rep, "Focus", curve)
    if group is not None and rep.get(group).type.endswith("Set"):
        out += members(rep, group)
    elif group is not None:
        out.append(group)
    for role in ("LeftFocus", "RightFocus", "UpperFocus", "LowerFocus"):
        f = find_by_role(rep, role, (curve,), ordered=True)
        if f is not None:
            out.append(f)
    return list(dict.fromkeys(rep.find(f) for f in out))


def segment_or_new(rep, a, b, objects):
    """Id of segment AB, appending a NewObject to ``objects`` when it does not exist yet."""
    from .base import NewObject
    seg = segment(rep, a, b)
    if seg is not None:
        return seg
    key = segment_id(rep.find(a), rep.find(b))
    if not any(o.id == key for o in objects):
        objects.append(NewObject(key, "LineSegment", {"role": ("LineSegmentOf", tuple(sorted((rep.find(a), rep.find(b)))))}))
    return key


def direction(rep, oid):
    """Direction (u, v) of a line, segment or vector, or None."""
    pq = two_point_role(rep, oid)
    if pq:
        (xp, yp), (xq, yq) = coords(rep, pq[0]), coords(rep, pq[1])
        return xq - xp, yq - yp
    eq = rep.equation_of(oid)
    if eq is not None:
        A, B, _ = line_coefficients(rep.evaluate(eq))
        return B, -A
    if rep.has_quantity(oid, "slope"):
        return sp.Integer(1), rep.quantity(oid, "slope")
    return None


# ------------------------------------------------------------- tangency
PENDING = "pending"      # tangent point not settled yet: a derived point whose coordinates are open


def tangent_point(rep, rel):
    """(tangent point, assumption text) of a ``tangent`` relation (D4 of P2-D).

    A point named by ``TangentPoint`` or stated on the curve is the tangent point.
    The candidate point of ``TangentOfPoint(P, G)`` is checked against its
    coordinates when they are known: satisfying G makes it the tangent point,
    violating G makes P an outside point (no tangent point is returned).  When
    neither can be decided, a derived point (a focus, a vertex, ...) is ``PENDING``
    until its coordinates are settled; a free point is taken as the tangent point and
    the reading is returned as an assumption.
    """
    p = rel.data.get("point")
    if not p or rep.get(p) is None or rep.get(p).type != "Point":
        return None, None
    p = rep.find(p)
    line, curve = (rep.find(a) for a in rel.args[:2])
    if rel.data.get("point_status", "stated") == "stated" or rep.relations_of("on", p, curve):
        return p, None
    eq = rep.equation_of(curve)
    if eq is not None and (rep.has_quantity(p, "x") or rep.has_quantity(p, "y")):
        xp, yp = coords(rep, p)
        v = sp.simplify(rep.evaluate(sp.expand(eq.subs({X: xp, Y: yp}, simultaneous=True))))
        if v == 0:
            return p, None
        if not (v.free_symbols - {X, Y}) or holds(sp.Ne(v, 0), rep) is True:
            return None, None
    if rep.get(p).attrs.get("role"):
        return PENDING, None
    return p, f"{p} is taken as the tangent point of {line} on {curve} (TangentOfPoint without PointOnCurve)"


def tangencies(rep, line_types=("Line",)):
    """(line, curve, relation) for tangency relations of a line with a curve, sets of
    lines expanded to their named members."""
    out = []
    for r in rep.relations_of("tangent"):
        a, b = (rep.find(t) for t in r.args[:2])
        for line, curve in ((a, b), (b, a)):
            lo, co = rep.get(line), rep.get(curve)
            if lo is None or co is None or co.type == "Line" or co.type.endswith("Set"):
                continue
            if lo.type in line_types:
                out.append((line, curve, r))
    return out


# ------------------------------------------------------ focal-axis geometry
AXIS_SEGMENT_OPS = {"MajorAxis": "focal", "RealAxis": "focal", "MinorAxis": "conjugate", "ImageinaryAxis": "conjugate"}


def _axis_carriers(rep, curve, which):
    """Ids standing for the focal (or conjugate) axis of ``curve``: the axis segments
    and lines overlapping them, plus the coordinate axis named by the frame."""
    out = set()
    for op, kind in AXIS_SEGMENT_OPS.items():
        if kind != which:
            continue
        seg = single(rep, op, curve)
        if seg is None:
            continue
        out.add(rep.find(seg))
        over = find_by_role(rep, "OverlappingLine", (seg,), ordered=True)
        if over is not None:
            out.add(rep.find(over))
    fr = (rep.get(curve).attrs.get("frame") if rep.get(curve) else None)
    if fr:
        name = ("xAxis" if fr["axis"] == "x" else "yAxis") if which == "focal" else ("yAxis" if fr["axis"] == "x" else "xAxis")
        if rep.find(name) in rep.objects:
            out.add(rep.find(name))
    return out


def carrier_lines(rep, oid):
    """``oid`` and, for a segment PQ, the line LineOf(P, Q) when it exists."""
    oid = rep.find(oid)
    out = [oid]
    pq = two_point_role(rep, oid)
    if pq and rep.get(oid).type == "LineSegment":
        line = find_by_role(rep, "LineOf", pq)
        if line is not None:
            out.append(rep.find(line))
    return out


def perpendicular_to_focal_axis(rep, curve, oid):
    """True when line or segment ``oid`` is known to be perpendicular to the focal axis
    of ``curve``: stated perpendicular to the focal axis (an axis segment, a line
    overlapping it, or the coordinate axis of the frame) or parallel to the conjugate
    axis, or, with a frame, a line x = const (y = const) or inclination pi/2 (0)."""
    focal, conj = _axis_carriers(rep, curve, "focal"), _axis_carriers(rep, curve, "conjugate")
    for line in carrier_lines(rep, oid):
        for kind, targets in (("perpendicular", focal), ("parallel", conj)):
            for r in rep.relations_of(kind):
                a, b = (rep.find(t) for t in r.args[:2])
                if (a == line and b in targets) or (b == line and a in targets):
                    return True
        fr = rep.get(curve).attrs.get("frame")
        if not fr:
            continue
        eq = rep.equation_of(line)
        if eq is not None:
            try:
                A, B, _ = line_coefficients(rep.evaluate(eq))
            except Exception:
                A = B = None
            if A is not None and ((B == 0 and A != 0) if fr["axis"] == "x" else (A == 0 and B != 0)):
                return True
        if rep.has_quantity(line, "inclination"):
            v = rep.evaluate(rep.quantity(line, "inclination"))
            if sp.simplify(v - (sp.pi / 2 if fr["axis"] == "x" else 0)) == 0:
                return True
    return False
