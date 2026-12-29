"""TP 21 (asymptotes), 22–24 (asymptote properties, P2-E) and TP 29 (parabola directrix)."""
from __future__ import annotations

import sympy as sp

from ..representation.model import X, Y
from .base import Mode, NewObject, Pattern, Update, inapplicable
from .common import (STANDARD_POSITION, common_asymptote_source, curves, focal_axis, foci, frame, holds,
                     line_coefficients, members, segment_or_new, single)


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


# ------------------------------------------------------------------ TP 22
def _asymptotes(rep, g):
    """Ids standing for an asymptote of g: the set and its members."""
    group = single(rep, "Asymptote", g)
    if group is None:
        return set()
    return {rep.find(group)} | set(members(rep, group))


def _focus_ids(rep, g):
    out = set(foci(rep, g))
    group = single(rep, "Focus", g)
    if group is not None:
        out.add(rep.find(group))
    return out


def focus_asymptote_distance():
    """Distance(F, l) with F a focus and l an asymptote of hyperbola G: d = b."""
    def bind(rep):
        out = []
        for g in sorted(curves(rep, "Hyperbola")):
            fs, asym = _focus_ids(rep, g), _asymptotes(rep, g)
            for obj in sorted(rep.objects.values(), key=lambda o: o.id):
                role = obj.attrs.get("role")
                if not role or role[0] != "Distance" or len(role[1]) != 2:
                    continue
                p, l = (rep.find(a) for a in role[1])
                if p in fs and l in asym:
                    out.append({"curve": g, "measure": obj.id})
        return out

    def apply(rep, b):
        return Update(definitions={rep.quantity(b["measure"], "dist"): rep.quantity(b["curve"], "b")},
                      note="distance from a focus to an asymptote = b")
    return Mode("distance", "G2A", bind, apply)


def focus_asymptote_foot():
    """M = FootPoint(l, m), m an asymptote of G, a focus F of G on l: |FM| = b."""
    def bind(rep):
        out = []
        for g in sorted(curves(rep, "Hyperbola")):
            fs, asym = [f for f in foci(rep, g) if rep.get(f).type == "Point"], _asymptotes(rep, g)
            for obj in sorted(rep.objects.values(), key=lambda o: o.id):
                role = obj.attrs.get("role")
                if obj.type != "Point" or not role or role[0] != "FootPoint" or len(role[1]) != 2:
                    continue
                l1, l2 = (rep.find(a) for a in role[1])
                for perp, asy in ((l1, l2), (l2, l1)):
                    if asy not in asym or perp in asym:
                        continue
                    for f in sorted(fs):
                        if rep.relations_of("on", f, perp):
                            out.append({"curve": g, "foot": obj.id, "focus": f})
        return out

    def apply(rep, b):
        u = Update(note="|FM| = b: foot of the perpendicular from a focus to an asymptote")
        seg = segment_or_new(rep, b["focus"], b["foot"], u.objects)
        u.definitions[rep.quantity(seg, "len")] = rep.quantity(b["curve"], "b")
        return u
    return Mode("foot", "G2A", bind, apply)


# ------------------------------------------------------------------ TP 23
def common_asymptote_family():
    def bind(rep):
        return [{"curve": g} for g in sorted(curves(rep, "Hyperbola"))
                if rep.equation_of(g) is None and common_asymptote_source(rep, g) is not None]

    def apply(rep, b):
        g = b["curve"]
        form, position = common_asymptote_source(rep, g)
        lam = rep.quantity(g, "lam")
        u = Update(attrs=[(g, "equation", form - lam)], inequalities=[sp.Ne(lam, 0)],
                   note=f"common-asymptote family {form} = lambda")
        axis = focal_axis(rep, g)
        if axis is not None:
            cx = sp.Poly(form, X, Y).coeff_monomial(X ** 2)
            sgn = sp.sign(cx) if axis == "x" else -sp.sign(cx)
            u.inequalities.append(sp.Gt(sgn * lam, 0))
        if position:
            u.assumptions.append(STANDARD_POSITION.format(g=g))
        return u
    return Mode("construct", "A2G", bind, apply)


# ------------------------------------------------------------------ TP 24
def _perpendicular_asymptotes(rep, g):
    group = single(rep, "Asymptote", g)
    if group is None:
        return False
    ms = set(members(rep, group))
    for r in rep.relations_of("perpendicular"):
        a, c = (rep.find(t) for t in r.args[:2])
        if a != c and a in ms and c in ms:
            return True
    return False


def _established_equal_axes(rep, g):
    if not (rep.has_quantity(g, "a") and rep.has_quantity(g, "b")):
        return False
    d = rep.quantity(g, "a") - rep.quantity(g, "b")
    if sp.simplify(rep.evaluate(d)) == 0:
        return True
    de = rep.evaluate(d)
    for c in rep.equations():
        ce = rep.evaluate(c.expr)
        if not ce.free_symbols or not ce.free_symbols <= de.free_symbols:
            continue
        r = sp.simplify(ce / de)
        if r.is_number and r != 0:
            return True
    return False


def _established_root2(rep, g):
    return rep.has_quantity(g, "e") and sp.simplify(rep.evaluate(rep.quantity(g, "e")) - sp.sqrt(2)) == 0


def equal_axis_perpendicular():
    def bind(rep):
        return [{"curve": g} for g in sorted(curves(rep, "Hyperbola")) if _perpendicular_asymptotes(rep, g)]

    def apply(rep, b):
        g = b["curve"]
        a, bq, e = (rep.quantity(g, k) for k in ("a", "b", "e"))
        return Update(equations=[a - bq, e - sp.sqrt(2)], note="perpendicular asymptotes: a = b, e = sqrt(2)")
    return Mode("perpendicular", "G2A", bind, apply)


def equal_axis_relate():
    def bind(rep):
        out = []
        for g in sorted(curves(rep, "Hyperbola")):
            ab, e2 = _established_equal_axes(rep, g), _established_root2(rep, g)
            if (ab and rep.has_quantity(g, "e") and not e2) or (e2 and rep.has_quantity(g, "a")
                                                                 and rep.has_quantity(g, "b") and not ab):
                out.append({"curve": g})
        return out

    def apply(rep, b):
        g = b["curve"]
        a, bq, e = (rep.quantity(g, k) for k in ("a", "b", "e"))
        return Update(equations=[a - bq, e - sp.sqrt(2)], note="equal-axis hyperbola: a = b <=> e = sqrt(2)")
    return Mode("relate", "A2A", bind, apply)


PATTERNS = [
    Pattern(21, "Hyperbola_Asymptote", [asymptote_forward(), asymptote_constrain()]),
    Pattern(22, "Hyperbola_Focus_To_Asymptote_Distance", [focus_asymptote_distance(), focus_asymptote_foot()]),
    Pattern(23, "Hyperbola_Common_Asymptote_System", [common_asymptote_family()]),
    Pattern(24, "Hyperbola_Equal_Axis", [equal_axis_perpendicular(), equal_axis_relate()]),
    Pattern(29, "Parabola_Directrix", [directrix_forward(), directrix_constrain()]),
]
