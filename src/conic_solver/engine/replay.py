"""Diagnostic replay of a given pattern sequence and a bounded search probe.

Replay and search may be guided by weak labels; they are offline tools for
trajectory construction and diagnosis, not the autonomous solver.

CLI:
  python3 -m src.conic_solver.engine.replay --id 2 --tps 5 21
  python3 -m src.conic_solver.engine.replay --id 2            # bounded search
"""
from __future__ import annotations

import argparse
import time
from dataclasses import dataclass, field

from ..patterns import registry
from ..representation.builder import build
from .applicator import apply_pattern
from .closure import close
from .extract import extract, missed_cases


@dataclass
class Trace:
    status: str                      # solved | unresolved | unsupported_goal
    answer: object = None
    steps: list = field(default_factory=list)       # applied Attempts
    rejections: list = field(default_factory=list)  # (tp, [Attempt])
    rep: object = None


def initial(fact_expressions, query_expressions):
    rep, _ = build(fact_expressions, query_expressions)
    conflict = close(rep)
    return rep, conflict


def replay(fact_expressions, query_expressions, tps):
    rep, conflict = initial(fact_expressions, query_expressions)
    trace = Trace("unresolved", rep=rep)
    if conflict:
        trace.status = "conflict"
        return trace
    for t, tp in enumerate(tps):
        if extract(rep) is not None:
            break
        pattern = registry.get(tp)
        if pattern is None:
            trace.rejections.append((tp, "not implemented"))
            continue
        res = apply_pattern(rep, pattern, t)
        if res.status == "applied":
            rep = res.rep
            trace.steps.append(res.applied)
        else:
            trace.rejections.append((tp, res.attempts))
    trace.rep = rep
    trace.answer = extract(rep, final=True)
    trace.status = "solved" if trace.answer is not None else "unresolved"
    return trace


def search(fact_expressions, query_expressions, tps=None, max_depth=6, max_nodes=200, prior=None,
           time_budget=None):
    """Breadth-first search over applicable pattern instances (bounded).

    ``prior`` (e.g. the weak ``models`` labels) only reorders the pool so that
    labelled patterns are tried first; it never restricts or certifies a step.
    ``time_budget`` (seconds) bounds the whole search; on exhaustion the best
    state so far is returned as ``unresolved``.
    """
    deadline = None if time_budget is None else time.monotonic() + time_budget
    rep, conflict = initial(fact_expressions, query_expressions)
    if conflict:
        return Trace("conflict", rep=rep)
    if rep.goal is None or not rep.goal.first_batch:
        return Trace("unsupported_goal", rep=rep)
    order = list(tps or registry.implemented())
    if prior:
        order = [t for t in dict.fromkeys(prior) if t in order] + [t for t in order if t not in prior]
    pool = [registry.get(t) for t in order if registry.get(t)]
    starts = [(rep, [])]
    if prior:
        guided, g_rep, g_steps = _guided(rep, [registry.get(t) for t in dict.fromkeys(prior) if registry.get(t)],
                                         max_depth * 2)
        if guided is not None:
            return guided
        if g_steps:
            starts.insert(0, (g_rep, g_steps))      # continue from where the labels led
    # saturation from the furthest state: monotone accumulation, labelled patterns first
    sat = _saturate(starts[0][0], starts[0][1], pool, max_depth * 3, deadline)
    if sat is not None:                         # minimisation gets its own, smaller budget
        extra = None if time_budget is None else time.monotonic() + max(5.0, time_budget / 2)
        return minimize(fact_expressions, query_expressions, sat, extra)
    for start_rep, start_steps in starts:
        found = _bfs(start_rep, start_steps, pool, max_depth, max_nodes, deadline)
        if found.status == "solved":
            return found
    return found


def _dead_end(before, after):
    """A step that records a provably dropped solution can never lead to a complete read-out."""
    return bool(missed_cases(after)) and not missed_cases(before)


def _saturate(rep, steps0, pool, max_steps, deadline=None):
    """Greedy saturation: apply the first pattern (pool order) giving a new state, repeatedly.

    Every committed step only adds verified information, so accumulating steps
    cannot invalidate the goal; the resulting trajectory is minimised afterwards.
    """
    steps = list(steps0)
    seen = {_fingerprint(rep)}
    for _ in range(max_steps):
        if extract(rep) is not None:
            return Trace("solved", extract(rep), steps, rep=rep)
        if _expired(deadline):
            return None
        for pattern in pool:
            res = apply_pattern(rep, pattern, len(steps))
            if res.status != "applied" or _dead_end(rep, res.rep):
                continue
            key = _fingerprint(res.rep)
            if key in seen:
                continue
            seen.add(key)
            rep = res.rep
            steps.append(res.applied)
            break
        else:                                    # saturated: accept a final read-out
            # answers still written in problem parameters are not accepted by the search:
            # on v3 they were right 2 times and wrong 7 times (P2-B record)
            final = extract(rep, final=True, allow_params=False)
            return Trace("solved", final, steps, rep=rep) if final is not None else None
    return Trace("solved", extract(rep), steps, rep=rep) if extract(rep) is not None else None


