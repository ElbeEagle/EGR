"""Offline diagnosis of unresolved problems (where and why the solver stops).

**Diagnosis only.**  This module reads reference answers (with errata), the weak
``models`` labels and ``process``.  It serves trajectory building and batch
planning; the formal solving path must never import it.

For each problem ``locate`` records, without changing any solver state rule:
  - R_0: parse errors, opaque statements, the unexplained ``pm`` notation, goal kind;
  - label saturation: the labelled TPs applied repeatedly in label order until no
    instance adds anything (per TP: applied count, rejection statuses and reasons;
    the first labelled TP that never applies);
  - the final state: goal unknowns, and an algebraic check of whether the
    equality store already fixes the goal (lex Groebner elimination, pure algebra);
  - closure solve timeouts during the run.

CLI:
  python3 -m src.conic_solver.eval.diagnose locate --baseline data/trajectories/v3_X.jsonl --out FILE
                                                   [--ids FILE] [--workers 9]
  python3 -m src.conic_solver.eval.diagnose sample --locate FILE --n 300 --seed 10 --out FILE
  python3 -m src.conic_solver.eval.diagnose budget --ids FILE --out FILE [--budget 60] [--depth 9] [--nodes 600]
  python3 -m src.conic_solver.eval.diagnose show --id N [--locate FILE]
  python3 -m src.conic_solver.eval.diagnose extrapolate --sample FILE --labels FILE

Top-level imports are standard library only: workers import the package from a
frozen copy of ``src/`` (as in ``eval.trajectories``).
"""
from __future__ import annotations

import argparse
import collections
import json
import math
import multiprocessing as mp
import os
import random
import shutil
import signal
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

BANDS = ("full", "mid", "fast")          # baseline search time: >= budget, 1 s .. budget, < 1 s
QTYPES = ("eccentricity", "equation", "variable", "length", "coordinate", "area", "slope", "other")
LENGTH_ATTRS = {"Length", "Distance", "Perimeter", "FocalLength", "HalfFocalLength", "Radius"}
SEGMENT_OBJECTS = {"LineSegmentOf", "VectorOf", "MajorAxis", "MinorAxis", "RealAxis", "ImageinaryAxis",
                   "Diameter", "InterceptChord"}


class CapExceeded(BaseException):
    pass


# ------------------------------------------------------------------ strata
def time_band(seconds, budget=20.0):
    if seconds >= budget:
        return "full"
    return "mid" if seconds >= 1.0 else "fast"


def query_type(query):
    """Problem type from the query's operators (rules in docs/核心开发/10, 3.2)."""
    from ..lang.parser import parse_term
    from ..lang.terms import App, operators
    q = query.strip()
    if ";" in q:
        return "other"                                   # several queries
    try:
        term = parse_term(q)
    except Exception:
        return "other"
    head = term.op if isinstance(term, App) else None
    ops = operators(term)
    if head == "Eccentricity":
        return "eccentricity"
    if head == "Expression":
        return "equation"
    if head in ("Coordinate", "XCoordinate", "YCoordinate"):
        return "coordinate"
    from ..lang.vocabulary import OBJECT_OPS, PSEUDO_OPS
    measures = ops - set(OBJECT_OPS) - PSEUDO_OPS - {"sqrt"}
    objects = ops & set(OBJECT_OPS)
    if not objects and measures <= {"Abs"}:
        return "variable"                                # symbols and numbers only (a + b, k1*k2, m)
    if "Area" in measures and measures <= {"Area", "Abs"}:
        return "area"
    if measures and measures <= {"Slope", "Inclination"}:
        return "slope"
    if measures <= LENGTH_ATTRS | {"Abs"} and (measures & LENGTH_ATTRS or objects & SEGMENT_OBJECTS):
        return "length"                                  # lengths, distances, perimeters and their combinations
    return "other"


