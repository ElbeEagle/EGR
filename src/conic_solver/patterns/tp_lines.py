"""TP 21 (asymptotes) and TP 29 (parabola directrix), each with two execution modes."""
from __future__ import annotations

import sympy as sp

from ..representation.model import X, Y
from .base import Mode, NewObject, Pattern, Update, inapplicable
from .common import curves, frame, line_coefficients, members, single


def _given_asymptotes(rep, g):
    group = single(rep, "Asymptote", g)
    if group is None:
        return []
    return [m for m in members(rep, group) if rep.equation_of(m) is not None]


def asymptote_forward():
    def bind(rep):
        return [{"curve": c} for c in curves(rep, "Hyperbola") if "frame" in rep.get(c).attrs]

    def apply(rep, b):
        g = b["curve"]
        fr = frame(rep, g)
        if _given_asymptotes(rep, g):
            raise inapplicable("asymptote equations already present")
        a, bq = rep.quantity(g, "a"), rep.quantity(g, "b")
        group = single(rep, "Asymptote", g) or f"Asymptote({g})"
        if fr["axis"] == "x":
            eqs = [a * Y - bq * X, a * Y + bq * X]
        else:
            eqs = [bq * Y - a * X, bq * Y + a * X]
        u = Update(note="asymptotes y = ±(b/a)x" if fr["axis"] == "x" else "asymptotes y = ±(a/b)x")
        for i, eq in enumerate(eqs):
            u.objects.append(NewObject(f"{group}#{'+-'[i]}", "Line", {"equation": eq, "role": ("AsymptoteLine", (g,))},
                                       member_of=group))
        return u
    return Mode("construct", "A2G", bind, apply)


def asymptote_constrain():
    def bind(rep):
        out = []
        for g in curves(rep, "Hyperbola"):
            if "frame" in rep.get(g).attrs:
                out += [{"curve": g, "line": m} for m in _given_asymptotes(rep, g)]
        return out

    def apply(rep, b):
        g, line = b["curve"], b["line"]
        fr = frame(rep, g)
        A, B, C = line_coefficients(rep.evaluate(rep.equation_of(line)))
        if C != 0 and C.is_number:
            raise inapplicable("an asymptote of a centred hyperbola passes through the centre")
        if B == 0:
            raise inapplicable("vertical line cannot be an asymptote of an axis-aligned hyperbola")
        a, bq = rep.quantity(g, "a"), rep.quantity(g, "b")
        # slope k = -A/B ; x-axis: k^2 = b^2/a^2 ; y-axis: k^2 = a^2/b^2
        eq = A ** 2 * a ** 2 - B ** 2 * bq ** 2 if fr["axis"] == "x" else A ** 2 * bq ** 2 - B ** 2 * a ** 2
        u = Update(equations=[sp.expand(eq)], note="asymptote slope^2 matches (b/a)^2")
        if C != 0:
            u.equations.append(C)
        return u
    return Mode("constrain", "G2A", bind, apply)


def _directrix_target(rep, g):
    d = single(rep, "Directrix", g)
    if d is not None and rep.get(d).type.endswith("Set"):
        return None
    return d


def directrix_forward():
    def bind(rep):
        return [{"curve": c} for c in curves(rep, "Parabola") if "frame" in rep.get(c).attrs]

    def apply(rep, b):
        g = b["curve"]
        fr = frame(rep, g)
        p = rep.quantity(g, "p")
        coord = X if fr["axis"] == "x" else Y
        eq = coord + fr["dir"] * p / 2
        d = _directrix_target(rep, g)
        u = Update(note=f"directrix {sp.Eq(coord, -fr['dir'] * p / 2)}")
        if d is None:
            u.objects.append(NewObject(f"Directrix({g})", "Line", {"equation": eq, "role": ("Directrix", (g,))}))
        elif rep.equation_of(d) is None:
            u.attrs.append((d, "equation", eq))
        else:
            raise inapplicable("directrix equation already given")
        return u
    return Mode("construct", "A2G", bind, apply)


def directrix_constrain():
    def bind(rep):
        out = []
        for g in curves(rep, "Parabola"):
            d = _directrix_target(rep, g)
            if "frame" in rep.get(g).attrs and d is not None and rep.equation_of(d) is not None:
                out.append({"curve": g, "line": d})
        return out

    def apply(rep, b):
        g, d = b["curve"], b["line"]
        fr = frame(rep, g)
        A, B, C = line_coefficients(rep.evaluate(rep.equation_of(d)))
        lead, other = (A, B) if fr["axis"] == "x" else (B, A)
        if other != 0 or lead == 0:
            raise inapplicable("directrix must be perpendicular to the parabola axis")
        p = rep.quantity(g, "p")
        return Update(equations=[sp.expand(-C / lead + fr["dir"] * p / 2)], note="directrix position = -p/2")
    return Mode("constrain", "G2A", bind, apply)


PATTERNS = [
    Pattern(21, "Hyperbola_Asymptote", [asymptote_forward(), asymptote_constrain()]),
    Pattern(29, "Parabola_Directrix", [directrix_forward(), directrix_constrain()]),
]
