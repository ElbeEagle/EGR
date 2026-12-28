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

import itertools
import signal
from contextlib import contextmanager

import sympy as sp
from mpmath.libmp.libhyper import NoConvergence

from ..representation.model import X, Y

SOLVE_SECONDS = 2


class SolveTimeout(Exception):
    pass


@contextmanager
def time_limit(seconds):
    """Raise ``SolveTimeout`` after ``seconds`` of this process's CPU time (ITIMER_PROF).

    CPU time, not wall-clock time: on a loaded machine (parallel export, other jobs)
    a solve gets the same budget as alone, so whether it times out does not depend on
    the load (07).  The export's per-problem cap uses ITIMER_VIRTUAL, a separate timer.
    """
    def handler(signum, frame):
        raise SolveTimeout()
    try:
        old = signal.signal(signal.SIGPROF, handler)
    except ValueError:          # not in main thread: run without a limit
        yield
        return
    signal.setitimer(signal.ITIMER_PROF, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_PROF, 0)
        signal.signal(signal.SIGPROF, old)


def _is_zero(expr):
    if expr == 0:
        return True
    if expr.free_symbols:
        return False
    try:
        return abs(complex(sp.N(expr, 30))) < 1e-10
    except (TypeError, ValueError):
        return False


def _vanishes_identically(expr, sym, samples=(-2.29, -0.83, 0.37, 1.13, 2.71)):
    """Whether a one-unknown expression is 0 at several real points (an identity such as
    |PF1| + |PF2| - 2a with P = (a cos θ, b sin θ), which ``sp.solve`` answers with [])."""
    for v in samples:
        try:
            if abs(complex(sp.N(expr.xreplace({sym: v}), 30))) > 1e-12:
                return False
        except (TypeError, ValueError):
            return False
    return True


def _normalize(rep, sym, root):
    """Bring a periodic root into its range: an inclination modulo π into [0, π)
    (tan θ = -√3 gives -π/3, i.e. 2π/3), an angle modulo 2π into [0, 2π)."""
    attr = rep.qinfo.get(sym, (None, None))[1]
    if attr not in ("inclination", "angle") or not (root.is_number and root.is_real):
        return root
    period = sp.pi if attr == "inclination" else 2 * sp.pi
    k = sp.floor(root / period)
    return sp.simplify(root - k * period) if k != 0 else root


def _admissible(rep, sym, root):
    if root.has(sp.I) or root.is_real is False:
        try:
            if abs(complex(sp.N(root)).imag) > 1e-10:
                return False
        except (TypeError, ValueError):
            return False
    if sym.is_positive and root.is_positive is False:
        return False
    attr = rep.qinfo.get(sym, (None, None))[1]
    if attr in ("angle", "inclination") and root.is_number and root.is_real:
        v = float(root)
        if attr == "angle" and not (0 < v <= float(sp.pi) + 1e-12):
            return False                      # an angle of a figure lies in (0, π]
        if attr == "inclination" and not (0 <= v < float(sp.pi) - 1e-12):
            return False                      # an inclination lies in [0, π)
    if sym.is_nonnegative and root.is_negative:
        return False
    trial = dict(rep.values)
    trial[sym] = root
    reach = _propagate_linear(rep, trial, sym)
    if reach is None:
        return False
    for c in rep.inequalities():
        rel = rep.evaluate(c.expr)            # e.g. y[A] > 0 with y[A] = m reads m > 0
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


_SOLVED = {}                  # (equations, unknowns) -> solutions, or None for a timeout
_SOLVED_MAX = 4096


def _solve(expr, syms):
    """``sp.solve`` with a time limit, memoised per process: a closure re-runs after
    every step, and without the memo an equation that timed out (e.g. a trigonometric
    one after TP 37) costs the full limit again at each of them."""
    key = (tuple(expr) if isinstance(expr, (list, tuple)) else expr, tuple(syms))
    if key in _SOLVED:
        if _SOLVED[key] is None:
            raise SolveTimeout()
        return [dict(d) for d in _SOLVED[key]]
    if len(_SOLVED) >= _SOLVED_MAX:
        _SOLVED.clear()
    try:
        sols = _solve_uncached(expr, syms)
    except SolveTimeout:
        _SOLVED[key] = None
        raise
    _SOLVED[key] = [dict(d) for d in sols]
    return sols