def targets(baseline):
    """Baseline records that are unresolved although every labelled TP is implemented."""
    return [r for r in baseline if r["status"] == "unresolved" and not r.get("missing_tps")]


def answer_kind(text):
    from .answers import parse_answer
    if "pm" in (text or ""):
        return "set"
    try:
        return parse_answer(text)[0]
    except Exception:
        return "unparsed"


# ------------------------------------------------------------------ label saturation
def label_saturate(facts, query, labels, max_steps=None, deadline=None, start=None):
    """Apply the labelled TPs repeatedly in label order (first new instance each time)
    until a round adds nothing, the goal is read, ``max_steps`` or ``deadline``.

    ``start`` (a representation) continues from a given state, e.g. the label
    fixpoint with the whole pool as ``labels`` (labelled TPs first)."""
    from ..engine.applicator import apply_pattern
    from ..engine.extract import extract
    from ..engine.replay import initial
    from ..patterns import registry
    rep, conflict = (start, None) if start is not None else initial(facts, query)
    order = [t for t in dict.fromkeys(labels) if registry.get(t)]
    info = {t: {"applied": 0, "outcomes": collections.Counter(), "reasons": []} for t in order}
    out = {"steps": [], "stop": "fixpoint", "tps": info, "rep": rep, "conflict": conflict}
    if conflict:
        out["stop"] = "conflict"
        return out
    max_steps = max_steps or 3 * len(order) + 6
    progress = True
    while progress:
        progress = False
        for tp in order:
            if extract(rep) is not None:
                out["stop"] = "ready"
                out["rep"] = rep
                return out
            if len(out["steps"]) >= max_steps:
                out["stop"] = "steps"
                out["rep"] = rep
                return out
            if deadline is not None and time.monotonic() > deadline:
                out["stop"] = "time"
                out["rep"] = rep
                return out
            res = apply_pattern(rep, registry.get(tp), len(out["steps"]))
            for a in res.attempts:
                info[tp]["outcomes"][a.status] += 1
                if a.status != "applied" and len(info[tp]["reasons"]) < 4:
                    r = (a.status, a.mode, a.reason[:160])
                    if r not in info[tp]["reasons"]:
                        info[tp]["reasons"].append(r)
            if res.status == "applied":
                rep = res.rep
                info[tp]["applied"] += 1
                out["steps"].append(f"{tp}:{res.applied.mode}")
                progress = True
    out["rep"] = rep
    if extract(rep) is not None:
        out["stop"] = "ready"
    return out


# ------------------------------------------------------------------ algebraic check
def _polys(exprs, syms):
    """Polynomial forms (denominators cleared, square roots squared away) or None."""
    from ..engine.closure import _rationalized
    out = []
    for e in exprs:
        p = _rationalized(e, syms)
        if p is None:
            return None
        out.append(p)
    return out


def _nonzero_conditions(rep, reach, limit=8):
    """Expressions known to be non-zero: the store's ``!=`` conditions and the positive
    quantities, used to drop degenerate components (A = B, a = 0) from the check."""
    import sympy as sp
    out = []
    for c in rep.constraints:
        rel = rep.evaluate(c.expr) if c.kind == "ne" else None
        if isinstance(rel, sp.Ne):
            d = sp.expand(rel.lhs - rel.rhs)
            if d.free_symbols and d.free_symbols <= reach:
                out.append(d)
    out += [s for s in sorted(reach, key=str) if s.is_positive]
    return out[:limit]


