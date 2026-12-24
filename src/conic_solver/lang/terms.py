"""Term trees for the Conic10K formal language.

A parsed sentence becomes an immutable tree of the node types below.  Nodes
only describe syntax; meaning is assigned later by the representation builder.
"""
from __future__ import annotations

from dataclasses import dataclass

import sympy as sp

ARITH_OPS = ("+", "-", "*", "/", "^", "neg")
REL_OPS = ("=", "!=", "<", ">", "<=", ">=")


class Term:
    __slots__ = ()


@dataclass(frozen=True)
class Sym(Term):
    """A name: declared object, problem parameter, or coordinate variable x/y."""
    name: str

    def __str__(self):
        return self.name


@dataclass(frozen=True)
class Num(Term):
    """An exact numeric literal (stored as sympy Rational/Integer/Float string)."""
    value: str

    def sympy(self):
        return sp.nsimplify(sp.sympify(self.value), rational=True)

    def __str__(self):
        return self.value


@dataclass(frozen=True)
class App(Term):
    """Operator application ``op(args...)``; arithmetic uses ARITH_OPS names."""
    op: str
    args: tuple

    def __str__(self):
        if self.op in ("+", "-", "*", "/", "^") and len(self.args) == 2:
            return f"({self.args[0]}{self.op}{self.args[1]})"
        if self.op == "neg":
            return f"(-{self.args[0]})"
        return f"{self.op}({', '.join(map(str, self.args))})"


@dataclass(frozen=True)
class Rel(Term):
    """A comparison ``lhs op rhs`` with op in REL_OPS."""
    op: str
    lhs: Term
    rhs: Term

    def __str__(self):
        return f"{self.lhs} {self.op} {self.rhs}"


@dataclass(frozen=True)
class SetT(Term):
    """Unordered collection ``{a, b}``."""
    items: tuple

    def __str__(self):
        return "{" + ", ".join(map(str, self.items)) + "}"


@dataclass(frozen=True)
class TupT(Term):
    """Parenthesised tuple ``(a, b)`` — a coordinate or an open interval."""
    items: tuple

    def __str__(self):
        return "(" + ", ".join(map(str, self.items)) + ")"


@dataclass(frozen=True)
class ListT(Term):
    """Bracketed pair ``[a, b]`` — a closed interval."""
    items: tuple

    def __str__(self):
        return "[" + ", ".join(map(str, self.items)) + "]"


@dataclass(frozen=True)
class AndT(Term):
    """Conjunction from ``&`` or a chained comparison."""
    items: tuple

    def __str__(self):
        return " & ".join(f"({i})" for i in self.items)


def walk(term):
    """Yield every node of a term tree (pre-order)."""
    yield term
    children = ()
    if isinstance(term, App):
        children = term.args
    elif isinstance(term, Rel):
        children = (term.lhs, term.rhs)
    elif isinstance(term, (SetT, TupT, ListT, AndT)):
        children = term.items
    for child in children:
        yield from walk(child)


def operators(term):
    """Names of non-arithmetic operators used in a term."""
    return {n.op for n in walk(term) if isinstance(n, App) and n.op not in ARITH_OPS}