def _solve_uncached(expr, syms):
    with time_limit(SOLVE_SECONDS):
        try:
            sols = sp.solve(expr, syms, dict=True)
        except (TypeError, NotImplementedError):
            sols = _solve_abs_cases(expr, syms)
            if sols is None:
                raise
            return sols
        if not sols:                  # SymPy also misses real solutions of |u| systems, e.g.
            split = _solve_abs_cases(expr, syms)   # sqrt(2)a/2 = 1/|b|, a^2 - b^2 = 1/b^2
            if split:
                return split
        return sols


def _solve_abs_cases(expr, syms, max_abs=3):
    """Solve with each |u| replaced by +u or -u, keeping the solutions whose u has that sign.

    SymPy refuses |u| over symbols of unknown sign ("solving Abs(a) when the argument
    is not real or imaginary") or misses solutions; the sign cases are an exact split.
    Returns None (undecided) when a case degenerates (an identity or a solution family:
    p/2 + x - |p + 2x|/2 = 0 holds for every x >= -p/2, and the other case alone would
    give x = -p/2) or a case solution leaves the sign of some u undecided.
    """
    exprs = list(expr) if isinstance(expr, (list, tuple)) else [expr]
    absv = sorted(set().union(*(q.atoms(sp.Abs) for q in exprs)), key=str)
    if not absv or len(absv) > max_abs:
        return None
    out = []
    for signs in itertools.product((1, -1), repeat=len(absv)):
        cases = {ab: s * ab.args[0] for ab, s in zip(absv, signs)}
        system = [sp.expand(q.xreplace(cases)) for q in exprs]
        if any(q == 0 for q in system):
            return None
        try:
            case_sols = sp.solve(system, syms, dict=True)
        except (TypeError, NotImplementedError):
            return None
        for sol in case_sols:
            if set(sol) != set(syms) or any(v.free_symbols for v in sol.values()):
                return None
            ok = True
            for ab, s in zip(absv, signs):
                u = ab.args[0].xreplace(sol)
                if u.free_symbols:
                    return None
                v = complex(sp.N(u, 30))
                if abs(v.imag) > 1e-10 or s * v.real < -1e-12:
                    ok = False
                    break
            if ok and sol not in out:
                out.append(sol)
    return out


def _half_powers(e):
    return [p for p in e.atoms(sp.Pow) if p.exp.is_Rational and p.exp.q == 2 and p.base.free_symbols]


def _rationalized(e, syms, max_roots=3):
    """A polynomial whose real zeros include those of e, or None.

    Denominators are cleared and up to ``max_roots`` distinct square roots squared
    away one at a time (e = A + B·√u gives A² − u·B²).  Both steps only add zeros;
    the caller drops the extraneous ones by checking the original equations.
    """
    e = sp.numer(sp.together(sp.expand(e)))
    pows = _half_powers(e)
    bases = sorted({p.base for p in pows}, key=sp.default_sort_key)
    if len(bases) > max_roots or any(_half_powers(b) or b.has(sp.Abs) for b in bases):
        return None
    roots = {b: sp.Dummy("r") for b in bases}
    e = sp.numer(sp.together(sp.expand(e.xreplace({p: roots[p.base] ** int(p.exp * 2) for p in pows}))))
    for b, r in roots.items():
        try:
            rem = sp.Poly(e, r).rem(sp.Poly(r ** 2 - b, r))
        except sp.PolynomialError:
            return None
        a, c = rem.coeff_monomial(1), rem.coeff_monomial(r)
        e = sp.expand(a if c == 0 else a ** 2 - b * c ** 2)
    num = sp.numer(sp.together(e))
    try:
        sp.Poly(num, *syms)
    except sp.PolynomialError:
        return None
    return num if num.free_symbols <= set(syms) else None


