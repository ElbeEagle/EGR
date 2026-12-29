"""TP 11–13: parameter relations and eccentricity; TP 77: homogenisation."""
from __future__ import annotations

import sympy as sp

from ..representation.model import X, Y
from .base import Mode, Pattern, Update, inapplicable
from .common import curves


def _param_curves(rep, kind, needed=2):
    out = []
    for c in curves(rep, kind):
        known = sum(rep.has_quantity(c, k) for k in ("a", "b", "c"))
        if "frame" in rep.get(c).attrs or known >= needed:
            out.append({"curve": c})
    return out


def relation(kind):
    def bind(rep):
        return _param_curves(rep, kind)

    def apply(rep, b):
        g = b["curve"]
        a, bq, c = (rep.quantity(g, k) for k in ("a", "b", "c"))
        if kind == "Ellipse":
            return Update(equations=[a ** 2 - bq ** 2 - c ** 2], note="a^2 = b^2 + c^2")
        return Update(equations=[c ** 2 - a ** 2 - bq ** 2], note="c^2 = a^2 + b^2")
    return Mode("relate", "A2A", bind, apply)


def eccentricity():
    def bind(rep):
        out = []
        for c in curves(rep, "Ellipse", "Hyperbola"):
            if rep.has_quantity(c, "e") or "frame" in rep.get(c).attrs:
                if rep.has_quantity(c, "a") or rep.has_quantity(c, "c") or rep.has_quantity(c, "e"):
                    out.append({"curve": c})
        return out

    def apply(rep, b):
        g = b["curve"]
        if not (rep.has_quantity(g, "e") or rep.has_quantity(g, "c")):
            raise inapplicable("neither eccentricity nor c is involved")
        e, a, c = (rep.quantity(g, k) for k in ("e", "a", "c"))
        return Update(equations=[e * a - c], note="e = c/a")
    return Mode("relate", "G2A", bind, apply)


# ------------------------------------------------------------------ TP 77
def _shape(rep, g):
    """Evaluated (a, b, c) of curve g (c None when absent), or None without a and b."""
    if not (rep.has_quantity(g, "a") and rep.has_quantity(g, "b")):
        return None
    c = rep.evaluate(rep.quantity(g, "c")) if rep.has_quantity(g, "c") else None
    return rep.evaluate(rep.quantity(g, "a")), rep.evaluate(rep.quantity(g, "b")), c


def _parameter_relation(kind, a, b, c):
    return a ** 2 - b ** 2 - c ** 2 if kind == "Ellipse" else c ** 2 - a ** 2 - b ** 2


LENGTH_ATTRS = ("x", "y", "len", "dist")


def homogeneous_system(rep, g):
    """Store equations that are homogeneous in g's shape symbols and lengths.

    Returns (equations, symbols, has_parameter_relation).  The symbols are the free
    symbols of the evaluated a, b, c (problem parameters or the curve's quantities)
    and the unknown coordinates, lengths and distances, all of which scale with a
    for a curve in standard position; an equation qualifies when it involves at
    least one shape symbol, at least two symbols, and only these.
    """
    sh = _shape(rep, g)
    if sh is None:
        return [], set(), False
    shape = set().union(*(v.free_symbols for v in sh if v is not None)) - {X, Y}
    lengths = {s for s, (_, attr) in rep.qinfo.items() if attr in LENGTH_ATTRS and s not in rep.values}
    syms = shape | lengths
    rel = _parameter_relation(rep.get(g).type, *sh) if sh[2] is not None else None
    out, has_rel = [], False
    for c in rep.equations():
        e = sp.expand(rep.evaluate(c.expr))
        fs = getattr(e, "free_symbols", set())
        if len(fs) < 2 or not fs <= syms or not fs & shape:
            continue
        try:
            if not sp.Poly(e, *sorted(syms, key=str)).is_homogeneous:
                continue
        except sp.PolynomialError:
            continue
        if rel is not None and (sp.expand(e - rel) == 0 or sp.expand(e + rel) == 0):
            has_rel = True
        out.append(e)
    return out, syms, has_rel


