"""Answer-ready check and answer extraction (normalisation only, no derivation).

``extract(rep)`` returns a canonical answer (see eval.answers) when the goal is
answer-ready, otherwise None.  Problem parameters that occur in no remaining
equation are treated as given free parameters and may appear in the answer.
"""
from __future__ import annotations

import sympy as sp

from ..representation.model import X, Y
from ..patterns.base import MISSED_CASE


def free_parameters(rep):
    """Given parameters that the goal may be expressed in.

    A parameter is free when no equality constraint mentions it and the goal
    does not ask for it directly (``find m``) or through its own equation.
    """
    constrained = set()
    for c in rep.equations():
        e = rep.evaluate(c.expr)
        if e != 0:
            constrained |= e.free_symbols
    goal = rep.goal
    asked = set()
    for g in (goal.parts or [goal]) if goal else []:
        if g.kind == "value" and g.expr is not None:
            asked |= getattr(g.expr, "free_symbols", set())   # the goal asks for these
        if g.kind in ("equation", "equation_set") and g.target:
            obj = rep.get(g.target)
            for oid in [g.target] + list(obj.members if obj else []):
                eq = rep.equation_of(oid)
                if eq is not None:
                    asked |= rep.evaluate(eq).free_symbols
    return set(rep.params.values()) - constrained - set(rep.values) - asked


def _ready(rep, expr, allow_xy=False):
    from .closure import pair_symbols, reduce_symmetric
    e = rep.evaluate(expr)
    if getattr(e, "free_symbols", set()) & pair_symbols(rep):
        r = reduce_symmetric(rep, e)       # symmetric rewriting via recorded Vieta relations
        if r is not None:
            e = r
    unknown = getattr(e, "free_symbols", set()) - free_parameters(rep)
    if allow_xy:
        unknown -= {X, Y}
    if unknown and hasattr(e, "free_symbols") and sp.count_ops(e) < 80:
        e = sp.cancel(sp.together(e))      # normalisation: (a + c)/(a - c) with c = k*a
        unknown = e.free_symbols - free_parameters(rep) - ({X, Y} if allow_xy else set())
    if unknown:
        return None
    return sp.simplify(e)


def _same_over_candidates(rep, expr, limit=16):
    """The goal's value when every combination of candidate roots gives the same one
    (e.g. |x0| with x0 = ±2√2).  Read-out only: no root is chosen for any quantity."""
    import itertools
    e = rep.evaluate(expr)
    unknown = getattr(e, "free_symbols", set()) - free_parameters(rep) - {X, Y}
    if not unknown or not all(s in rep.candidates for s in unknown):
        return None
    syms = sorted(unknown, key=str)
    combos = list(itertools.islice(itertools.product(*(rep.candidates[s] for s in syms)), limit + 1))
    if len(combos) > limit:
        return None
    from .closure import goal_value_admissible
    vals = {sp.simplify(e.xreplace(dict(zip(syms, c)))) for c in combos}
    if rep.goal is not None and expr is rep.goal.expr:
        vals = {v for v in vals if goal_value_admissible(rep, v)}
    if len(vals) != 1:
        return None
    val = next(iter(vals))
    return None if getattr(val, "free_symbols", set()) - free_parameters(rep) else val


def _value(rep, expr, final):
    v = _ready(rep, expr)
    if v is not None:
        from .closure import goal_value_admissible
        if rep.goal is not None and expr is rep.goal.expr and not goal_value_admissible(rep, v):
            return None                               # e.g. a zero area from a degenerate branch
        return ("value", v)
    if rep.goal is not None and expr is rep.goal.expr and rep.goal_value is not None:
        return ("value", rep.goal_value)            # read by the closure's goal evaluation
    read = _readout(rep, expr=expr)
    if read is not None:
        return ("value", read)                      # same under every solution of a subsystem
    same = _same_over_candidates(rep, expr)
    if same is not None:
        return ("value", same)
    e = rep.evaluate(expr)
    if final and isinstance(e, sp.Symbol) and e in rep.candidates:
        return ("set", tuple(("value", r) for r in rep.candidates[e]))
    return None


def _readout(rep, expr=None, target=None):
    """The closure's read-out of one goal part (``Representation.goal_readout``), if any."""
    if rep.goal_readout is None or rep.goal is None:
        return None
    for g, read in zip(rep.goal.parts or [rep.goal], rep.goal_readout):
        if (expr is not None and g.expr is expr) or (target is not None and g.expr is None
                                                     and g.target is not None and rep.find(g.target) == rep.find(target)):
            return read
    return None


