"""Triangle metrics: Pythagoras (49), law of cosines (47), area formulas (56, 57, 58),
focal-triangle formulas (30, 31, 32) and the triangle midline (68).

Sides are the existing ``len[LineSegmentOf(..)]`` quantities and angles the
``angle[Angle(..)]`` quantities; a side a step needs but that has not appeared yet
is created by the step itself (decision D5 of P2-C).
"""
from __future__ import annotations

import itertools

import sympy as sp

from .base import Mode, NewObject, Pattern, Rejection, Update
from .common import coords, distance_measure, find_by_role, foci, segment_or_new, two_point_role


def _len(rep, a, b, objs):
    return rep.quantity(segment_or_new(rep, a, b, objs), "len")


def _angles(rep):
    """(angle id, A, P, B) for angle objects ∠APB with vertex P."""
    out = []
    for obj in rep.objects.values():
        role = obj.attrs.get("role")
        if obj.type == "Angle" and role and role[0] == "AngleOf" and len(role[1]) == 3:
            a, p, b = (rep.find(t) for t in role[1])
            out.append((obj.id, a, p, b))
    return out


def _triangles(rep, attr):
    """(triangle id, (A, B, C)) for triangles that carry quantity ``attr`` (area / perimeter)."""
    out = []
    for obj in rep.objects.values():
        role = obj.attrs.get("role")
        if role and role[0] == "TriangleOf" and len(role[1]) == 3 and rep.has_quantity(obj.id, attr):
            out.append((obj.id, tuple(rep.find(t) for t in role[1])))
    return out


def _angle_at(rep, p, a, b):
    """The angle quantity of ∠APB if that angle object exists."""
    for aid, x, v, y in _angles(rep):
        if v == p and {x, y} == {a, b}:
            return rep.quantity(aid, "angle")
    return None


# ------------------------------------------------------------------ TP 49
def _right_angles(rep):
    """(P, A, B) with a stated right angle ∠APB."""
    out = []
    for r in rep.relations_of("perpendicular"):
        pq = [two_point_role(rep, rep.find(t)) for t in r.args]
        if all(pq):
            common = set(pq[0]) & set(pq[1])
            if len(common) == 1:
                p = next(iter(common))
                a = next(t for t in pq[0] if t != p)
                b = next(t for t in pq[1] if t != p)
                out.append((p, a, b))
    for aid, a, p, b in _angles(rep):
        q = rep.quantity(aid, "angle")
        if rep.is_determined(q) and sp.simplify(rep.evaluate(q) - sp.pi / 2) == 0:
            out.append((p, a, b))
    for obj in rep.objects.values():
        role = obj.attrs.get("role")
        if role and role[0] == "DotProduct" and rep.has_quantity(obj.id, "dot"):
            d = rep.quantity(obj.id, "dot")
            vs = [two_point_role(rep, rep.find(t)) for t in role[1]]
            if rep.is_determined(d) and rep.evaluate(d) == 0 and all(vs) and vs[0][0] == vs[1][0]:
                out.append((vs[0][0], vs[0][1], vs[1][1]))
    return list(dict.fromkeys(out))


def pythagoras():
    def bind(rep):
        return [{"p": p, "a": a, "b": b} for p, a, b in _right_angles(rep)]

    def apply(rep, b):
        objs = []
        m, n, d = _len(rep, b["p"], b["a"], objs), _len(rep, b["p"], b["b"], objs), _len(rep, b["a"], b["b"], objs)
        return Update(objects=objs, equations=[m ** 2 + n ** 2 - d ** 2],
                      note=f"right angle at {b['p']}: |{b['p']}{b['a']}|^2 + |{b['p']}{b['b']}|^2 = |{b['a']}{b['b']}|^2")
    return Mode("right_angle", "G2A", bind, apply)


# ------------------------------------------------------------------ TP 47
def _angle_key(a, p, b):
    x, y = sorted((a, b))
    return f"Angle({x},{p},{y})"


