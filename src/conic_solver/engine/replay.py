"""Diagnostic replay of a given pattern sequence and a bounded search probe.

Replay and search may be guided by weak labels; they are offline tools for
trajectory construction and diagnosis, not the autonomous solver.

CLI:
  python3 -m src.conic_solver.engine.replay --id 2 --tps 5 21
  python3 -m src.conic_solver.engine.replay --id 2            # bounded search
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field

from ..patterns import registry
from ..representation.builder import build
from .applicator import apply_pattern
from .closure import close
from .extract import extract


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


def search(fact_expressions, query_expressions, tps=None, max_depth=6, max_nodes=200, prior=None):
    """Breadth-first search over applicable pattern instances (bounded).

    ``prior`` (e.g. the weak ``models`` labels) only reorders the pool so that
    labelled patterns are tried first; it never restricts or certifies a step.
    """
    rep, conflict = initial(fact_expressions, query_expressions)
    if conflict:
        return Trace("conflict", rep=rep)
    if rep.goal is None or not rep.goal.first_batch:
        return Trace("unsupported_goal", rep=rep)
    order = list(tps or registry.implemented())
    if prior:
        order = [t for t in dict.fromkeys(prior) if t in order] + [t for t in order if t not in prior]
    pool = [registry.get(t) for t in order if registry.get(t)]
    if prior:
        guided = _guided(rep, [registry.get(t) for t in dict.fromkeys(prior) if registry.get(t)], max_depth * 2)
        if guided is not None:
            return guided
    frontier = [(rep, [])]
    seen = set()
    nodes = 0
    if extract(rep) is not None:
        return Trace("solved", extract(rep), [], rep=rep)
    for depth in range(max_depth):
        nxt = []
        for state, steps in frontier:
            for pattern in pool:
                res = apply_pattern(state, pattern, len(steps))
                nodes += 1
                if res.status != "applied":
                    continue
                key = _fingerprint(res.rep)
                if key in seen:
                    continue
                seen.add(key)
                path = steps + [res.applied]
                ans = extract(res.rep)
                if ans is not None:
                    return Trace("solved", ans, path, rep=res.rep)
                nxt.append((res.rep, path))
                if nodes >= max_nodes:
                    break
            if nodes >= max_nodes:
                break
        frontier = nxt
        if not frontier or nodes >= max_nodes:
            break
    last = frontier[0][0] if frontier else rep
    return Trace("unresolved", extract(last, final=True), rep=last)


def _guided(rep, patterns, max_steps):
    """Greedy label-guided replay: repeatedly apply the first labelled pattern that
    yields a verified update, in any order, until the goal is answer-ready."""
    steps = []
    for _ in range(max_steps):
        if extract(rep) is not None:
            return Trace("solved", extract(rep), steps, rep=rep)
        for pattern in patterns:
            res = apply_pattern(rep, pattern, len(steps))
            if res.status == "applied":
                rep = res.rep
                steps.append(res.applied)
                break
        else:
            return None
    ans = extract(rep)
    return Trace("solved", ans, steps, rep=rep) if ans is not None else None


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
