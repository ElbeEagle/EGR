"""TP 18–20: latus rectum of an ellipse, a hyperbola and a parabola (P2-E, D1).

A chord through a focus perpendicular to the focal axis has length 2b^2/a
(ellipse, hyperbola; a is the semi-axis on the focal axis) or 2p (parabola).
Only lengths are recorded: which endpoint lies on which side is not chosen.
"""
from __future__ import annotations

from .base import Mode, Pattern, Update, inapplicable
from .common import carrier_lines, curves, foci, perpendicular_to_focal_axis, segment_or_new, single

KINDS = {18: "Ellipse", 19: "Hyperbola", 20: "Parabola"}


def _length(rep, kind, g):
    if kind == "Parabola":
        if "frame" not in rep.get(g).attrs:
            raise inapplicable("parabola parameter p not established")
        return 2 * rep.quantity(g, "p")
    return 2 * rep.quantity(g, "b") ** 2 / rep.quantity(g, "a")


def _focus_points(rep, g):
    pts = set(foci(rep, g))
    group = single(rep, "Focus", g)
    if group is not None:
        pts.add(rep.find(group))
    return pts


def _on(rep, p, obj):
    return bool(rep.relations_of("on", p, obj))


def _latus_lines(rep, kind, g):
    """(carrier lines, focus on them) for lines/segments through a focus of g that are
    perpendicular to its focal axis."""
    fpts = _focus_points(rep, g)
    out = []
    for obj in sorted(rep.objects.values(), key=lambda o: o.id):
        if obj.type not in ("Line", "LineSegment"):
            continue
        lines = carrier_lines(rep, obj.id)
        through = sorted(f for f in fpts if any(_on(rep, f, l) for l in lines))
        if through and perpendicular_to_focal_axis(rep, g, obj.id):
            out.append((lines, through[0]))
    return out


def _curve_points(rep, g, lines, exclude):
    pts = {rep.find(r.args[0]) for r in rep.relations_of("on")}
    return sorted(p for p in pts if rep.get(p) is not None and rep.get(p).type == "Point" and p not in exclude
                  and _on(rep, p, g) and any(_on(rep, p, l) for l in lines))


def _candidates(rep, kind):
    out = []
    for g in sorted(curves(rep, kind)):
        if kind == "Parabola" and "frame" not in rep.get(g).attrs:
            continue
        out.append(g)
    return out


def chord(kind):
    def bind(rep):
        seen, out = set(), []
        for g in _candidates(rep, kind):
            fpts = _focus_points(rep, g)
            for lines, _ in _latus_lines(rep, kind, g):
                pts = _curve_points(rep, g, lines, fpts)
                if len(pts) == 2 and (g, tuple(pts)) not in seen:
                    seen.add((g, tuple(pts)))
                    out.append({"curve": g, "a": pts[0], "b": pts[1]})
        return out

    def apply(rep, b):
        u = Update(note="latus rectum |AB| = " + ("2p" if kind == "Parabola" else "2b^2/a"))
        seg = segment_or_new(rep, b["a"], b["b"], u.objects)
        u.definitions[rep.quantity(seg, "len")] = _length(rep, kind, b["curve"])
        return u
    return Mode("chord", "G2A", bind, apply)


def half(kind):
    def bind(rep):
        seen, out = set(), []
        for g in _candidates(rep, kind):
            fpts = _focus_points(rep, g)
            for lines, f in _latus_lines(rep, kind, g):
                if rep.get(f).type != "Point":
                    continue                       # the focus set itself: no segment PF
                for p in _curve_points(rep, g, lines, fpts):
                    if (g, p, f) not in seen:
                        seen.add((g, p, f))
                        out.append({"curve": g, "point": p, "focus": f})
        return out

    def apply(rep, b):
        u = Update(note="half latus rectum |PF| = " + ("p" if kind == "Parabola" else "b^2/a"))
        seg = segment_or_new(rep, b["point"], b["focus"], u.objects)
        u.definitions[rep.quantity(seg, "len")] = _length(rep, kind, b["curve"]) / 2
        return u
    return Mode("half", "G2A", bind, apply)


PATTERNS = [
    Pattern(18, "Ellipse_Latus_Rectum", [chord("Ellipse"), half("Ellipse")]),
    Pattern(19, "Hyperbola_Latus_Rectum", [chord("Hyperbola"), half("Hyperbola")]),
    Pattern(20, "Parabola_Latus_Rectum", [chord("Parabola"), half("Parabola")]),
]