def cosine_law():
    def bind(rep):
        out = [{"angle": aid, "p": p, "a": a, "b": b} for aid, a, p, b in _angles(rep)]
        for tri, verts in _triangles(rep, "area") + _triangles(rep, "perimeter"):
            for p in verts:                   # a triangle whose angle at p has not appeared (D5)
                a, c = (v for v in verts if v != p)
                if _angle_at(rep, p, a, c) is None:
                    out.append({"angle": _angle_key(a, p, c), "p": p, "a": a, "b": c, "new": True})
        return out

    def apply(rep, b):
        objs = []
        if b.get("new") and rep.get(b["angle"]) is None:
            objs.append(NewObject(b["angle"], "Angle", {"role": ("AngleOf", (b["a"], b["p"], b["b"]))}))
        m, n, d = _len(rep, b["p"], b["a"], objs), _len(rep, b["p"], b["b"], objs), _len(rep, b["a"], b["b"], objs)
        theta = rep.quantity(b["angle"], "angle")
        return Update(objects=objs, equations=[sp.expand(d ** 2 - m ** 2 - n ** 2 + 2 * m * n * sp.cos(theta))],
                      note=f"law of cosines at {b['p']}")
    return Mode("cosine", "G2A", bind, apply)


# ------------------------------------------------------------------ TP 57
def sine_area():
    def bind(rep):
        out = []
        right = {(p, frozenset((a, c))) for p, a, c in _right_angles(rep)}
        for tri, verts in _triangles(rep, "area"):
            for p in verts:
                a, c = (v for v in verts if v != p)
                if _angle_at(rep, p, a, c) is not None or (p, frozenset((a, c))) in right:
                    out.append({"tri": tri, "p": p, "a": a, "b": c})
        return out

    def apply(rep, b):
        objs = []
        theta = _angle_at(rep, b["p"], b["a"], b["b"])
        if theta is None:
            theta = sp.pi / 2                 # a stated right angle without an angle object
        m, n = _len(rep, b["p"], b["a"], objs), _len(rep, b["p"], b["b"], objs)
        return Update(objects=objs, definitions={rep.quantity(b["tri"], "area"): m * n * sp.sin(theta) / 2},
                      note=f"S = 1/2 |{b['p']}{b['a']}||{b['p']}{b['b']}| sin θ")
    return Mode("sine", "G2A", bind, apply)


# ------------------------------------------------------------------ TP 56
def _axis_parallel_base(rep, a, c):
    """'x' when A, C share the abscissa (vertical base), 'y' when they share the ordinate."""
    # called from bind(): read-only, so only coordinate symbols that already exist are compared
    for attr in ("x", "y"):
        if rep.has_quantity(a, attr) and rep.has_quantity(c, attr) and \
                sp.simplify(rep.evaluate(rep.quantity(a, attr) - rep.quantity(c, attr))) == 0:
            return attr
    return None


def base_height():
    def bind(rep):
        out = []
        for tri, verts in _triangles(rep, "area"):
            for p in verts:
                a, c = (v for v in verts if v != p)
                axis = _axis_parallel_base(rep, a, c)
                line = find_by_role(rep, "LineOf", (a, c))
                dist = distance_measure(rep, p, line) if line else None
                if axis or dist:
                    out.append({"tri": tri, "p": p, "a": a, "b": c, "axis": axis, "dist": dist})
        return out

    def apply(rep, b):
        (xp, yp), (xa, ya), (xc, yc) = coords(rep, b["p"]), coords(rep, b["a"]), coords(rep, b["b"])
        objs = []
        base = _len(rep, b["a"], b["b"], objs)
        if b["axis"] == "x":           # vertical base x = x_A: height is the horizontal distance
            height = sp.Abs(xp - xa)
        elif b["axis"] == "y":         # horizontal base y = y_A
            height = sp.Abs(yp - ya)
        else:
            height = rep.quantity(b["dist"], "dist")
        return Update(objects=objs, definitions={rep.quantity(b["tri"], "area"): base * height / 2},
                      note="S = 1/2 base * height" + (" (axis-parallel base)" if b["axis"] else ""))
    return Mode("base_height", "G2A", bind, apply)