def _abs_case_systems(exprs, max_abs=3):
    """The system with each |u| replaced by +u and by −u (every sign combination), or None."""
    absv = sorted(set().union(*(q.atoms(sp.Abs) for q in exprs)), key=sp.default_sort_key)
    if len(absv) > max_abs:
        return None
    out = []
    for signs in itertools.product((1, -1), repeat=len(absv)):
        cases = {ab: s * ab.args[0] for ab, s in zip(absv, signs)}
        out.append([q.xreplace(cases) for q in exprs])
    return out


def _numeric_real_solutions(polys, syms, tol=1e-7):
    """Real solutions of a zero-dimensional polynomial system by back substitution in a
    lex Gröbner basis (numerical roots), or None when that is not possible."""
    basis = sp.groebner(polys, *syms, order="lex")
    if basis.exprs == [1]:
        return []
    if not basis.is_zero_dimensional:
        return None
    partials = [{}]
    for v in reversed(syms):
        grown = []
        for part in partials:
            best = None
            for g in basis.exprs:
                if v not in g.free_symbols or not g.free_symbols <= set(part) | {v}:
                    continue
                q = sp.Poly(sp.expand(g.xreplace(part)), v)
                if q.degree() > 0 and max(abs(complex(c)) for c in q.all_coeffs()) > tol \
                        and (best is None or q.degree() < best.degree()):
                    best = q
            if best is None:
                return None
            try:
                found = best.nroots(n=15, maxsteps=100)
            except NoConvergence:
                return None
            for r in found:
                z = complex(r)
                if abs(z.imag) < tol:
                    grown.append({**part, v: sp.Float(z.real, 15)})
        partials = grown
    return partials


def missed_real_solution(exprs, syms, sols, admissible=None, tol=1e-6):
    """Whether SymPy's solution list misses a real (and ``admissible``) solution of the system.

    ``sp.solve`` drops roots it cannot write in radicals (717: |AB| = 16 with A, B on
    y^2 = 8x leaves (t + 8)·(degree 7) = 0 and only t = -8 comes back, although the
    septic has a real root near 11.24).  Systems with |u| are checked case by case
    (u ≥ 0 and u ≤ 0) and square roots are squared away (``_rationalized``);
    trigonometric equations stay undecided.  Returns True, False, or None when undecided.
    """
    systems = _abs_case_systems(exprs)
    if systems is None:
        return None
    cands = []
    for system in systems:
        polys = []
        for e in system:
            q = _rationalized(e, syms)
            if q is None:
                return None
            polys.append(q)
        try:
            found = _numeric_real_solutions(polys, syms)
        except (sp.PolynomialError, sp.polys.polyerrors.ComputationFailed, ValueError, TypeError,
                NotImplementedError):
            return None
        if found is None:
            return None
        cands += found
    known = []
    for sol in sols:
        try:
            known.append({k: complex(sp.N(v, 15)) for k, v in sol.items()})
        except (TypeError, ValueError):
            return None
    for cand in cands:
        try:
            ok = all(abs(complex(sp.N(e.xreplace(cand), 15))) < tol for e in exprs)
        except (TypeError, ValueError):
            continue
        if not ok:
            continue                  # extraneous: from squaring or a cleared denominator
        if any(all(abs(k[s] - complex(cand[s])) < tol * max(1.0, abs(k[s])) for s in syms) for k in known):
            continue
        if any((s.is_positive and cand[s] <= 0) or (s.is_nonnegative and cand[s] < -tol) for s in syms):
            continue                  # SymPy already drops these by the symbol's assumptions
        if admissible is None or admissible(cand):
            return True
    return False


def _on_two_curves(rep, point):
    """The point lies on two non-line curves with equations (a curve–curve intersection,
    for which no elimination pattern exists), so its coordinates may be substituted."""
    n = 0
    for r in rep.relations_of("on", point):
        c = rep.get(r.args[1])
        if c is not None and c.type not in ("Line", "LineSegment") and "equation" in c.attrs \
                and not _is_linear(c.attrs["equation"]):
            n += 1
    return n >= 2


