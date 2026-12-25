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
    reach = _propagate_linear(rep, trial, sym)
    if reach is None:
        return False
    for c in rep.inequalities():
        rel = c.expr
        if not (getattr(rel, "free_symbols", set()) & reach):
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


def _propagate_linear(rep, trial, sym, rounds=3):
    """Extend a trial assignment through equations linear in one remaining unknown
    (aliases such as slope[l] = k), so a candidate root is checked against
    inequalities stated on its aliases. Returns the symbols reached, or None when
    an alias would violate its own sign assumption."""
    reach = {sym}
    for _ in range(rounds):
        grew = False
        for c in rep.equations():
            fs = c.expr.free_symbols
            if not (fs & reach) or fs & {X, Y}:
                continue
            e = c.expr.xreplace(trial)
            unknown = e.free_symbols
            if len(unknown) != 1:
                continue
            u = next(iter(unknown))
            try:
                if sp.degree(e, u) != 1:
                    continue
            except sp.PolynomialError:
                continue
            d = sp.Dummy()
            sols = sp.solve(e.xreplace({u: d}), d)
            if not sols:
                continue
            val = sp.simplify(sols[0])
            if (u.is_positive and val.is_positive is False) or (u.is_nonnegative and val.is_negative):
                return None                      # the alias would violate its sign: root infeasible
            trial[u] = val
            reach.add(u)
            grew = True
        if not grew:
            break
    return reach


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
        eq = cobj.attrs["equation"]
        linear = _is_linear(eq)
        if not linear and not (rep.has_quantity(point, "x") or rep.has_quantity(point, "y")):
            continue
        xp, yp = rep.quantity(point, "x"), rep.quantity(point, "y")
        if not linear and not (rep.is_determined(xp) or rep.is_determined(yp)):
            continue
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
    for c in rep.constraints:
        if c.kind in ("ineq", "ne"):
            val = rep.evaluate(c.expr)
            if val is sp.false:
                return changed, f"violated condition {c.expr} ({c.source})"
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
    paired = symmetric_only_pairs(rep, [e for e, _, _ in pending])
    for e, unknown, c in pending:
        if len(unknown) > 4 or unknown & paired:
            continue          # root-pair coordinates are only reduced symmetrically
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


def _is_linear(eq):
    try:
        return sp.Poly(eq, X, Y).total_degree() == 1
    except sp.PolynomialError:
        return False


# ---------------------------------------------------------------- root pairs
def eliminations(rep):
    return [o for o in rep.objects.values() if o.type == "Elimination" and o.attrs.get("pair")]


def pair_symbols(rep):
    out = set()
    for elim in eliminations(rep):
        for p in elim.attrs["pair"]:
            out |= {rep.quantity(p, "x"), rep.quantity(p, "y")}
    return out


def symmetric_only_pairs(rep, exprs):
    """Coordinates of root pairs that occur only in symmetric conditions.

    These are never solved individually (that would compute the intersection
    points explicitly); a pair that also occurs in an asymmetric condition
    (e.g. |FA| = 2|FB|) is solved jointly with its Vieta relations.
    """
    out = set()
    for elim in eliminations(rep):
        at = elim.attrs
        p, q = at["pair"]
        u = at["var"]
        v = "y" if u == "x" else "x"
        up, uq, vp, vq = (rep.quantity(p, u), rep.quantity(q, u), rep.quantity(p, v), rep.quantity(q, v))
        syms = {up, uq, vp, vq}
        alpha, beta = (rep.evaluate(t) for t in at["map"])
        asym = False
        for e in exprs:
            if not (e.free_symbols & syms):
                continue
            f = e.xreplace({vp: alpha * up + beta, vq: alpha * uq + beta})
            if f.free_symbols & {up, uq} and sp.simplify(f.xreplace({up: uq, uq: up}, ) - f) != 0 \
                    and sp.simplify(f.xreplace({up: uq, uq: up}) + f) != 0:
                asym = True
                break
        if not asym:
            out |= syms
    return out


_D = sp.Symbol("D__", positive=True)


def _poly_rem(t, delta):
    if not t.has(_D):
        return t
    try:
        poly = sp.Poly(sp.expand(t), _D)
    except sp.PolynomialError:
        return t
    return poly.rem(sp.Poly(_D ** 2 - delta, _D)).as_expr()


def _reduce_d(e, delta):
    """Remove even powers of D (D^2 = delta); D survives only in odd parts."""
    if not e.has(_D) or e.is_Atom:
        return e
    e = e.func(*[_reduce_d(a, delta) for a in e.args])
    if (e.is_Pow and not e.exp.is_Integer) or isinstance(e, sp.Function):
        return e
    num, den = sp.fraction(sp.together(e))
    return _poly_rem(num, delta) / _poly_rem(den, delta)


def _antisymmetric(t, swap):
    return sp.simplify(t.xreplace(swap) + t) == 0