# ------------------------------------------------------------------ TP 58
def coordinate_area():
    def bind(rep):
        out = []
        for tri, verts in _triangles(rep, "area"):
            if all(rep.has_quantity(v, "x") and rep.has_quantity(v, "y") for v in verts):
                out.append({"tri": tri, "v": verts})
        return out

    def apply(rep, b):
        (x1, y1), (x2, y2), (x3, y3) = (coords(rep, v) for v in b["v"])
        det = (x2 - x1) * (y3 - y1) - (x3 - x1) * (y2 - y1)
        val = rep.evaluate(det)
        if not getattr(val, "free_symbols", set()) and sp.simplify(val) == 0:
            raise Rejection("conflict", "the three vertices are collinear")
        return Update(definitions={rep.quantity(b["tri"], "area"): sp.Abs(det) / 2},
                      note="S = 1/2 |(x2-x1)(y3-y1) - (x3-x1)(y2-y1)|")
    return Mode("coordinates", "G2A", bind, apply)


# ------------------------------------------------------------------ TP 30 / 31 / 32
def _focal_triangles(rep, curve_type, attr):
    out = []
    for g in (o.id for o in rep.objects.values() if o.type == curve_type):
        if "frame" not in rep.get(g).attrs:
            continue
        fs = foci(rep, g)
        if len(fs) < 2:
            continue
        for tri, verts in _triangles(rep, attr):
            rest = [v for v in verts if v not in fs]
            if len(rest) == 1 and len(set(verts) & set(fs)) == 2 and rep.relations_of("on", rest[0], g):
                f1, f2 = (v for v in verts if v in fs)
                out.append({"curve": g, "tri": tri, "p": rest[0], "f1": f1, "f2": f2})
    return out


def focal_area(tp):
    curve_type = "Ellipse" if tp == 30 else "Hyperbola"

    def bind(rep):
        return [b for b in _focal_triangles(rep, curve_type, "area")
                if _angle_at(rep, b["p"], b["f1"], b["f2"]) is not None]

    def apply(rep, b):
        theta = _angle_at(rep, b["p"], b["f1"], b["f2"])
        b2 = rep.quantity(b["curve"], "b") ** 2
        area = b2 * sp.tan(theta / 2) if tp == 30 else b2 / sp.tan(theta / 2)
        return Update(definitions={rep.quantity(b["tri"], "area"): area},
                      note="S = b^2 tan(θ/2)" if tp == 30 else "S = b^2 cot(θ/2)")
    return Mode("ellipse_focal" if tp == 30 else "hyperbola_focal", "G2A", bind, apply)


def focal_perimeter():
    def bind(rep):
        return _focal_triangles(rep, "Ellipse", "perimeter")

    def apply(rep, b):
        g = b["curve"]
        return Update(definitions={rep.quantity(b["tri"], "perimeter"): 2 * rep.quantity(g, "a") + 2 * rep.quantity(g, "c")},
                      note="perimeter of PF1F2 = 2a + 2c")
    return Mode("ellipse_perimeter", "G2A", bind, apply)


# ------------------------------------------------------------------ TP 68
def _midpoints(rep):
    """(M, P, Q) for M the midpoint of PQ: by role, or verified from coordinates (D6)."""
    out = []
    pts = [o.id for o in rep.objects.values() if o.type in ("Point", "Origin")]
    for m in pts:
        role = rep.get(m).attrs.get("role")
        if role and role[0] == "MidPoint":
            pq = two_point_role(rep, rep.find(role[1][0]))
            if pq:
                out.append((m, pq[0], pq[1]))
    located = [p for p in pts if rep.has_quantity(p, "x") and rep.has_quantity(p, "y")]
    for m in located:
        xm, ym = (rep.evaluate(t) for t in coords(rep, m))
        for p, q in itertools.combinations([t for t in located if t != m], 2):
            (xp, yp), (xq, yq) = (tuple(rep.evaluate(t) for t in coords(rep, u)) for u in (p, q))
            dx, dy = sp.simplify(2 * xm - xp - xq), sp.simplify(2 * ym - yp - yq)
            same = sp.simplify(xp - xq) == 0 and sp.simplify(yp - yq) == 0
            if dx == 0 and dy == 0 and not same:
                out.append((m, p, q))
    return list(dict.fromkeys(out))