def _target_check(rep, expr, eqs, free, seconds, is_goal):
    """Whether the equality store fixes ``expr``: eliminate everything but T = expr."""
    import sympy as sp
    from ..engine.closure import SolveTimeout, _abs_case_systems, goal_value_admissible, time_limit
    from ..representation.model import X, Y
    e = rep.evaluate(expr)
    unknown = getattr(e, "free_symbols", set()) - {X, Y} - free
    if not unknown:
        return {"status": "determined", "value": str(e)}
    trig = (sp.sin, sp.cos, sp.tan, sp.asin, sp.acos, sp.atan, sp.log, sp.exp)
    if e.has(*trig):
        return {"status": "nonpoly", "why": "trigonometric goal"}
    # equations with trigonometric terms are left out: if the rest fixes the target to
    # finitely many values, the whole store does too (a larger ideal has fewer zeros)
    dropped = sum(1 for q in eqs if q.has(*trig))
    eqs = [q for q in eqs if not q.has(*trig)]
    comp, reach = [], set(unknown)
    grew = True
    while grew:
        grew = False
        for q in eqs:
            if q not in comp and q.free_symbols & reach:
                comp.append(q)
                reach |= q.free_symbols
                grew = True
    reach -= free
    if reach & {X, Y}:
        return {"status": "nonpoly", "why": "x, y in store"}
    if not comp:
        return {"status": "underdetermined", "unknowns": len(reach), "equations": 0}
    t = sp.Dummy("T")
    syms = sorted(reach, key=str)
    # w*d - 1 = 0 says d != 0 (Rabinowitsch); the w are eliminated with the rest
    nonzero = _nonzero_conditions(rep, reach)
    ws = [sp.Dummy(f"w{i}") for i in range(len(nonzero))]
    extra = [w * d - 1 for w, d in zip(ws, nonzero)]
    syms = ws + syms
    cases = _abs_case_systems(comp + extra + [t - e])
    if cases is None:
        return {"status": "nonpoly", "why": "more than 3 |u|", "unknowns": len(reach), "equations": len(comp)}
    roots, statuses = [], set()
    try:
        with time_limit(seconds):
            for case in cases:
                polys = _polys(case, syms + [t])
                if polys is None:
                    statuses.add("nonpoly")
                    continue
                basis = sp.groebner(polys, *syms, t, order="lex")
                if basis.exprs == [1]:
                    statuses.add("inconsistent")
                    continue
                elim = [g for g in basis.exprs if g.free_symbols <= {t}]
                if not elim:
                    statuses.add("underdetermined")
                    continue
                statuses.add("finite")
                poly = sp.Poly(elim[0], t)
                try:
                    rs = sp.solve(poly.as_expr(), t) if poly.degree() <= 4 else []
                except Exception:
                    rs = []
                if not rs:
                    rs = [sp.Float(complex(z).real, 12) for z in poly.nroots(n=15, maxsteps=200)
                          if abs(complex(z).imag) < 1e-9]
                for r in rs:
                    try:
                        z = complex(sp.N(r))
                    except (TypeError, ValueError):
                        continue
                    if abs(z.imag) > 1e-9:
                        continue
                    if is_goal and not goal_value_admissible(rep, sp.nsimplify(r) if r.is_Float else r):
                        continue
                    if isinstance(e, sp.Symbol) and e.is_positive and z.real <= 0:
                        continue
                    if all(abs(z.real - complex(sp.N(o)).real) > 1e-9 for o in roots):
                        roots.append(r)
    except SolveTimeout:
        return {"status": "timeout", "unknowns": len(reach), "equations": len(comp)}
    except Exception as exc:
        return {"status": "error", "why": f"{type(exc).__name__}: {str(exc)[:80]}"}
    # a consistent sign case that leaves the target free means the store does not fix it
    if "underdetermined" in statuses:
        status = "underdetermined"
    elif "finite" in statuses:
        status = "unique" if len(roots) == 1 else ("none_admissible" if not roots else "finite")
    elif "nonpoly" in statuses:
        status = "nonpoly"
    else:
        status = "inconsistent"
    return {"status": status, "roots": [str(r) for r in roots[:6]], "unknowns": len(reach),
            "equations": len(comp), "dropped_trig": dropped}