def minimize(fact_expressions, query_expressions, trace, deadline=None):
    """Drop steps one at a time (last first) while replay still reaches an equivalent answer.
    Stops at the search deadline and keeps the shortest trajectory found so far."""
    from ..eval.answers import equivalent
    tps = [s.pattern for s in trace.steps]
    best = trace
    i = len(tps) - 1
    while i >= 0 and not _expired(deadline):
        cand = tps[:i] + tps[i + 1:]
        tr = replay(fact_expressions, query_expressions, cand)
        if tr.status == "solved" and not missed_cases(tr.rep) and equivalent(tr.answer, best.answer):
            tps, best = [s.pattern for s in tr.steps], tr
            i = min(i, len(tps)) - 1
        else:
            i -= 1
    return best


def _expired(deadline):
    return deadline is not None and time.monotonic() > deadline


def _bfs(rep, steps0, pool, max_depth, max_nodes, deadline=None):
    frontier = [(rep, list(steps0))]
    seen = set()
    nodes = 0
    if extract(rep) is not None:
        return Trace("solved", extract(rep), list(steps0), rep=rep)
    fallback = None       # first state whose goal has a finite candidate read-out
    for depth in range(max_depth):
        nxt = []
        for state, steps in frontier:
            if _expired(deadline):
                break
            for pattern in pool:
                res = apply_pattern(state, pattern, len(steps))
                if res.status != "applied" or _dead_end(state, res.rep):
                    continue
                key = _fingerprint(res.rep)
                if key in seen:
                    continue
                seen.add(key)
                nodes += 1           # budget counts distinct new states, not attempts
                path = steps + [res.applied]
                ans = extract(res.rep)
                if ans is not None:
                    return Trace("solved", ans, path, rep=res.rep)
                if fallback is None:
                    cand = extract(res.rep, final=True, allow_params=False)
                    if cand is not None:
                        fallback = Trace("solved", cand, path, rep=res.rep)
                nxt.append((res.rep, path))
                if nodes >= max_nodes:
                    break
            if nodes >= max_nodes:
                break
        frontier = nxt
        if not frontier or nodes >= max_nodes or _expired(deadline):
            break
    if fallback is not None:
        return fallback
    last = frontier[0][0] if frontier else rep
    return Trace("unresolved", None, rep=last)


def _guided(rep, patterns, max_steps):
    """Greedy label-guided replay: repeatedly apply the first labelled pattern that
    yields a verified update, in any order, until the goal is answer-ready."""
    steps = []
    for _ in range(max_steps):
        if extract(rep) is not None:
            return Trace("solved", extract(rep), steps, rep=rep), rep, steps
        for pattern in patterns:
            res = apply_pattern(rep, pattern, len(steps))
            if res.status == "applied":
                rep = res.rep
                steps.append(res.applied)
                break
        else:          # labels exhausted: no final read-out here, saturation continues
            return None, rep, steps
    ans = extract(rep)
    return (Trace("solved", ans, steps, rep=rep) if ans is not None else None), rep, steps


def _fingerprint(rep):
    return (frozenset((str(k), str(v)) for k, v in rep.values.items()),
            frozenset(str(c.expr) for c in rep.constraints),
            frozenset((o.id, str(o.attrs.get("frame")), str(o.attrs.get("equation"))) for o in rep.objects.values()))


def main(argv=None):
    from ..eval.answers import matches
    from ..eval.data import load_split

    ap = argparse.ArgumentParser()
    ap.add_argument("--id", type=int, required=True)
    ap.add_argument("--split", default="train")
    ap.add_argument("--tps", type=int, nargs="*")
    args = ap.parse_args(argv)
    rec = next(r for r in load_split(args.split) if r["id"] == args.id)
    print(rec["fact_expressions"], "|", rec["query_expressions"], "| gold:", rec["answer_expressions"])
    tr = replay(rec["fact_expressions"], rec["query_expressions"], args.tps) if args.tps else \
        search(rec["fact_expressions"], rec["query_expressions"])
    for s in tr.steps:
        print(f"  TP{s.pattern}:{s.mode} [{s.direction}] {s.binding}  {s.note}")
    for tp, att in tr.rejections:
        print(f"  rejected TP{tp}: {att if isinstance(att, str) else [(a.status, a.reason) for a in att]}")
    print("status:", tr.status, "answer:", tr.answer, "correct:", matches(tr.answer, rec["answer_expressions"]))


if __name__ == "__main__":
    main()