def _equation(rep, oid):
    obj = rep.get(oid)
    if obj is None or "equation" not in obj.attrs:
        return None
    eq = _ready(rep, _without_content(rep, obj.attrs["equation"]), allow_xy=True)
    if eq is not None:
        return ("equation", sp.expand(eq))
    read = _readout(rep, target=oid)
    if read is not None:
        eq = _ready(rep, _without_content(rep, read), allow_xy=True)
        if eq is not None:
            return ("equation", sp.expand(eq))
    return None


def _without_content(rep, eq):
    """An equation divided by a common factor of its x, y coefficients that is known to
    be nonzero (e.g. a*(sqrt(3)/3*x - y) = 0 with a > 0): normalisation only."""
    e = rep.evaluate(eq)
    try:
        coeffs = [sp.factor(c) for c in sp.Poly(sp.expand(e), X, Y).coeffs()]
    except (sp.PolynomialError, sp.GeneratorsNeeded):
        return e
    from ..patterns.common import sign_of
    for sym in sorted(set().union(*(c.free_symbols for c in coeffs)), key=str):
        if not (sym.is_positive or sym.is_negative or sign_of(sym, rep) in (1, -1)):
            continue
        k = sp.sympify(min(sp.sympify(c.as_powers_dict().get(sym, 0)) for c in coeffs))
        if k.is_Integer and k > 0:
            e = sp.expand(e / sym ** k)
    return e


def _equation_candidates(rep, oid):
    """Final read-out: an equation depending on one parameter with several admissible values."""
    obj = rep.get(oid)
    if obj is None or "equation" not in obj.attrs:
        return None
    e = rep.evaluate(obj.attrs["equation"])
    unknown = e.free_symbols - {X, Y} - free_parameters(rep)
    if len(unknown) != 1 or next(iter(unknown)) not in rep.candidates:
        return None
    sym = next(iter(unknown))
    eqs = []
    for r in rep.candidates[sym]:              # different roots may give the same equation (r = ±1)
        q = sp.expand(e.subs(sym, r))
        if not any(sp.expand(q - p) == 0 for p in eqs):
            eqs.append(q)
    return ("equation", eqs[0]) if len(eqs) == 1 else ("set", tuple(("equation", q) for q in eqs))


def _point(rep, oid):
    if not (rep.has_quantity(oid, "x") and rep.has_quantity(oid, "y")):
        return None
    vx, vy = _ready(rep, rep.quantity(oid, "x")), _ready(rep, rep.quantity(oid, "y"))
    return None if vx is None or vy is None else ("point", (vx, vy))


def _members(rep, oid, reader):
    obj = rep.get(oid)
    if obj is None or not obj.members:
        return None
    items = [reader(rep, m) for m in dict.fromkeys(rep.find(m) for m in obj.members)]
    if any(i is None for i in items):
        return None
    unique = []
    for i in items:
        if i not in unique:
            unique.append(i)
    return ("set", tuple(unique))


def missed_cases(rep):
    """Assumptions recording a parameterisation that provably drops a solution."""
    return [a for a in rep.assumptions if MISSED_CASE in a[0]]


def _symbols_of(ans):
    out = set()
    if isinstance(ans, tuple):
        for a in ans:
            out |= _symbols_of(a)
    elif hasattr(ans, "free_symbols"):
        out |= ans.free_symbols
    return out


def extract(rep, goal=None, final=False, allow_params=None):
    """Read the goal.

    ``final`` also admits candidate-set read-outs.  An answer still written in
    problem parameters is admitted only with ``allow_params`` (default: ``final``);
    ``replay`` passes it for diagnosis; ``search`` never does, because a later or
    missing pattern usually eliminates them (e.g. a, b of an ellipse before
    a^2 = b^2 + c^2 is used)."""
    allow_params = final if allow_params is None else allow_params
    ans = _extract(rep, goal, final)
    if ans is not None and not allow_params and _symbols_of(ans) & set(rep.params.values()):
        return None
    return ans


def _extract(rep, goal=None, final=False):
    goal = goal or rep.goal
    kind = goal.kind
    if missed_cases(rep):        # a known solution lies outside this state: no complete read-out
        return None
    if kind == "value":
        return _value(rep, goal.expr, final)
    if kind == "equation":
        return _equation(rep, goal.target) or (_equation_candidates(rep, goal.target) if final else None)
    if kind == "equation_set":
        return _members(rep, goal.target, _equation)
    if kind == "coordinate":
        return _point(rep, goal.target)
    if kind == "coordinate_set":
        return _members(rep, goal.target, _point)
    if kind == "multi":
        parts = [_extract(rep, g, final) for g in goal.parts]
        return None if any(p is None for p in parts) else ("multi", tuple(parts))
    return None


def answer_ready(rep):
    return extract(rep) is not None