def reduce_symmetric(rep, expr):
    """Rewrite ``expr`` through recorded Vieta relations of root pairs.

    Only pairs whose sum (and product) relations were recorded by TP 41/42/43
    are used.  The other coordinate is replaced through the line, then an
    expression symmetric in the two roots is expressed by S = u1 + u2 and
    P = u1*u2.  Returns the reduced expression, or None if nothing applies.
    """
    e = rep.evaluate(expr)
    if not hasattr(e, "free_symbols"):
        return None
    changed = False
    for elim in eliminations(rep):
        at = elim.attrs
        if not at.get("vieta_sum"):
            continue
        p, q = at["pair"]
        u = at["var"]
        v = "y" if u == "x" else "x"
        up, uq, vp, vq = (rep.quantity(p, u), rep.quantity(q, u), rep.quantity(p, v), rep.quantity(q, v))
        if not (e.has(up) or e.has(uq) or e.has(vp) or e.has(vq)):
            continue
        alpha, beta = (rep.evaluate(t) for t in at["map"])
        A, B, C = (rep.evaluate(t) for t in at["coeffs"])
        S = sp.simplify(-B / A)
        f = e.xreplace({vp: alpha * up + beta, vq: alpha * uq + beta})
        swap = {up: uq, uq: up}
        f = f.replace(lambda t: isinstance(t, sp.Abs) and _antisymmetric(t.args[0], swap),
                      lambda t: sp.sqrt(sp.expand(t.args[0] ** 2)))
        if at.get("vieta_prod"):
            P = sp.simplify(C / A)
            g = _reduce_d(f.xreplace({up: (S + _D) / 2, uq: (S - _D) / 2}), sp.expand(S ** 2 - 4 * P))
            if g.has(_D):
                continue
        else:
            g = sp.simplify(f.xreplace({uq: S - up}))
            if g.has(up):
                continue
        e, changed = sp.simplify(g), True
    return e if changed else None


def reduce_equations(rep):
    changed = False
    paired = pair_symbols(rep)
    if not paired:
        return False
    for c in list(rep.equations()):
        e = rep.evaluate(c.expr)
        if not (e.free_symbols & paired):
            continue
        key = ("symmetric", str(c.expr), rep.revision)
        if key in rep.applied:
            continue
        r = reduce_symmetric(rep, e)
        rep.applied.add(key)
        if r is not None and not (r.free_symbols & paired):
            if rep.add_eq(sp.expand(sp.numer(sp.together(r))), f"closure:symmetric({c.source})"):
                changed = True
    return changed


# -------------------------------------------------------------- disjunctions
def solve_disjunctions(rep):
    for idx, c in enumerate(rep.constraints):
        if c.kind != "or" or ("or", idx) in rep.applied:
            continue
        branches = [[rep.evaluate(r) for r in br] for br in c.expr]
        unknown = set()
        for br in branches:
            for r in br:
                unknown |= getattr(r, "free_symbols", set())
        unknown -= {X, Y}
        if len(unknown) != 1:
            continue
        sym = next(iter(unknown))
        roots = []
        for br in branches:
            eqs = [r for r in br if isinstance(r, sp.Equality)]
            if any(r is sp.false for r in br):
                continue
            if not eqs:
                continue
            try:
                sols = [s[sym] for s in _solve([r.lhs - r.rhs for r in eqs], [sym]) if sym in s]
            except (SolveTimeout, NotImplementedError, TypeError, ValueError):
                continue
            for root in sols:
                ok = all(bool(sp.simplify(r.subs(sym, root))) for r in br if not isinstance(r, sp.Equality))
                if ok and _admissible(rep, sym, root) and root not in roots:
                    roots.append(sp.simplify(root))
        rep.applied.add(("or", idx))
        if not roots:
            return False, f"no branch of disjunction {c.source} is satisfiable"
        if len(roots) == 1:
            rep.values[sym] = roots[0]
        else:
            rep.candidates[sym] = roots
        return True, None
    return False, None


def link_line_quantities(rep):
    """Representation identity: a line's slope k and its x-on-y coefficient t satisfy k*t = 1.

    Both are attribute symbols of the same line, introduced by different patterns
    (slope by TP55/72 or a given, t by TP78's parameterised form); the identity is
    stated once both exist. Recorded as closure glue, not a pattern step.
    """
    changed = False
    for (oid, attr) in list(rep.quantities):
        if attr != "inv_slope" or not rep.has_quantity(oid, "slope"):
            continue
        if ("link", oid) in rep.applied:
            continue
        rep.applied.add(("link", oid))
        changed |= rep.add_eq(rep.quantity(oid, "slope") * rep.quantity(oid, "inv_slope") - 1,
                              f"closure:slope*inv_slope[{oid}]")
    return changed


def close(rep, max_rounds=10):
    """Run the closure to a fixpoint; returns None or a conflict reason."""
    for _ in range(max_rounds):
        changed = link_line_quantities(rep)
        changed |= substitute_points(rep)
        changed |= reduce_equations(rep)
        solved, conflict = solve_store(rep)
        if conflict:
            return conflict
        disj, conflict = solve_disjunctions(rep)
        if conflict:
            return conflict
        if not (changed or solved or disj):
            return None
    return None
