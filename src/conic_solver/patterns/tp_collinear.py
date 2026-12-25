"""Collinearity condition (TP 62): three points on one line, a length ratio along a
line, and parallel lines / segments / vectors.

A vector equation stated in the problem (VectorOf(P,R) = λ·VectorOf(R,Q)) is already
expanded into coordinate equations in R_0 (decision D1); this pattern handles the
collinearity that the problem states without a vector equation.  A length ratio
|PR| = λ|RQ| becomes PR = λ·RQ only when R is known to lie between P and Q
(decision D2); otherwise the instance is undetermined.
"""
from __future__ import annotations

import sympy as sp

from ..representation.model import X, Y
from .base import Mode, Pattern, Rejection, Update, undetermined
from .common import coords, holds, line_coefficients, members, single, two_point_role

INTERIOR_FOCUS = ("Ellipse", "Parabola")
BRANCH_FOCUS = {"RightPart": "RightFocus", "LeftPart": "LeftFocus",
                "UpperPart": "UpperFocus", "LowerPart": "LowerFocus"}


def _points_on(rep, oid):
    out = []
    for r in rep.relations_of("on", None, oid):
        p = rep.find(r.args[0])
        if rep.get(p) is not None and rep.get(p).type in ("Point", "Origin"):
            out.append(p)
    return list(dict.fromkeys(out))


def _lines_through(rep, *points):
    sets = [{rep.find(r.args[1]) for r in rep.relations_of("on", p)} for p in points]
    common = set.intersection(*sets) if sets else set()
    return [l for l in sorted(common) if rep.get(l) is not None and rep.get(l).type in ("Line", "LineSegment")]


def _cross(rep, p, q, r):
    (xp, yp), (xq, yq), (xr, yr) = coords(rep, p), coords(rep, q), coords(rep, r)
    return sp.expand((xq - xp) * (yr - yp) - (yq - yp) * (xr - xp))


# ------------------------------------------------------------------ three points
def three_points():
    def bind(rep):
        out = []
        for obj in rep.objects.values():
            if obj.type not in ("Line", "LineSegment") or rep.equation_of(obj.id) is not None:
                continue
            base = two_point_role(rep, obj.id)
            if base is None:
                continue
            for r in _points_on(rep, obj.id):
                if r not in base:
                    out.append({"line": obj.id, "p": base[0], "q": base[1], "r": r})
        return out

    def apply(rep, b):
        return Update(equations=[_cross(rep, b["p"], b["q"], b["r"])],
                      note=f"{b['r']} on line {b['p']}{b['q']}: (Q-P) x (R-P) = 0")
    return Mode("three_points", "G2A", bind, apply)


# ------------------------------------------------------------------ length ratio
def _segment_pair(rep, expr):
    """(P, R, Q, λ) for a constraint α·|PR| + β·|RQ| = 0 with λ = -β/α > 0."""
    lens = [s for s in expr.free_symbols if s in rep.qinfo and rep.qinfo[s][1] == "len"]
    if len(lens) != 2:
        return None
    a, b = (expr.coeff(s) for s in lens)
    if sp.expand(expr - a * lens[0] - b * lens[1]) != 0 or a == 0 or b == 0:
        return None
    segs = [two_point_role(rep, rep.qinfo[s][0]) for s in lens]
    if not all(segs):
        return None
    common = set(segs[0]) & set(segs[1])
    if len(common) != 1:
        return None
    r = next(iter(common))
    p = next(t for t in segs[0] if t != r)
    q = next(t for t in segs[1] if t != r)
    lam = sp.simplify(-b / a)
    return p, r, q, lam


