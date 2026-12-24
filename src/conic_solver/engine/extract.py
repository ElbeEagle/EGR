"""Answer-ready check and answer extraction (normalisation only, no derivation).

``extract(rep)`` returns a canonical answer (see eval.answers) when the goal is
answer-ready, otherwise None.  Problem parameters that occur in no remaining
equation are treated as given free parameters and may appear in the answer.
"""
from __future__ import annotations

import sympy as sp

from ..representation.model import X, Y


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
    e = rep.evaluate(expr)
    unknown = getattr(e, "free_symbols", set()) - free_parameters(rep)
    if allow_xy:
        unknown -= {X, Y}
    if unknown:
        return None
    return sp.simplify(e)


def _value(rep, expr, final):
    v = _ready(rep, expr)
    if v is not None:
        return ("value", v)
    e = rep.evaluate(expr)
    if final and isinstance(e, sp.Symbol) and e in rep.candidates:
        return ("set", tuple(("value", r) for r in rep.candidates[e]))
    return None


def _equation(rep, oid):
    obj = rep.get(oid)
    if obj is None or "equation" not in obj.attrs:
        return None
    eq = _ready(rep, obj.attrs["equation"], allow_xy=True)
    return None if eq is None else ("equation", sp.expand(eq))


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


def extract(rep, goal=None, final=False):
    goal = goal or rep.goal
    kind = goal.kind
    if kind == "value":
        return _value(rep, goal.expr, final)
    if kind == "equation":
        return _equation(rep, goal.target)
    if kind == "equation_set":
        return _members(rep, goal.target, _equation)
    if kind == "coordinate":
        return _point(rep, goal.target)
    if kind == "coordinate_set":
        return _members(rep, goal.target, _point)
    if kind == "multi":
        parts = [extract(rep, g, final) for g in goal.parts]
        return None if any(p is None for p in parts) else ("multi", tuple(parts))
    return None


def answer_ready(rep):
    return extract(rep) is not None