def substitute_points(rep):
    changed = False
    for rel in list(rep.relations):
        if rel.kind == "not_on":                 # a point stated not to lie on a line
            point, line = (rep.find(a) for a in rel.args)
            pobj, lobj = rep.get(point), rep.get(line)
            if pobj is not None and lobj is not None and pobj.type in ("Point", "Origin") \
                    and "equation" in lobj.attrs and _is_linear(lobj.attrs["equation"]) \
                    and ("not_on", point, line) not in rep.applied:
                rep.applied.add(("not_on", point, line))
                xp, yp = rep.quantity(point, "x"), rep.quantity(point, "y")
                e = sp.expand(lobj.attrs["equation"].subs({X: xp, Y: yp}, simultaneous=True))
                changed |= rep.add_rel(sp.Ne(e, 0), f"closure:not_on({point},{line})", "ne")
            continue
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
        if not linear and not (rep.has_quantity(point, "x") or rep.has_quantity(point, "y")
                               or _on_two_curves(rep, point)):
            continue
        xp, yp = rep.quantity(point, "x"), rep.quantity(point, "y")
        if not linear and not (rep.is_determined(xp) or rep.is_determined(yp) or _on_two_curves(rep, point)
                               or _shape_determined(rep, xp) or _shape_determined(rep, yp)):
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
    eq_exprs = [sp.expand(rep.evaluate(c.expr)) for c in rep.equations()]
    for c in rep.constraints:
        if c.kind in ("ineq", "ne"):
            val = rep.evaluate(c.expr)
            if val is sp.false:
                return changed, f"violated condition {c.expr} ({c.source})"
            if isinstance(val, sp.Ne):
                d = sp.expand(val.lhs - val.rhs)
                if d != 0 and any(sp.expand(e - d) == 0 or sp.expand(e + d) == 0 for e in eq_exprs):
                    return changed, f"{d} = 0 contradicts {c.expr} ({c.source})"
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
        roots = list(dict.fromkeys(_normalize(rep, sym, sp.nsimplify(r) if r.is_Float else sp.simplify(r))
                                   for r in sols))
        roots = [r for r in roots if _admissible(rep, sym, r)]
        if not roots and not sols and _vanishes_identically(e, sym):
            continue          # an identity SymPy cannot simplify, not a contradiction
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
    for unknown in _subsystem_sets(groups):
        related = [(f, u) for f, u in groups if u <= unknown]
        if len(related) < len(unknown) or len(unknown) < 2:
            continue
        syms = sorted(unknown, key=str)
        try:
            sols = _solve([f for f, _ in related], syms)
        except (SolveTimeout, NotImplementedError, TypeError, ValueError):
            continue
        if any(set(s) != set(syms) or any(v.free_symbols for v in s.values()) for s in sols):
            continue          # a solution family with a free unknown: the isolated ones are not all
        try:
            with time_limit(SOLVE_SECONDS):
                if missed_real_solution([f for f, _ in related], syms, sols, admissible=lambda c: all(
                        _admissible(rep, k, v) for k, v in c.items())
                        and not _violates(rep, c, sp.Dummy())):
                    continue  # SymPy's list is incomplete: assigning from it would pick a root silently
        except SolveTimeout:
            pass
        good = []
        for s in sols:
            s = {k: _normalize(rep, k, v) for k, v in s.items()}
            if all(_admissible(rep, k, v) for k, v in s.items()) and not _violates(rep, s, sp.Dummy()):
                good.append(s)            # joint check: a = -5, b = 4 passes each alone but breaks a > b
        if len(good) > 1 and _indistinguishable(rep, good):
            changed |= _store_readout(rep, good[0])   # no root is chosen for the unknowns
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


def _subsystem_sets(groups, max_unknowns=4):
    """Unknown sets to try as small square systems: each equation's own unknowns,
    then connected groups of equations (sharing unknowns) with at most
    ``max_unknowns`` unknowns in all, e.g. x_A^2 = 4y_A, x_A x_M = 2y_A, y_N = -y_A,
    |x_M y_N| = 1, where no single equation has all four."""
    sets = []
    for _, u in groups:
        if u not in sets:
            sets.append(u)
    comps = []
    for _, u in groups:
        merged = set(u)
        rest = []
        for c in comps:
            if c & merged:
                merged |= c
            else:
                rest.append(c)
        comps = rest + [merged]
    for c in comps:
        if len(c) <= max_unknowns and c not in sets:
            sets.append(c)
    return [frozenset(u) for u in sets]


