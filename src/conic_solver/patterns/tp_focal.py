"""TP 0–2 (curve definitions) and TP 17 (parabola focal radius)."""
from __future__ import annotations

import sympy as sp

from .base import Mode, NewObject, Pattern, Update, inapplicable
from .common import curves, distance_measure, frame, members, points_on, segment, single


def _foci(rep, g):
    group = single(rep, "Focus", g)
    pts = members(rep, group) if group and rep.get(group).type.endswith("Set") else []
    for op in ("LeftFocus", "RightFocus", "UpperFocus", "LowerFocus"):
        f = single(rep, op, g)
        if f is not None and f not in pts:
            pts.append(f)
    return pts


def _segment_or_new(rep, a, b, u):
    s = segment(rep, a, b)
    if s is None:
        s = f"LineSegmentOf({','.join(sorted((a, b)))})"
        u.objects.append(NewObject(s, "LineSegment", {"role": ("LineSegmentOf", (a, b))}))
    return s


def definition(kind, tp):
    def bind(rep):
        out = []
        for g in curves(rep, kind):
            foci = _foci(rep, g)
            if len(foci) != 2:
                continue
            for p in points_on(rep, g):
                if p in foci:
                    continue
                if segment(rep, p, foci[0]) or segment(rep, p, foci[1]):
                    out.append({"curve": g, "point": p, "f1": foci[0], "f2": foci[1]})
        return out

    def apply(rep, b):
        g, p, f1, f2 = b["curve"], b["point"], b["f1"], b["f2"]
        u = Update()
        s1, s2 = _segment_or_new(rep, p, f1, u), _segment_or_new(rep, p, f2, u)
        l1, l2, a = rep.quantity(s1, "len"), rep.quantity(s2, "len"), rep.quantity(g, "a")
        if kind == "Ellipse":
            u.equations.append(l1 + l2 - 2 * a)
            u.note = "|PF1| + |PF2| = 2a"
        else:
            u.equations.append(sp.expand((l1 - l2) ** 2 - 4 * a ** 2))
            c = rep.quantity(g, "c")
            u.inequalities += [sp.Ge(l1, c - a), sp.Ge(l2, c - a)]
            u.note = "||PF1| - |PF2|| = 2a, |PFi| >= c - a"
        return u
    return Mode("relate", "G2A", bind, apply)


def parabola_definition():
    def bind(rep):
        out = []
        for g in curves(rep, "Parabola"):
            f, d = single(rep, "Focus", g), single(rep, "Directrix", g)
            if f is None or d is None:
                continue
            for p in points_on(rep, g):
                if p != f and segment(rep, p, f):
                    out.append({"curve": g, "point": p, "focus": f, "directrix": d})
        return out

    def apply(rep, b):
        p, f, d = b["point"], b["focus"], b["directrix"]
        u = Update(note="|PF| = distance(P, directrix)")
        m = distance_measure(rep, p, d)
        if m is None:
            m = f"Distance({p},{d})"
            u.objects.append(NewObject(m, "Measure", {"role": ("Distance", (p, d))}))
        u.equations.append(rep.quantity(segment(rep, p, f), "len") - rep.quantity(m, "dist"))
        return u
    return Mode("relate", "G2G", bind, apply)


def parabola_focal_radius():
    def bind(rep):
        out = []
        for g in curves(rep, "Parabola"):
            if "frame" not in rep.get(g).attrs:
                continue
            f = single(rep, "Focus", g)
            for p in points_on(rep, g):
                if f is not None and p != f and segment(rep, p, f):
                    out.append({"curve": g, "point": p, "focus": f})
        return out

    def apply(rep, b):
        g, p, f = b["curve"], b["point"], b["focus"]
        fr = frame(rep, g)
        u_coord = rep.quantity(p, fr["axis"])
        radius = fr["dir"] * u_coord + rep.quantity(g, "p") / 2
        return Update(definitions={rep.quantity(segment(rep, p, f), "len"): radius},
                      note="|PF| = u + p/2")
    return Mode("relate", "G2A", bind, apply)


PATTERNS = [
    Pattern(0, "Ellipse_Definition", [definition("Ellipse", 0)]),
    Pattern(1, "Hyperbola_Definition", [definition("Hyperbola", 1)]),
    Pattern(2, "Parabola_Definition", [parabola_definition()]),
    Pattern(17, "Parabola_Focal_Radius", [parabola_focal_radius()]),
]
