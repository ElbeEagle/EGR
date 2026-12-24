"""Symbolic closure run after every applied pattern (not a selection step).

It never applies a theorem.  It only
  1. substitutes a point into the equation of a curve/line it lies on, once the
     point has at least one determined coordinate (point-on-curve incidence);
  2. solves the constraint store for symbols that become uniquely determined
     (single-unknown equations, then small square subsystems), filtering roots
     by symbol assumptions and established inequalities;
  3. records the values so that every attribute and equation is read back with
     them substituted; several admissible roots are kept as candidates, never
     chosen.
"""
from __future__ import annotations

import signal
from contextlib import contextmanager

import sympy as sp

from ..representation.model import X, Y

SOLVE_SECONDS = 2


class SolveTimeout(Exception):
    pass


@contextmanager
def time_limit(seconds):
    def handler(signum, frame):
        raise SolveTimeout()
    try:
        old = signal.signal(signal.SIGALRM, handler)
    except ValueError:          # not in main thread: run without a limit
        yield
        return
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)


def _is_zero(expr):
    if expr == 0:
        return True
    if expr.free_symbols:
        return False
    try:
        return abs(complex(sp.N(expr, 30))) < 1e-10
    except (TypeError, ValueError):
        return False


def _admissible(rep, sym, root):
    if root.has(sp.I) or root.is_real is False:
        try:
            if abs(complex(sp.N(root)).imag) > 1e-10:
                return False
        except (TypeError, ValueError):
            return False
    if sym.is_positive and root.is_positive is False:
        return False
    if sym.is_nonnegative and root.is_negative:
        return False
    trial = dict(rep.values)
    trial[sym] = root
    for c in rep.inequalities():
        rel = c.expr
        if sym not in getattr(rel, "free_symbols", set()):
            continue
        val = rel.xreplace(trial)
        for _ in range(4):
            val = val.xreplace(trial)
        if getattr(val, "free_symbols", None):
            continue
        try:
            ok = bool(sp.simplify(val))
        except TypeError:
            continue
        if not ok:
            return False
    return True


def _solve(expr, syms):
    with time_limit(SOLVE_SECONDS):
        return sp.solve(expr, syms, dict=True)


def substitute_points(rep):
    changed = False
    for rel in list(rep.relations):
        if rel.kind != "on":
            continue
        point, curve = (rep.find(a) for a in rel.args)
        pobj, cobj = rep.get(point), rep.get(curve)
        if pobj is None or cobj is None or pobj.type != "Point" or "equation" not in cobj.attrs:
            continue
        key = ("substitute", point, curve)
        if key in rep.applied:
            continue
        if not (rep.has_quantity(point, "x") or rep.has_quantity(point, "y")):
            continue
        xp, yp = rep.quantity(point, "x"), rep.quantity(point, "y")
        if not (rep.is_determined(xp) or rep.is_determined(yp)):
            continue
        eq = cobj.attrs["equation"]
        rep.applied.add(key)
        if rep.add_eq(sp.expand(eq.subs({X: xp, Y: yp}, simultaneous=True)), f"closure:substitute({point},{curve})"):
            changed = True
    return changed


def solve_store(rep):
    """One pass of solving; returns (changed, conflict_reason)."""
    changed = False
    pending = []
    for c in rep.equations():
        e = rep.evaluate(c.expr)
        if _is_zero(e):
            continue
        unknown = e.free_symbols - {X, Y}
        if not unknown:
            return changed, f"contradiction {c.expr} -> {e} ({c.source})"
        pending.append((e, unknown, c))
    # single-unknown equations
    for e, unknown, c in pending:
        if len(unknown) != 1:
            continue
        sym = next(iter(unknown))
        if sym in rep.values:
            continue
        try:
            sols = [s[sym] for s in _solve(e, [sym]) if sym in s]
        except (SolveTimeout, NotImplementedError, TypeError, ValueError):
            continue
        roots = list(dict.fromkeys(sp.nsimplify(r) if r.is_Float else sp.simplify(r) for r in sols))
        roots = [r for r in roots if _admissible(rep, sym, r)]
        if not roots:
            return changed, f"no admissible root for {sym} in {c.expr} ({c.source})"
        if len(roots) == 1:
            rep.values[sym] = roots[0]
            rep.candidates.pop(sym, None)
            changed = True
        else:
            rep.candidates[sym] = roots
    if changed:
        return changed, None
    # small square subsystems
    groups = []
    for e, unknown, c in pending:
        if len(unknown) > 3:
            continue
        groups.append((e, unknown))
    for e, unknown in groups:
        related = [(f, u) for f, u in groups if u <= unknown]
        if len(related) < len(unknown) or len(unknown) < 2:
            continue
        syms = sorted(unknown, key=str)
        try:
            sols = _solve([f for f, _ in related], syms)
        except (SolveTimeout, NotImplementedError, TypeError, ValueError):
            continue
        good = []
        for s in sols:
            if set(s) != set(syms) or any(v.free_symbols for v in s.values()):
                continue
            if all(_admissible(rep, k, v) for k, v in s.items()):
                good.append(s)
        if len(good) > 1 and _indistinguishable(rep, good):
            good = good[:1]
        if len(good) == 1:
            for k, v in good[0].items():
                rep.values[k] = sp.simplify(v)
            return True, None
        if good:
            for k in syms:
                vals = list(dict.fromkeys(g[k] for g in good))
                if len(vals) == 1:
                    rep.values[k] = vals[0]
                    changed = True
            if changed:
                return True, None
    return changed, None


def _observables(rep):
    out = [o.attrs["equation"] for o in rep.objects.values() if "equation" in o.attrs]
    out += [c.expr for c in rep.constraints]
    goal = rep.goal
    for g in (goal.parts or [goal]) if goal else []:
        if g.expr is not None:
            out.append(g.expr)
    return out


def _indistinguishable(rep, solutions):
    """Solutions that give identical observable conditions (e.g. a = ±3 with only a^2 used)."""
    obs = _observables(rep)
    ref = [sp.simplify(rep.evaluate(o).xreplace(solutions[0])) for o in obs]
    for sol in solutions[1:]:
        got = [sp.simplify(rep.evaluate(o).xreplace(sol)) for o in obs]
        if any(sp.simplify(a - b) != 0 if not isinstance(a, sp.logic.boolalg.Boolean) else a != b
               for a, b in zip(ref, got)):
            return False
    return True


def close(rep, max_rounds=10):
    """Run the closure to a fixpoint; returns None or a conflict reason."""
    for _ in range(max_rounds):
        changed = substitute_points(rep)
        solved, conflict = solve_store(rep)
        if conflict:
            return conflict
        if not (changed or solved):
            return None
    return None