def _goal_readouts(rep, solution):
    """The goal read under one solution, or None when it is not fully determined there."""
    goal = rep.goal
    if goal is None:
        return None
    out = []
    for g in (goal.parts or [goal]):
        if g.expr is not None:
            e = rep.evaluate(g.expr)
        elif getattr(g, "target", None) and rep.equation_of(g.target) is not None:
            e = rep.evaluate(rep.equation_of(g.target))
        else:
            return None
        e = sp.simplify(e.xreplace(solution)) if hasattr(e, "xreplace") else e
        allowed = {X, Y} if g.expr is None else set()
        if getattr(e, "free_symbols", set()) - allowed:
            return None
        out.append(e)
    return out


def _store_readout(rep, solution):
    """Record the goal as read under ``solution`` (one of several the goal cannot tell
    apart), part by part; the unknowns themselves stay unassigned."""
    if rep.goal_readout is not None:
        return False
    read = _goal_readouts(rep, solution)
    if read is None:
        return False
    for g, v in zip(rep.goal.parts or [rep.goal], read):
        if g.kind == "value" and not goal_value_admissible(rep, v):
            return False
    rep.goal_readout = tuple(read)
    return True


def _indistinguishable(rep, solutions):
    """Solutions between which the goal cannot tell (e.g. a = ±3 when only a^2 is used).

    Satisfied constraints evaluate to 0 under every solution, so they prove nothing:
    the solutions count as equivalent only if the goal is fully determined under
    each of them and reads the same; otherwise all of them stay candidates.
    """
    ref = _goal_readouts(rep, solutions[0])
    if ref is None:
        return False
    for sol in solutions[1:]:
        got = _goal_readouts(rep, sol)
        if got is None or len(got) != len(ref):
            return False
        for a, b in zip(ref, got):
            if a.free_symbols & {X, Y} or b.free_symbols & {X, Y}:
                if sp.simplify(sp.expand(a) - sp.expand(b)) != 0:
                    return False
            elif sp.simplify(a - b) != 0:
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
    """Time-bounded symmetric reduction (see ``_reduce_symmetric``); None on timeout."""
    try:
        with time_limit(SOLVE_SECONDS):
            return _reduce_symmetric(rep, expr)
    except SolveTimeout:
        return None


def _reduce_symmetric(rep, expr):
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


def link_intercepts(rep):
    """Representation identity: the intercept of a line with an equation on the y-axis
    (x-axis) is its y (x) at x = 0 (y = 0), read once the equation exists.  Only
    when that coefficient is established nonzero; nothing else is derived."""
    from ..patterns.common import holds
    changed = False
    for (oid, attr), sym in list(rep.quantities.items()):
        if attr not in ("intercept_x", "intercept_y") or ("intercept", oid, attr) in rep.applied:
            continue
        eq = rep.equation_of(oid)
        if eq is None or not _is_linear(eq):
            continue
        poly = sp.Poly(sp.expand(rep.evaluate(eq)), X, Y)
        a, b, c = poly.coeff_monomial(X), poly.coeff_monomial(Y), poly.coeff_monomial(1)
        lead = b if attr == "intercept_y" else a
        if holds(sp.Ne(lead, 0), rep) is not True:
            continue
        rep.applied.add(("intercept", oid, attr))
        changed |= rep.add_eq(sp.expand(lead * sym + c), f"closure:{attr}[{oid}]")
    return changed