def _membership_equations(rep, known):
    """A recorded point-on-curve (or line) fact written as an equation: the point's
    coordinate symbols put into the object's equation.  Only for points whose
    coordinate symbols exist; the closure itself does this only for points with
    determined coordinates (``substitute_points``)."""
    import sympy as sp
    from ..representation.model import X, Y
    out = []
    for r in rep.relations:
        if r.kind != "on" or len(r.args) != 2:
            continue
        p, g = (rep.find(a) if isinstance(a, str) else a for a in r.args)
        eq = rep.equation_of(g) if isinstance(g, str) else None
        if eq is None or not (rep.has_quantity(p, "x") and rep.has_quantity(p, "y")):
            continue
        e = sp.expand(rep.evaluate(sp.sympify(eq).xreplace({X: rep.quantity(p, "x"), Y: rep.quantity(p, "y")})))
        e = rep.evaluate(e)
        if e != 0 and not e.free_symbols & {X, Y} and e not in known and e not in out:
            out.append(e)
    return out


def algebraic_check(rep, reference=None, seconds=15):
    """Does the equality store (pure algebra, inequalities only filter roots) fix the goal?

    Per goal target: ``determined`` (already in the state), ``unique`` / ``finite``
    (elimination leaves one / several admissible values), ``underdetermined``
    (information is missing), ``inconsistent``, ``nonpoly``, ``timeout``, ``missing``
    (no equation or coordinates to read).  For value goals the reference answer is
    compared with the roots (``matches``)."""
    import sympy as sp
    from ..engine.extract import free_parameters
    from ..representation.model import X, Y
    goal = rep.goal
    if goal is None or not goal.first_batch:
        return {"status": "no_goal"}
    free = free_parameters(rep)
    eqs = []
    for c in rep.equations():
        e = sp.expand(rep.evaluate(c.expr))
        if e != 0 and not e.free_symbols & {X, Y}:
            eqs.append(e)
    eqs += _membership_equations(rep, eqs)
    parts = goal.parts or [goal]
    found = []
    for g in parts:
        if g.kind == "value":
            found.append(("value", g.expr, True))
            continue
        members = [g.target]
        if g.kind.endswith("_set"):
            obj = rep.get(g.target)
            members = list(obj.members) if obj is not None and obj.members else []
            if not members:
                found.append(("missing", "no members", False))
        for oid in members:
            if g.kind.startswith("equation"):
                eq = rep.equation_of(oid)
                if eq is None:
                    found.append(("missing", f"no equation for {oid}", False))
                    continue
                syms = sorted(rep.evaluate(eq).free_symbols - {X, Y} - free, key=str)
                found.extend(("equation", s, False) for s in syms)
                if not syms:
                    found.append(("equation", sp.Integer(0), False))
            else:
                if not (rep.has_quantity(oid, "x") and rep.has_quantity(oid, "y")):
                    found.append(("missing", f"no coordinates for {oid}", False))
                    continue
                found.extend(("coordinate", rep.quantity(oid, a), False) for a in ("x", "y"))
    details = []
    for kind, expr, is_goal in found:
        if kind == "missing":
            details.append({"target": expr, "status": "missing"})
            continue
        d = _target_check(rep, expr, eqs, free, seconds, is_goal and len(parts) == 1)
        d["target"] = str(expr)
        details.append(d)
    order = ["missing", "inconsistent", "underdetermined", "timeout", "nonpoly", "error", "none_admissible",
             "finite", "unique", "determined"]
    status = min((d["status"] for d in details), key=order.index) if details else "missing"
    out = {"status": status, "targets": details[:8]}
    if reference is not None and goal.kind == "value":
        out["matches"] = _value_matches(reference, details[0] if details else {})
    return out


def _value_matches(reference, detail):
    import sympy as sp
    from .answers import parse_answer
    try:
        kind, gold = parse_answer(reference)
        if kind != "value":
            return None
        g = complex(sp.N(gold))
    except Exception:
        return None
    vals = detail.get("roots") or ([detail["value"]] if "value" in detail else [])
    for v in vals:
        try:
            if abs(complex(sp.N(sp.sympify(v))) - g) < 1e-6:
                return True
        except Exception:
            continue
    return False