def _between(rep, p, r, q):
    """True when R is known to lie strictly between P and Q (decision D2)."""
    for seg in _lines_through(rep, p, q):
        role = rep.get(seg).attrs.get("role")
        if rep.get(seg).type == "LineSegment" and role and set(role[1]) == {p, q} \
                and rep.relations_of("on", r, seg):
            return True
    if not _lines_through(rep, p, q, r):
        return False
    for g in [o.id for o in rep.objects.values() if o.type in INTERIOR_FOCUS]:
        focus = single(rep, "Focus", g)
        foci = members(rep, focus) if focus and rep.get(focus).type.endswith("Set") else [focus]
        if r in foci and rep.relations_of("on", p, g) and rep.relations_of("on", q, g):
            return True
    for part in rep.objects.values():          # same hyperbola branch, focus on that side
        role = part.attrs.get("role")
        if role and role[0] in BRANCH_FOCUS and rep.relations_of("on", p, part.id) \
                and rep.relations_of("on", q, part.id):
            g = rep.find(role[1][0] if isinstance(role[1], tuple) else role[1])
            if r == single(rep, BRANCH_FOCUS[role[0]], g):
                return True
    return False


def ratio():
    def bind(rep):
        out = []
        for c in rep.equations():               # the stated ratio, before lengths get values
            found = _segment_pair(rep, c.expr)
            if found:
                p, r, q, lam = found
                out.append({"p": p, "r": r, "q": q, "lam": lam, "eq": str(c.expr)})
        return out

    def apply(rep, b):
        p, r, q, lam = b["p"], b["r"], b["q"], b["lam"]
        if not _between(rep, p, r, q):
            raise undetermined(f"cannot establish that {r} lies between {p} and {q}")
        (xp, yp), (xr, yr), (xq, yq) = coords(rep, p), coords(rep, r), coords(rep, q)
        return Update(equations=[sp.expand(xr - xp - lam * (xq - xr)), sp.expand(yr - yp - lam * (yq - yr))],
                      note=f"|{p}{r}| = {lam}|{r}{q}| with {r} between: vector {p}{r} = {lam} {r}{q}")
    return Mode("ratio", "G2A", bind, apply)


# ------------------------------------------------------------------ parallel
def _direction(rep, oid):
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


def _alternatives(rep, oid):
    """An unnamed member OneOf(S) stands for one of the members of S that have a direction."""
    if _direction(rep, oid) is not None:
        return [oid]
    obj = rep.get(oid)
    if obj is None or not (obj.term or "").startswith("OneOf("):
        return [oid]
    for group in rep.objects.values():
        if group.type.endswith("Set") and oid in members(rep, group.id):
            alts = [m for m in members(rep, group.id) if m != oid and _direction(rep, m) is not None]
            return alts or [oid]
    return [oid]


def parallel():
    def bind(rep):
        return [{"a": rep.find(r.args[0]), "b": rep.find(r.args[1])} for r in rep.relations_of("parallel")
                if len(r.args) == 2]

    def apply(rep, b):
        a, c = b["a"], b["b"]
        if rep.has_quantity(a, "slope") and rep.has_quantity(c, "slope"):
            return Update(equations=[rep.quantity(a, "slope") - rep.quantity(c, "slope")],
                          note="parallel lines: k1 = k2")
        branches = []
        for a2 in _alternatives(rep, a):
            for c2 in _alternatives(rep, c):
                da, dc = _direction(rep, a2), _direction(rep, c2)
                if da is None or dc is None:
                    raise undetermined("direction of a parallel object is not available yet")
                e = sp.expand(rep.evaluate(da[0] * dc[1] - da[1] * dc[0]))
                if holds(sp.Ne(e, 0), rep) is not True:     # drop members that cannot be parallel
                    branches.append(e)
        if not branches:
            raise Rejection("conflict", "no member can be parallel")
        if len(branches) == 1:
            return Update(equations=branches, note="parallel: u1 v2 - v1 u2 = 0")
        return Update(disjunctions=[[[sp.Eq(e, 0)] for e in branches]],
                      note="parallel to one member: (u1 v2 - v1 u2 = 0) for one of them")
    return Mode("parallel", "G2A", bind, apply)


PATTERNS = [Pattern(62, "Vector_Collinear_Condition", [three_points(), ratio(), parallel()])]