def bind_parameters(rep):
    """Back-substitution of parameter definitions (closure glue).

    An equation that is linear in exactly one attribute quantity and otherwise
    contains only problem parameters (``x[M] - x0``, ``a[C] - a``) gives that
    quantity's value in terms of the parameters.  No relation between parameters
    is derived here.
    """
    params = set(rep.params.values())
    changed = False
    for c in rep.equations():
        e = rep.evaluate(c.expr)
        fs = getattr(e, "free_symbols", set())
        if not fs or fs & {X, Y}:
            continue
        qs = [s for s in fs if s in rep.qinfo and s not in rep.values]
        if len(qs) != 1 or not (fs - {qs[0]}) <= params or not (fs - {qs[0]}):
            continue
        q = qs[0]
        try:
            if sp.degree(e, q) != 1:
                continue
        except sp.PolynomialError:
            continue
        val = sp.simplify(sp.solve(e, q)[0]) if sp.solve(e, q) else None
        if val is None or not _admissible(rep, q, val):
            continue
        rep.values[q] = val
        changed = True
    return changed


SHAPE_ATTRS = ("a", "b", "c", "p", "r")
SHAPE_TYPES = ("Ellipse", "Hyperbola", "Parabola", "Circle")


def shape_symbols(rep):
    """Problem parameters and the shape quantities a, b, c, p, r of curves."""
    out = set(rep.params.values())
    for (oid, attr), sym in rep.quantities.items():
        obj = rep.get(oid)
        if attr in SHAPE_ATTRS and obj is not None and obj.type in SHAPE_TYPES:
            out.add(sym)
    return out


def _shape_determined(rep, q):
    """The coordinate ``q`` is known up to curve shape quantities (e.g. x[F] = -c[G])."""
    unknown = rep.unknown_symbols(q)
    return bool(unknown) and q not in unknown and unknown <= shape_symbols(rep)


def bind_shape_coordinates(rep):
    """Coordinates fixed by shape quantities (closure glue, D3 of P2-D).

    An equation linear in exactly one coordinate quantity whose other symbols are
    all problem parameters or shape quantities a, b, c, p, r (``x[F1] + c[G]``)
    gives that coordinate's value, so a point such as P with PF1 ⊥ x-axis can be
    substituted into its curve.  Only coordinates are bound; no relation between
    shape quantities is derived here.
    """
    shape = shape_symbols(rep)
    changed = False
    for c in rep.equations():
        e = rep.evaluate(c.expr)
        fs = getattr(e, "free_symbols", set())
        if not fs or fs & {X, Y}:
            continue
        qs = [s for s in fs if s not in shape]
        if len(qs) != 1 or qs[0] in rep.values or rep.qinfo.get(qs[0], (None, None))[1] not in ("x", "y"):
            continue
        q = qs[0]
        rest = fs - {q}
        if not rest or rest <= set(rep.params.values()):
            continue                          # parameters only: bind_parameters' job
        try:
            if sp.degree(e, q) != 1:
                continue
        except sp.PolynomialError:
            continue
        sols = sp.solve(e, q)
        if len(sols) != 1:
            continue
        val = sp.simplify(sols[0])
        if not _admissible(rep, q, val):
            continue
        rep.values[q] = val
        changed = True
    return changed


def goal_value_admissible(rep, val):
    """A goal that is a quantity with a sign (area, length, eccentricity ...) must read so."""
    goal = rep.goal
    g = goal.expr if goal is not None else None
    if isinstance(g, sp.Symbol) and getattr(val, "is_number", False):
        aliases = [g] + [q for q, v in rep.values.items() if v == g]   # e.g. area[T] = S, goal S
        positive, negative = val.is_positive, val.is_negative
        if positive is None or negative is None:      # e.g. 3·tan(acos(11/14)/2) = 3√3/5
            try:
                z = complex(sp.N(val, 30))
            except (TypeError, ValueError):
                z = None
            if z is not None and abs(z.imag) < 1e-12 and abs(z.real) > 1e-12:
                positive, negative = z.real > 0, z.real < 0
        for q in aliases:
            if q.is_positive and not positive:
                return False
            if q.is_nonnegative and negative:
                return False
            if q in rep.qinfo and not _admissible(rep, q, val):
                return False
    return True