def _eliminate(eqs, keep, others, scale):
    """Gröbner elimination with the scale set to 1: polynomials in ``keep`` only."""
    from ..engine.closure import SolveTimeout, time_limit
    eqs = [sp.expand(q.subs(scale, 1)) for q in eqs]
    eqs = [q for q in eqs if q != 0]
    if not eqs:
        return []
    try:
        with time_limit(3):
            basis = sp.groebner(eqs, *sorted(others, key=str), keep, order="lex")
    except (SolveTimeout, sp.PolynomialError, NotImplementedError):
        return []
    return [q for q in basis.exprs if q.free_symbols and q.free_symbols <= {keep}]


POSITIVE_ATTRS = ("len", "dist")


def _positive_symbols(rep, g, syms):
    """Shape symbols and unknown lengths/distances: positive in every admissible solution."""
    shape = set().union(*(v.free_symbols for v in _shape(rep, g) if v is not None)) - {X, Y}
    lengths = {s for s in syms if rep.qinfo.get(s, (None, None))[1] in POSITIVE_ATTRS}
    return (shape | lengths) & syms


def _feasible(eqs, extra, scale, positive):
    """Whether the homogeneous system plus ``extra`` has a real solution at scale 1
    with the ``positive`` symbols > 0: True, False, or None when it cannot be decided.

    The elimination in TP 77 squares away signs (e.g. b enters linearly next to
    b^2 = c^2 - a^2), so each root it yields is checked against the system itself.
    """
    from ..engine.closure import SolveTimeout, time_limit
    system = []
    for q in eqs + extra:
        q = sp.expand(q.subs(scale, 1))
        if q == 0:
            continue
        if q.is_number:
            if abs(complex(sp.N(q, 30))) > 1e-12:
                return False
            continue
        system.append(q)
    if not system:
        return True
    unknowns = sorted(set().union(*(q.free_symbols for q in system)), key=str)
    try:
        with time_limit(2):
            sols = sp.solve(system, unknowns, dict=True)
    except (SolveTimeout, NotImplementedError, sp.PolynomialError, ValueError, TypeError):
        return None
    undecided = False
    for sol in sols:
        if set(sol) != set(unknowns) or any(v.free_symbols for v in sol.values()):
            undecided = True
            continue
        vals = {k: complex(sp.N(v, 30)) for k, v in sol.items()}
        if any(abs(v.imag) > 1e-9 for v in vals.values()):
            continue
        if any(vals[k].real <= 1e-12 for k in positive if k in vals):
            continue
        return True
    return None if undecided else False


def _admissible_roots(roots, eqs, make_extra, scale, positive):
    """Split roots into (kept, excluded) by the feasibility check; undecided roots are kept."""
    kept, excluded = [], []
    for r in roots:
        (excluded if _feasible(eqs, make_extra(r), scale, positive) is False else kept).append(r)
    return kept, excluded


def _uses_b(eqs, b):
    return any(b.free_symbols & e.free_symbols for e in eqs)


