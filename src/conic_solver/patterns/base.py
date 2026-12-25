"""Transformation pattern framework: P_i = <I_i, G_i, A_i, U_i>.

A :class:`Pattern` has one or more execution :class:`Mode`s.  Each mode
declares its transformation direction (G2G/G2A/A2A/A2G) and two functions:

``bind(rep)``      -> iterable of bindings (dict role -> object id); role binding
``apply(rep, b)``  -> :class:`Update`; checks the precondition G_i and runs the
                      symbolic operation A_i on a read-only representation.
                      Raises :class:`Rejection` when the step cannot be taken.

The update rule U_i is the generic recording of an :class:`Update` by the
applicator, so patterns never write to the representation themselves.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

# Marker in an assumption text: the step provably drops a solution (no complete read-out).
MISSED_CASE = "(missed case"

DIRECTIONS = ("G2G", "G2A", "A2A", "A2G")


class Rejection(Exception):
    """A pattern instance that cannot be applied.

    status: inapplicable | undetermined | conflict | failed
    """

    def __init__(self, status, reason):
        super().__init__(reason)
        self.status = status
        self.reason = reason


def inapplicable(reason):
    return Rejection("inapplicable", reason)


def undetermined(reason):
    return Rejection("undetermined", reason)


@dataclass
class NewObject:
    id: str
    type: str
    attrs: dict = field(default_factory=dict)
    member_of: str | None = None


@dataclass
class Update:
    """Derived conditions proposed by one pattern instance.

    equations: sympy expressions meaning ``expr == 0``
    inequalities: sympy relations
    objects: new objects (lines, points, sets) with attributes
    attrs: (object id, key, value) — non-numeric attributes such as ``frame``
    relations: (kind, args) typed relations
    definitions: target quantity defined by a formula (recorded as an established
                 expression; an equation if the quantity already has a value)
    disjunctions: alternative condition sets (e.g. "exactly one common point")
    assumptions: case assumptions (e.g. "slope exists"), reported with the answer
    note: short human-readable description of the operation
    """
    equations: list = field(default_factory=list)
    inequalities: list = field(default_factory=list)
    objects: list = field(default_factory=list)
    attrs: list = field(default_factory=list)
    relations: list = field(default_factory=list)
    definitions: dict = field(default_factory=dict)   # quantity symbol -> defining expression
    disjunctions: list = field(default_factory=list)  # each: list of branches (lists of relations)
    assumptions: list = field(default_factory=list)   # texts of case assumptions taken by the step
    note: str = ""


@dataclass
class Mode:
    name: str
    direction: str
    bind: Callable
    apply: Callable


@dataclass
class Pattern:
    id: int
    name: str
    modes: list

    def mode(self, name):
        for m in self.modes:
            if m.name == name:
                return m
        raise KeyError(name)