def evaluate_goal(rep):
    """Goal evaluation (closure glue): read a value goal through one store equation.

    When the goal expression has several unknowns but some equation of the store
    involves only those unknowns (e.g. goal k1*k2 with k1*k2 + 4 = 0), solve that
    equation for one unknown and substitute.  Accepted only if every root gives the
    same fully determined value; nothing is written back to the unknowns.
    """
    from .extract import free_parameters
    goal = rep.goal
    if goal is None or goal.kind != "value" or goal.expr is None or rep.goal_value is not None:
        return False
    free = free_parameters(rep)
    g = rep.evaluate(goal.expr)
    if not hasattr(g, "free_symbols"):
        return False
    if g.free_symbols & pair_symbols(rep):
        g = reduce_symmetric(rep, g) or g
    unknown = g.free_symbols - {X, Y} - free
    if not unknown:
        return False
    for c in (rep.equations() if len(unknown) >= 2 else []):   # one unknown: the ordinary solver's job
        e = rep.evaluate(c.expr)
        eu = getattr(e, "free_symbols", set()) - {X, Y} - free
        if not eu or not eu <= unknown:
            continue
        for sym in sorted(eu, key=str):
            try:
                sols = [d[sym] for d in _solve(e, [sym]) if sym in d]
            except (SolveTimeout, NotImplementedError, TypeError, ValueError):
                continue
            vals = {sp.simplify(g.xreplace({sym: r})) for r in sols}
            vals = {v for v in vals if goal_value_admissible(rep, v)}
            if len(vals) == 1:
                val = next(iter(vals))
                if not (getattr(val, "free_symbols", set()) - {X, Y} - free):
                    rep.goal_value = val
                    return True
    return _goal_from_system(rep, g, free)


def _goal_from_system(rep, g, free, max_unknowns=5):
    """Goal invariant under the one remaining degree of freedom of a small system.

    Collect the store equations connected to the goal's unknowns.  When there is
    exactly one more unknown than equations, solve for all but one unknown t
    (non-goal unknowns first), substitute into the goal, and accept the value if it
    does not depend on t
    and agrees over all admissible solutions (e.g. eccentricity from b^2 = a^2,
    c^2 = a^2 + b^2, e*a = c, which fixes ratios but not the scale a).
    """
    goal_syms = g.free_symbols - {X, Y} - free
    eqs, syms = [], set(goal_syms)
    grew = True
    pending = [(rep.evaluate(c.expr), c) for c in rep.equations()]
    pending = [(e, getattr(e, "free_symbols", set()) - free) for e, _ in pending]
    pending = [(e, u) for e, u in pending if u and not (u & {X, Y})]
    used = set()
    while grew:
        grew = False
        for i, (e, u) in enumerate(pending):
            if i not in used and u & syms:
                used.add(i)
                eqs.append(e)
                syms |= u
                grew = True
    if not eqs or len(syms) > max_unknowns or len(syms) != len(eqs) + 1:
        return False
    key = ("goal_system", str(g), frozenset(str(e) for e in eqs))
    if key in rep.applied:
        return False                          # this system was already tried
    rep.applied.add(key)
    order = (sorted(syms - goal_syms, key=str)[:1] + sorted(goal_syms, key=str)[:1])  # one non-goal, one goal scale
    for t in order:
        solve_for = sorted(syms - {t}, key=str)
        try:
            sols = _solve(eqs, solve_for)
        except (SolveTimeout, NotImplementedError, TypeError, ValueError):
            continue
        vals = set()
        for s in sols:
            if set(s) != set(solve_for) or not all(_admissible_param(rep, k, v, t) for k, v in s.items()):
                continue
            if _violates(rep, s, t):
                continue
            v = sp.simplify(g.xreplace(s))
            v = _with_sign(rep, v, t)
            if not goal_value_admissible(rep, v):
                continue
            if getattr(v, "free_symbols", set()) - {X, Y} - free:
                vals = None
                break
            vals.add(v)
        if vals and len(vals) == 1:
            rep.goal_value = next(iter(vals))
            return True
    return False


def _with_sign(rep, expr, t):
    """Simplify using the established sign of the free scale t (t > 0 or t < 0)."""
    from ..patterns.common import holds
    if holds(sp.Gt(t, 0), rep) is True:
        d = sp.Dummy(positive=True)
        return sp.simplify(sp.simplify(expr.xreplace({t: d})).xreplace({d: t}))
    if holds(sp.Lt(t, 0), rep) is True:
        d = sp.Dummy(negative=True)
        return sp.simplify(sp.simplify(expr.xreplace({t: d})).xreplace({d: t}))
    return expr