# ------------------------------------------------------------------ one problem
def r0_signals(facts, query):
    from ..representation.builder import PM, build
    rep, parsed = build(facts, query)
    uses_pm = PM in set(rep.params.values()) or any(PM in c.expr.free_symbols for c in rep.constraints
                                                    if hasattr(c.expr, "free_symbols"))
    goal = rep.goal
    return {"parse_errors": [str(e)[:160] for e in parsed.errors],
            "opaque": [(t[:120], r[:120]) for _, t, r in rep.opaque],
            "pm": bool(uses_pm or "pm" in facts),
            "goal_kind": goal.kind if goal else None}


def locate_one(rec, base=None, sat_seconds=45.0, check_seconds=15.0):
    """The diagnosis record of one problem (runs in a worker or inline)."""
    from ..engine import closure
    from ..engine.extract import extract, free_parameters
    from ..representation.model import X, Y
    from .answers import matches
    from .data import reference_answer
    timeouts = [0]
    original = closure._solve_uncached

    def counting(expr, syms):            # diagnosis-only wrapper: counts closure solve timeouts
        try:
            return original(expr, syms)
        except closure.SolveTimeout:
            timeouts[0] += 1
            raise
    closure._solve_uncached = counting
    t0 = time.time()
    try:
        reference = reference_answer(rec, use_errata=True)
        out = {"id": rec["id"], "qtype": query_type(rec["query_expressions"]), "labels": list(rec.get("models", [])),
               "reference": reference, "answer_kind": answer_kind(reference)}
        if base is not None:
            out["baseline_seconds"] = base["search"]["seconds"]
            out["band"] = time_band(base["search"]["seconds"], base["search"].get("budget", 20.0))
        out["r0"] = r0_signals(rec["fact_expressions"], rec["query_expressions"])
        sat = label_saturate(rec["fact_expressions"], rec["query_expressions"], rec.get("models", []),
                             deadline=time.monotonic() + sat_seconds)
        rep = sat["rep"]
        ans = extract(rep, final=True, allow_params=True) if not sat["conflict"] else None
        first = next((t for t, v in sat["tps"].items() if not v["applied"]), None)
        out["sat"] = {"stop": sat["stop"], "conflict": sat["conflict"], "steps": sat["steps"],
                      "answer": str(ans) if ans is not None else None,
                      "matches": (bool(matches(ans, reference)) if ans is not None else None),
                      "first_unapplied": first,
                      "tps": {str(t): {"applied": v["applied"], "outcomes": dict(v["outcomes"]),
                                       "reasons": v["reasons"]} for t, v in sat["tps"].items()}}
        if not sat["conflict"] and sat["stop"] != "ready":
            from ..patterns import registry
            # TP 37 is left out: its parametrisation only adds trigonometric equations, which
            # the algebraic check leaves out, and it slows the closure (08, 7.2)
            pool = [t for t in dict.fromkeys(list(rec.get("models", [])) + registry.implemented()) if t != 37]
            more = label_saturate(rec["fact_expressions"], rec["query_expressions"], pool, max_steps=21,
                                  deadline=time.monotonic() + sat_seconds, start=rep)
            ans2 = extract(more["rep"], final=True, allow_params=True)
            out["pool"] = {"stop": more["stop"], "steps": more["steps"],
                           "answer": str(ans2) if ans2 is not None else None,
                           "matches": (bool(matches(ans2, reference)) if ans2 is not None else None),
                           "check": algebraic_check(more["rep"], reference, check_seconds)}
        if not sat["conflict"]:
            free = free_parameters(rep)
            g = rep.goal
            unknown = set()
            for part in (g.parts or [g]) if g else []:
                if part.expr is not None:
                    unknown |= getattr(rep.evaluate(part.expr), "free_symbols", set())
            out["final"] = {"goal_unknowns": sorted(str(s) for s in unknown - free - {X, Y}),
                            "assumptions": [a[0][:80] for a in rep.assumptions],
                            "equations": len(rep.equations()), "values": len(rep.values),
                            "candidates": sorted(str(s) for s in rep.candidates)}
            out["check"] = algebraic_check(rep, reference, check_seconds)
        out["closure_timeouts"] = timeouts[0]
        out["auto"] = auto_category(out)
    finally:
        closure._solve_uncached = original
    out["seconds"] = round(time.time() - t0, 2)
    return out


