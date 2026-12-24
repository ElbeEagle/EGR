"""Solving goal g: what must be determined for the representation to be answer-ready.

Goal kinds
  value        : a scalar expression over quantities/parameters (``expr``)
  equation     : the equation of one object (``target``)
  equation_set : the equations of all members of a set object (asymptotes, directrices)
  coordinate   : the coordinates of one point (``target``)
  coordinate_set: the coordinates of all members of a point set
  batch2       : Range / Max / Min / LocusEquation / Locus (not solved yet)
  unsupported  : could not be interpreted
"""
from __future__ import annotations

from dataclasses import dataclass, field

from ..lang.terms import App

BATCH2_OPS = {"Range", "Max", "Min", "LocusEquation", "Locus", "WhenMax", "WhenMin"}


@dataclass
class Goal:
    kind: str
    raw: str
    expr: object = None
    target: str | None = None
    reason: str = ""
    parts: list = field(default_factory=list)   # multiple query sentences

    @property
    def first_batch(self):
        if self.parts:
            return all(p.first_batch for p in self.parts)
        return self.kind in ("value", "equation", "equation_set", "coordinate", "coordinate_set")


def _single(builder, raw, term):
    from .builder import NotInterpretable

    try:
        if isinstance(term, App) and term.op in BATCH2_OPS:
            return Goal("batch2", raw, reason=term.op)
        if isinstance(term, App) and term.op == "Expression":
            target = builder.object_of(term.args[0], "goal")
            obj = builder.rep.get(target)
            kind = "equation_set" if obj.type.endswith("Set") else "equation"
            return Goal(kind, raw, target=target)
        if isinstance(term, App) and term.op == "Coordinate":
            target = builder.object_of(term.args[0], "goal")
            obj = builder.rep.get(target)
            kind = "coordinate_set" if obj.type.endswith("Set") else "coordinate"
            return Goal(kind, raw, target=target)
        return Goal("value", raw, expr=builder.value(term, "goal"))
    except (NotInterpretable, TypeError, ValueError, KeyError, AttributeError, ZeroDivisionError) as exc:
        return Goal("unsupported", raw, reason=f"{type(exc).__name__}: {exc}")


def parse_goal(builder, queries):
    if not queries:
        return Goal("unsupported", "", reason="no query")
    goals = [_single(builder, raw, term) for raw, term in queries]
    if len(goals) == 1:
        return goals[0]
    kind = "multi" if all(g.kind != "unsupported" for g in goals) else "unsupported"
    return Goal(kind, ";".join(g.raw for g in goals), parts=goals)