def _violates(rep, solution, t):
    """A system solution that breaks a stated inequality or merges two distinct points."""
    sign = holds_sign(rep, t)
    scale = {t: sp.Dummy(positive=sign > 0, negative=sign < 0)} if sign is not None else {}
    for c in rep.inequalities():
        rel = rep.evaluate(c.expr)
        if not hasattr(rel, "xreplace"):
            continue
        r = rel.xreplace(solution).xreplace(scale)
        try:
            r = sp.simplify(r)
        except (TypeError, ValueError):
            continue
        if r is sp.false:
            return True
    for obj in rep.objects.values():          # members of one point set are distinct points
        if not obj.type.endswith("Set") or len(obj.members) < 2:
            continue
        pts = []
        for m in dict.fromkeys(rep.find(m) for m in obj.members):   # F2 and its alias RightFocus(G)
            if rep.has_quantity(m, "x") and rep.has_quantity(m, "y"):
                xy = tuple(sp.simplify(rep.evaluate(rep.quantity(m, k)).xreplace(solution)) for k in ("x", "y"))
                pts.append(xy)
        for i in range(len(pts)):
            for j in range(i + 1, len(pts)):
                if all(sp.simplify(a - b) == 0 for a, b in zip(pts[i], pts[j])):
                    return True
    return False


def _admissible_param(rep, sym, val, t):
    """Admissibility of a solution value that may still contain the free scale t."""
    if val.has(sp.I):
        return False                          # complex branch (e.g. k = ±i√3/2)
    if not val.free_symbols:
        return _admissible(rep, sym, val)
    sign = holds_sign(rep, t)
    if sign is not None and val.free_symbols == {t}:
        d = sp.Dummy(positive=sign > 0, negative=sign < 0)
        v = sp.simplify(val.xreplace({t: d}))
        if v.is_real is False:
            return False
        if (sym.is_positive or _known_positive(rep, sym)) and v.is_positive is False:
            return False
    return True


def holds_sign(rep, t):
    from ..patterns.common import holds
    if holds(sp.Gt(t, 0), rep) is True:
        return 1
    if holds(sp.Lt(t, 0), rep) is True:
        return -1
    return None


def _known_positive(rep, sym):
    from ..patterns.common import holds
    return holds(sp.Gt(sym, 0), rep) is True


def link_focal_distance(rep):
    """Representation identity: c is the half focal distance, so |F1F2| = 2c for the two
    foci of a central conic in standard form (frame established)."""
    from ..patterns.common import foci
    changed = False
    for g in [o.id for o in rep.objects.values() if o.type in ("Ellipse", "Hyperbola") and "frame" in o.attrs]:
        fs = foci(rep, g)
        if len(fs) != 2:
            continue
        for obj in list(rep.objects.values()):
            role = obj.attrs.get("role")
            if obj.type == "LineSegment" and role and role[0] == "LineSegmentOf" \
                    and {rep.find(t) for t in role[1]} == set(fs) and ("focal", obj.id) not in rep.applied:
                rep.applied.add(("focal", obj.id))
                changed |= rep.add_eq(rep.quantity(obj.id, "len") - 2 * rep.quantity(g, "c"),
                                      f"closure:focal_distance[{g}]")
    return changed


def close(rep, max_rounds=10):
    """Run the closure to a fixpoint; returns None or a conflict reason."""
    for _ in range(max_rounds):
        changed = link_line_quantities(rep)
        changed |= link_intercepts(rep)
        changed |= link_focal_distance(rep)
        changed |= bind_parameters(rep)
        changed |= bind_shape_coordinates(rep)
        changed |= substitute_points(rep)
        changed |= reduce_equations(rep)
        solved, conflict = solve_store(rep)
        if conflict:
            return conflict
        disj, conflict = solve_disjunctions(rep)
        if conflict:
            return conflict
        if not (changed or solved or disj):
            evaluate_goal(rep)
            return None
    return None