def auto_category(d):
    """A first, mechanical guess; manual attribution (docs/核心开发/10, section 2) decides."""
    r0, sat, pool = d.get("r0", {}), d.get("sat", {}), d.get("pool") or {}
    check = pool.get("check") or d.get("check", {})
    if d.get("answer_kind") in ("set", "interval"):
        return "B2?"
    if r0.get("parse_errors"):
        return "R-parse?"
    if r0.get("pm"):
        return "R-pm?"
    if r0.get("opaque"):
        return "R-opaque?"
    if sat.get("matches") or pool.get("matches"):
        return "S?"
    if sat.get("answer") is not None or pool.get("answer") is not None:
        return "readout?"
    st = check.get("status")
    if st == "determined":
        return "E?"
    if st == "unique":
        return "D?" if check.get("matches") is False else "C?"
    if st in ("finite", "none_admissible"):
        return "C-sym?"
    if st == "missing":
        return "K/M?"
    if st == "underdetermined":
        return "M/K?"
    return "U?"


# ------------------------------------------------------------------ workers
def _snapshot():
    snap = tempfile.mkdtemp(prefix="conic_diag_")
    shutil.copytree(ROOT / "src", Path(snap) / "src", ignore=shutil.ignore_patterns("__pycache__"))
    for d in ("model", "data", "Conic10K"):
        os.symlink(ROOT / d, Path(snap) / d)
    return snap


def _init(snapshot):
    for name in [m for m in sys.modules if m == "src" or m.startswith("src.")]:
        del sys.modules[name]
    sys.path.insert(0, snapshot)
    signal.signal(signal.SIGVTALRM, _cap)


def _cap(signum, frame):
    raise CapExceeded()


def _locate_job(args):
    rec, base, cap = args
    from src.conic_solver.eval import diagnose as D
    signal.setitimer(signal.ITIMER_VIRTUAL, cap)
    try:
        out = D.locate_one(rec, base)
        signal.setitimer(signal.ITIMER_VIRTUAL, 0)
        return out
    except CapExceeded:
        return {"id": rec["id"], "error": "cap"}
    except Exception as exc:
        signal.setitimer(signal.ITIMER_VIRTUAL, 0)
        return {"id": rec["id"], "error": f"{type(exc).__name__}: {str(exc)[:160]}"}


def _budget_job(args):
    rec, params, cap = args
    from src.conic_solver.engine.replay import search
    from src.conic_solver.eval.answers import matches
    from src.conic_solver.eval.data import reference_answer
    t0 = time.time()
    signal.setitimer(signal.ITIMER_VIRTUAL, cap)
    try:
        tr = search(rec["fact_expressions"], rec["query_expressions"], max_depth=params["depth"],
                    max_nodes=params["nodes"], prior=rec.get("models"), time_budget=params["budget"],
                    minimize_result=False)
        signal.setitimer(signal.ITIMER_VIRTUAL, 0)
        out = {"id": rec["id"], "status": tr.status, "tps": [a.pattern for a in tr.steps]}
        if tr.status == "solved":
            ok_official = bool(rec["answer_expressions"].strip()) and matches(tr.answer, rec["answer_expressions"])
            ok_errata = matches(tr.answer, reference_answer(rec, use_errata=True))
            out.update(answer=str(tr.answer), correct=bool(ok_official or ok_errata),
                       reference="official" if ok_official else ("errata" if ok_errata else None))
    except CapExceeded:
        out = {"id": rec["id"], "status": "timeout"}
    except Exception as exc:
        signal.setitimer(signal.ITIMER_VIRTUAL, 0)
        out = {"id": rec["id"], "status": "crash", "error": f"{type(exc).__name__}: {str(exc)[:160]}"}
    out["seconds"] = round(time.time() - t0, 2)
    out["params"] = params
    return out


