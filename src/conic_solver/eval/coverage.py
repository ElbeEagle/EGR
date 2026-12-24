"""Coverage statistics for the parser and representation builder.

Usage: python3 -m src.conic_solver.eval.coverage [--top N]

Reports per split: parse success (G1), fully interpreted problems (G1'),
goal kinds and first-batch goal resolution (G2), plus the most frequent
uninterpreted sentence reasons.
"""
from __future__ import annotations

import argparse
import collections
import re

from ..representation.builder import build
from .data import load_all


def reason_key(reason):
    return re.sub(r"[A-Z][\w]*#\d+|\b[A-Z]\w*\(.*", "…", reason)[:90]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=25)
    args = ap.parse_args(argv)
    reasons = collections.Counter()
    for split, records in load_all().items():
        parsed = interpreted = 0
        kinds = collections.Counter()
        first_batch_total = first_batch_clean = 0
        for r in records:
            try:
                rep, p = build(r["fact_expressions"], r["query_expressions"])
            except Exception as exc:  # builder must not raise; count it
                reasons[f"CRASH {type(exc).__name__}: {exc}"[:90]] += 1
                continue
            parsed += p.ok
            interpreted += not rep.opaque
            kinds[rep.goal.kind] += 1
            for _, _, reason in rep.opaque:
                reasons[reason_key(reason)] += 1
            if rep.goal.kind == "unsupported":
                reasons["GOAL " + reason_key(rep.goal.reason)] += 1
            if rep.goal.first_batch or rep.goal.kind == "unsupported":
                first_batch_total += 1
                first_batch_clean += rep.goal.kind != "unsupported"
        n = len(records)
        print(f"{split}: n={n} parsed={parsed/n:.1%} interpreted={interpreted/n:.1%} "
              f"goal_resolved(first-batch)={first_batch_clean}/{first_batch_total} kinds={dict(kinds)}")
    print("\nTop uninterpreted reasons:")
    for k, v in reasons.most_common(args.top):
        print(f"{v:6d}  {k}")


if __name__ == "__main__":
    main()