def homogenize_eccentricity():
    """Divide a homogeneous relation of a, b, c by a power of a: an equation in e = c/a."""
    def bind(rep):
        out = []
        for g in curves(rep, "Ellipse", "Hyperbola"):
            if not (rep.has_quantity(g, "e") and rep.has_quantity(g, "c")) or rep.is_determined(rep.quantity(g, "e")):
                continue
            sh = _shape(rep, g)
            if sh is not None and sh[2] is not None and sh[2].is_number:
                continue          # c is a number: the scale is fixed and E*a - c is not homogeneous (P2-F D8)
            eqs, _, _ = homogeneous_system(rep, g)
            if eqs:
                out.append({"curve": g, "n": str(len(eqs))})
        return out

    def apply(rep, b):
        g = b["curve"]
        kind = rep.get(g).type
        a, bq, c = _shape(rep, g)
        eqs, syms, has_rel = homogeneous_system(rep, g)
        if _uses_b(eqs, bq) and not has_rel:
            raise inapplicable("parameter relation (TP 11/12) not recorded")
        if not isinstance(a, sp.Symbol):
            raise inapplicable("scale a is not a single symbol")
        E = sp.Dummy("E", positive=True)
        polys = _eliminate(eqs + [E * a - c], E, syms - {a}, a)
        if not polys:
            raise inapplicable("the homogeneous relations do not fix e")
        e = rep.quantity(g, "e")
        poly = sp.factor(polys[0].subs(E, e))
        equation, note = sp.expand(polys[0].subs(E, e)), f"homogenise (divide by a^n): {poly} = 0"
        try:
            roots = [r for r in sp.solve(polys[0], E)
                     if r.is_real and (r < 1 if kind == "Ellipse" else r > 1)]
        except NotImplementedError:
            roots = []
        if roots:
            kept, excluded = _admissible_roots(roots, eqs, lambda r: [c - r * a], a,
                                               _positive_symbols(rep, g, syms))
            if not kept:
                raise inapplicable("no root of the homogeneous relation admits b > 0 and positive lengths")
            if excluded:
                equation = sp.expand(sp.Mul(*[e - r for r in kept]))
                note += f"; excluded e = {', '.join(map(str, excluded))} (no solution with b > 0 and positive lengths)"
        return Update(equations=[equation],
                      inequalities=[sp.Lt(e, 1) if kind == "Ellipse" else sp.Gt(e, 1)],
                      note=note)
    return Mode("eccentricity", "A2A", bind, apply)


def homogenize_ratio():
    """Ratios b/a and c/a fixed by the homogeneous relations (a scale remains free)."""
    def bind(rep):
        out = []
        for g in curves(rep, "Ellipse", "Hyperbola"):
            sh = _shape(rep, g)
            if sh is None or not isinstance(sh[0], sp.Symbol):
                continue
            targets = [v for v in sh[1:] if isinstance(v, sp.Symbol) and v != sh[0]]
            if not targets:
                continue
            eqs, _, _ = homogeneous_system(rep, g)
            if eqs:
                out.append({"curve": g, "n": str(len(eqs))})
        return out

    def apply(rep, b):
        g = b["curve"]
        a, bq, c = _shape(rep, g)
        eqs, syms, has_rel = homogeneous_system(rep, g)
        if c is not None and _uses_b(eqs, bq) and c.free_symbols & syms and not has_rel \
                and any(c.free_symbols & e.free_symbols for e in eqs):
            raise inapplicable("parameter relation (TP 11/12) not recorded")
        defs, notes = {}, []
        for v in (bq, c):
            if not isinstance(v, sp.Symbol) or v == a:
                continue
            polys = _eliminate(eqs, v, syms - {a, v}, a)
            if not polys:
                continue
            roots = [r for r in sp.solve(polys[0], v) if r.is_real and r.is_positive]
            if len(roots) > 1:
                roots, _ = _admissible_roots(roots, eqs, lambda r, v=v: [v - r * a], a,
                                             _positive_symbols(rep, g, syms))
            if len(roots) == 1:
                defs[v] = sp.nsimplify(roots[0]) * a if roots[0].is_Float else roots[0] * a
                notes.append(f"{v}/{a} = {roots[0]}")
        if not defs:
            raise inapplicable("the homogeneous relations do not fix a single ratio")
        return Update(definitions=defs, note="homogenise: " + ", ".join(notes))
    return Mode("ratio", "A2A", bind, apply)


PATTERNS = [
    Pattern(11, "Ellipse_Parameter_Relation", [relation("Ellipse")]),
    Pattern(12, "Hyperbola_Parameter_Relation", [relation("Hyperbola")]),
    Pattern(13, "Eccentricity_Formula", [eccentricity()]),
    Pattern(77, "Homogenization_Eccentricity", [homogenize_eccentricity(), homogenize_ratio()]),
]