def _run(jobs, fn, workers, path):
    snap = _snapshot()
    done = []
    try:
        ctx = mp.get_context("spawn")
        with ctx.Pool(workers, initializer=_init, initargs=(snap,), maxtasksperchild=25) as pool, \
                open(path, "w", encoding="utf-8") as f:
            t0 = time.time()
            for i, rec in enumerate(pool.imap_unordered(fn, jobs), 1):
                done.append(rec)
                f.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
                f.flush()
                if i % 100 == 0 or i == len(jobs):
                    print(f"[{i}/{len(jobs)} {time.time() - t0:.0f}s]", flush=True)
    finally:
        shutil.rmtree(snap, ignore_errors=True)
    done.sort(key=lambda r: r["id"])
    Path(path).write_text("".join(json.dumps(r, ensure_ascii=False, default=str) + "\n" for r in done),
                          encoding="utf-8")
    return done


def _load_jsonl(path):
    return [json.loads(x) for x in Path(path).read_text(encoding="utf-8").splitlines() if x.strip()]


def locate(baseline_path, out, ids=None, workers=9, cap=120):
    from .data import load_v3
    base = {r["id"]: r for r in targets(_load_jsonl(baseline_path))}
    keep = set(json.loads(Path(ids).read_text())) if ids else set(base)
    recs = [r for r in load_v3() if r["id"] in keep and r["id"] in base]
    return _run([(r, base[r["id"]], cap) for r in recs], _locate_job, workers, out)


def budget(ids, out, budget_s=60.0, depth=9, nodes=600, workers=9):
    from .data import load_v3
    keep = set(json.loads(Path(ids).read_text()))
    params = {"budget": budget_s, "depth": depth, "nodes": nodes}
    recs = [r for r in load_v3() if r["id"] in keep]
    return _run([(r, params, 3 * budget_s) for r in recs], _budget_job, workers, out)


# ------------------------------------------------------------------ sampling and extrapolation
def stratified_sample(records, n=300, seed=10, minimum=2):
    """Proportional allocation over (band, qtype) strata, at least ``minimum`` per
    stratum (or all of a smaller one); within a stratum ``random.Random(seed).sample``
    over ids sorted ascending, strata visited in sorted order."""
    strata = collections.defaultdict(list)
    for r in records:
        strata[(r["band"], r["qtype"])].append(r["id"])
    total = len(records)
    keys = sorted(strata)
    quota = {k: n * len(strata[k]) / total for k in keys}
    alloc = {k: int(quota[k]) for k in keys}
    for k in sorted(keys, key=lambda k: -(quota[k] - alloc[k]))[: n - sum(alloc.values())]:
        alloc[k] += 1
    for k in keys:
        alloc[k] = min(len(strata[k]), max(alloc[k], minimum))
    rng = random.Random(seed)
    out = []
    for k in keys:
        for pid in sorted(rng.sample(sorted(strata[k]), alloc[k])):
            out.append({"id": pid, "band": k[0], "qtype": k[1], "N_h": len(strata[k]), "n_h": alloc[k]})
    return out