def _centre_midlines(rep, mids):
    """Centre O of a central conic in standard position is the midpoint of its foci F, F':
    with N the midpoint of PF, |ON| = |PF'|/2 (F' created if it is not an object yet)."""
    out = []
    for g in (o.id for o in rep.objects.values() if o.type in ("Ellipse", "Hyperbola")):
        fr = rep.get(g).attrs.get("frame")
        if not fr or tuple(fr.get("center", (0, 0))) != (0, 0):
            continue
        fs = foci(rep, g)
        group = rep.find(f"Focus({g})")
        centres = [o.id for o in rep.objects.values() if o.type in ("Point", "Origin")
                   and rep.has_quantity(o.id, "x") and rep.has_quantity(o.id, "y")
                   and rep.evaluate(rep.quantity(o.id, "x")) == 0 and rep.evaluate(rep.quantity(o.id, "y")) == 0]
        for o in centres:
            for n, p, q in mids:
                for f, pt in ((p, q), (q, p)):
                    if f not in fs or pt in fs:
                        continue
                    others = [t for t in fs if t != f]
                    other = others[0] if others else f"OtherFocus({g},{f})"
                    seg = find_by_role(rep, "LineSegmentOf", (o, n))
                    if seg is not None and rep.has_quantity(seg, "len") and group in rep.objects:
                        out.append({"m": o, "n": n, "b": other, "c": pt, "seg": seg, "other_focus": True,
                                    "curve": g, "focus": f, "group": group})
    return out


def midline():
    def bind(rep):
        out = []
        mids = _midpoints(rep)
        for (m, p1, q1), (n, p2, q2) in itertools.permutations(mids, 2):
            if m == n:
                continue
            common = {p1, q1} & {p2, q2}
            if len(common) != 1:
                continue
            a = next(iter(common))
            b_ = next(t for t in (p1, q1) if t != a)
            c = next(t for t in (p2, q2) if t != a)
            seg = find_by_role(rep, "LineSegmentOf", (m, n))
            if seg is not None and rep.has_quantity(seg, "len") and m < n:
                out.append({"m": m, "n": n, "b": b_, "c": c, "seg": seg})
        out += _centre_midlines(rep, mids)
        return out

    def apply(rep, b):
        objs, eqs = [], []
        other = b["b"]
        if b.get("other_focus"):              # O is the midpoint of the two foci F, F'
            if rep.get(other) is None:
                objs.append(NewObject(other, "Point", {"role": ("OtherFocus", (b["curve"], b["focus"]))},
                                      member_of=b["group"]))
            (xo, yo), (xf, yf), (xg, yg) = (coords(rep, t) for t in (b["m"], b["focus"], other))
            eqs += [2 * xo - xf - xg, 2 * yo - yf - yg]
        bc = _len(rep, other, b["c"], objs)
        return Update(objects=objs, equations=eqs + [2 * rep.quantity(b["seg"], "len") - bc],
                      note=f"midline {b['m']}{b['n']} = |{other}{b['c']}|/2")
    return Mode("midline", "G2A", bind, apply)


PATTERNS = [
    Pattern(30, "Ellipse_Focal_Triangle_Area", [focal_area(30)]),
    Pattern(31, "Hyperbola_Focal_Triangle_Area", [focal_area(31)]),
    Pattern(32, "Ellipse_Focal_Triangle_Perimeter", [focal_perimeter()]),
    Pattern(47, "Cosine_Law", [cosine_law()]),
    Pattern(49, "Pythagorean_Theorem", [pythagoras()]),
    Pattern(56, "Triangle_Area_Formula", [base_height()]),
    Pattern(57, "Triangle_Area_With_Sin", [sine_area()]),
    Pattern(58, "Triangle_Area_Coordinate", [coordinate_area()]),
    Pattern(68, "Triangle_Midline_Theorem", [midline()]),
]
