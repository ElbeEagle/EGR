"""Procedure 3: pattern applicator.

For a candidate pattern the applicator enumerates bindings (III-1), lets the
pattern check its precondition and compute an :class:`Update` on a copy
(III-2, III-3), records the update with provenance and runs the symbolic
closure (III-4).  The first binding that yields new, consistent conditions is
committed; otherwise the representation is unchanged and the rejection
outcomes are returned.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import sympy as sp

from ..patterns.base import Rejection, Update
from .closure import close


@dataclass
class Attempt:
    """Outcome of one pattern instance (P_i, mode, binding)."""
    pattern: int
    mode: str
    direction: str
    binding: dict
    status: str            # applied | no_op | inapplicable | undetermined | conflict | failed
    reason: str = ""
    note: str = ""


@dataclass
class StepResult:
    status: str                         # applied | rejected
    rep: object
    applied: Attempt | None = None
    attempts: list = field(default_factory=list)


def record(rep, update: Update, source: str) -> bool:
    """U_i: write an update into ``rep``; returns True if anything new was added."""
    changed = False
    for obj in update.objects:
        existing = rep.get(obj.id)
        if existing is None:
            new = rep.add_object(obj.id, obj.type, term=obj.id, source=source)
            new.attrs.update(obj.attrs)
            changed = True
        else:
            for k, v in obj.attrs.items():
                if k not in existing.attrs:
                    existing.attrs[k] = v
                    changed = True
        if obj.member_of:
            group = rep.get(obj.member_of)
            if group is None:
                group = rep.add_object(obj.member_of, obj.type + "Set", term=obj.member_of, source=source)
                group.attrs["member_type"] = obj.type
            oid = rep.find(obj.id)
            if oid not in [rep.find(m) for m in group.members]:
                group.members.append(oid)
                changed = True
    for oid, key, value in update.attrs:
        obj = rep.get(oid)
        if obj is None:
            continue
        if key == "equation" and "equation" in obj.attrs:
            continue
        if obj.attrs.get(key) != value:
            obj.attrs[key] = value
            obj.attrs.setdefault("attr_sources", {})[key] = source
            changed = True
    for expr in update.equations:
        expr = sp.expand(expr)
        if expr != 0 and rep.add_eq(expr, source):
            changed = True
    for rel in update.inequalities:
        if rel is not sp.true and rep.add_rel(rel, source):
            changed = True
    for sym, expr in update.definitions.items():
        if sym in rep.values:
            if rep.add_eq(sp.expand(rep.values[sym] - expr), source):
                changed = True
        elif sp.simplify(sym - expr) != 0:
            rep.values[sym] = expr
            rep.add_eq(sym - expr, source)
            changed = True
    for branches in update.disjunctions:
        if rep.add_or(branches, source):
            changed = True
    for text in update.assumptions:
        if (text, source) not in rep.assumptions:
            rep.assumptions.append((text, source))
    for kind, args in update.relations:
        before = len(rep.relations)
        rep.add_relation(kind, args, source)
        changed |= len(rep.relations) > before
    return changed


class BindMutation(RuntimeError):
    """A mode's ``bind`` changed the representation; ``bind`` must be read-only (07, 6.1)."""


def _footprint(rep):
    """Cheap size signature of ``rep``: a read-only ``bind`` leaves it unchanged (alias
    path compression in ``find`` is not a change)."""
    return (len(rep.quantities), len(rep.objects), len(rep.constraints), len(rep.relations),
            len(rep.values), len(rep.candidates), len(rep.assumptions), len(rep.applied), rep.counter,
            sum(len(o.attrs) + len(o.members) for o in rep.objects.values()))


def binding_key(pattern_id, mode, binding):
    return (pattern_id, mode, tuple(sorted(binding.items())))


def binding_signature(binding):
    """Serialisable form of a binding (values as strings), used to name an instance."""
    return {k: str(v) for k, v in sorted(binding.items())}


def apply_pattern(rep, pattern, step: int, mode_filter=None, binding=None) -> StepResult:
    """Apply the first applicable instance of ``pattern``; with ``mode_filter`` /
    ``binding`` (a signature from :func:`binding_signature`) only that instance."""
    attempts = []
    want = binding_signature(binding) if binding is not None else None
    for mode in pattern.modes:
        if mode_filter and mode.name != mode_filter:
            continue
        before = _footprint(rep)
        try:
            bindings = list(mode.bind(rep))
        except Rejection as rej:
            attempts.append(Attempt(pattern.id, mode.name, mode.direction, {}, rej.status, rej.reason))
            continue
        finally:
            # a bind that adds symbols or objects to the live state makes search and exact
            # replay see different states (3036): an implementation error, never ignored
            if _footprint(rep) != before:
                raise BindMutation(f"bind() of TP{pattern.id}:{mode.name} modified the representation")
        if not bindings:
            attempts.append(Attempt(pattern.id, mode.name, mode.direction, {}, "inapplicable", "no binding"))
        if want is not None:
            bindings = [b for b in bindings if binding_signature(b) == want]
            if not bindings:
                attempts.append(Attempt(pattern.id, mode.name, mode.direction, dict(want), "inapplicable",
                                        "recorded binding not available"))
        for binding in bindings:
            key = binding_key(pattern.id, mode.name, binding)
            if key in rep.applied:
                attempts.append(Attempt(pattern.id, mode.name, mode.direction, binding, "no_op", "already applied"))
                continue
            work = rep.copy()
            try:
                update = mode.apply(work, binding)
            except Rejection as rej:
                attempts.append(Attempt(pattern.id, mode.name, mode.direction, binding, rej.status, rej.reason))
                continue
            except Exception as exc:  # implementation error: report, never crash the loop
                attempts.append(Attempt(pattern.id, mode.name, mode.direction, binding, "failed",
                                        f"{type(exc).__name__}: {exc}"))
                continue
            source = f"step:{step}:TP{pattern.id}:{mode.name}"
            if not record(work, update, source):
                attempts.append(Attempt(pattern.id, mode.name, mode.direction, binding, "no_op",
                                        "no new condition", update.note))
                continue
            conflict = close(work)
            if conflict:
                attempts.append(Attempt(pattern.id, mode.name, mode.direction, binding, "conflict",
                                        conflict, update.note))
                continue
            work.applied.add(key)
            work.revision += 1
            attempt = Attempt(pattern.id, mode.name, mode.direction, binding, "applied", "", update.note)
            work.history.append(attempt)
            attempts.append(attempt)
            return StepResult("applied", work, attempt, attempts)
    return StepResult("rejected", rep, None, attempts)