def extrapolate(sample, labels, field="primary", z=1.96):
    """Stratified estimate and approximate 95% range of each category's count in the
    population (normal approximation with finite-population correction; the lower
    end is at least the number seen in the sample)."""
    lab = {r["id"]: r for r in labels}
    strata = collections.defaultdict(list)
    for s in sample:
        if s["id"] in lab:
            strata[(s["band"], s["qtype"])].append((s, lab[s["id"]]))
    sizes = {k: v[0][0]["N_h"] for k, v in strata.items()}
    cats = sorted({l[field] for l in labels if l["id"] in {s["id"] for s in sample}})
    out = {}
    for c in cats:
        est, var, seen = 0.0, 0.0, 0
        for k, items in strata.items():
            N, n = sizes[k], len(items)
            hits = sum(1 for _, l in items if l[field] == c)
            seen += hits
            p = hits / n
            est += N * p
            if n > 1:
                var += N * N * (1 - n / N) * p * (1 - p) / (n - 1)
        half = z * math.sqrt(var)
        out[c] = {"sample": seen, "estimate": round(est), "low": max(seen, round(est - half)),
                  "high": round(est + half)}
    return out


# ------------------------------------------------------------------ show
def show(pid, locate_path=None):
    """Human-readable dump of one problem for manual attribution."""
    from .data import load_v3, reference_answer
    rec = next(r for r in load_v3() if r["id"] == pid)
    print(f"# {pid}  labels {rec.get('models')}")
    print("TEXT:", rec["text"])
    print("FACTS:", rec["fact_expressions"])
    print("QUERY:", rec["query_expressions"], "| ANSWER:", rec["answer_expressions"],
          "| REF:", reference_answer(rec, use_errata=True))
    print("PROCESS:", rec.get("process", ""))
    d = None
    if locate_path:
        d = next((x for x in _load_jsonl(locate_path) if x["id"] == pid), None)
    if d is None:
        d = locate_one(rec)
    print(json.dumps(d, ensure_ascii=False, indent=1, default=str))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("locate")
    a.add_argument("--baseline", required=True)
    a.add_argument("--out", required=True)
    a.add_argument("--ids")
    a.add_argument("--workers", type=int, default=9)
    s = sub.add_parser("sample")
    s.add_argument("--locate", required=True)
    s.add_argument("--n", type=int, default=300)
    s.add_argument("--seed", type=int, default=10)
    s.add_argument("--out", required=True)
    b = sub.add_parser("budget")
    b.add_argument("--ids", required=True)
    b.add_argument("--out", required=True)
    b.add_argument("--budget", type=float, default=60.0)
    b.add_argument("--depth", type=int, default=9)
    b.add_argument("--nodes", type=int, default=600)
    b.add_argument("--workers", type=int, default=9)
    w = sub.add_parser("show")
    w.add_argument("--id", type=int, required=True)
    w.add_argument("--locate")
    e = sub.add_parser("extrapolate")
    e.add_argument("--sample", required=True)
    e.add_argument("--labels", required=True)
    e.add_argument("--field", default="primary")
    args = ap.parse_args(argv)
    if args.cmd == "locate":
        locate(args.baseline, args.out, args.ids, args.workers)
    elif args.cmd == "sample":
        from .data import load_v3
        queries = {r["id"]: r["query_expressions"] for r in load_v3()}
        located = [r for r in _load_jsonl(args.locate) if "band" in r]
        for r in located:                       # current type rules (3.2), not the ones the run used
            r["qtype"] = query_type(queries[r["id"]])
        smp = stratified_sample(located, args.n, args.seed)
        Path(args.out).write_text("".join(json.dumps(x) + "\n" for x in smp), encoding="utf-8")
        print(len(smp), "sampled")
    elif args.cmd == "budget":
        budget(args.ids, args.out, args.budget, args.depth, args.nodes, args.workers)
    elif args.cmd == "show":
        show(args.id, args.locate)
    else:
        print(json.dumps(extrapolate(_load_jsonl(args.sample), _load_jsonl(args.labels), args.field),
                         ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
