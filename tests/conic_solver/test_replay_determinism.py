"""Exact replay must reproduce what search saw, in any process (07).

* Hash seed: the seed checks run in fresh subprocesses with two different seeds; set
  and dict order of strings and SymPy symbols changes between them, so a binding or a
  state that follows that order shows up as a different digest or a failed replay.
* Read-only binding: ``bind`` must not change the live state, else search sees symbols
  that an exact replay of the recorded steps never creates (3036).
* Solve time limit: counted in CPU time, so machine load does not change a result.
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from src.conic_solver.engine.applicator import BindMutation, apply_pattern
from src.conic_solver.engine.closure import SolveTimeout, time_limit
from src.conic_solver.engine.replay import initial, replay_steps, search
from src.conic_solver.eval.data import load_v3
from src.conic_solver.patterns import registry
from src.conic_solver.patterns.base import Mode, Pattern, Update

ROOT = Path(__file__).resolve().parents[2]

# recorded instances (v3_5956f9c-dirty export); 3166 replayed only under seed 3 before
# TP 62 ordered the two lengths of the stated ratio
TRAJECTORIES = {
    3166: [
        {"tp": 3, "mode": "read_x", "binding": {"curve": "C"}},
        {"tp": 62, "mode": "ratio", "binding": {"eq": "-3*len[LineSegmentOf(A,F)] + len[LineSegmentOf(B,F)]",
                                                "lam": "1/3", "p": "A", "q": "B", "r": "F"}},
        {"tp": 13, "mode": "relate", "binding": {"curve": "C"}},
    ],
}

SCRIPT = r"""
import hashlib, json, sys
from src.conic_solver.engine.replay import replay_steps, search
from src.conic_solver.eval.data import load_v3

def digest(rep):
    parts = [f"{o.id}|{o.type}|{o.term}|{o.members}|{o.attrs}" for o in rep.objects.values()]
    parts += [f"{r.kind}{r.args}" for r in rep.relations]
    parts += [f"{c.kind}:{c.expr}:{c.source}" for c in rep.constraints]
    parts += [f"{k}={v}" for k, v in rep.values.items()]
    parts += [f"{k}={v}" for k, v in rep.candidates.items()]
    return hashlib.sha1("\n".join(parts).encode()).hexdigest()

job = json.loads(sys.argv[1])
rec = next(r for r in load_v3() if r["id"] == job["id"])
if job["kind"] == "replay":
    tr = replay_steps(rec["fact_expressions"], rec["query_expressions"], job["steps"])
else:
    tr = search(rec["fact_expressions"], rec["query_expressions"], max_depth=7, max_nodes=300,
                prior=rec.get("models"))
steps = [[s.pattern, s.mode, {k: str(v) for k, v in sorted(s.binding.items())}] for s in tr.steps]
print(json.dumps({"status": tr.status, "answer": str(tr.answer), "steps": steps, "digest": digest(tr.rep)}))
"""


def _run(job, seed):
    env = dict(os.environ, PYTHONHASHSEED=str(seed))
    out = subprocess.run([sys.executable, "-c", SCRIPT, json.dumps(job)], cwd=ROOT, env=env,
                         capture_output=True, text=True, timeout=600)
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_recorded_replay_is_independent_of_hash_seed():
    for pid, steps in TRAJECTORIES.items():
        a, b = (_run({"kind": "replay", "id": pid, "steps": steps}, seed) for seed in (0, 1))
        assert a["status"] == "solved", (pid, a)
        assert a == b, pid


def test_search_is_independent_of_hash_seed():
    a, b = (_run({"kind": "search", "id": 3166}, seed) for seed in (0, 1))
    assert a["status"] == "solved"
    assert a == b


RECORDS = {r["id"]: r for r in load_v3()}


def test_search_trajectory_replays_exactly():
    # 398 uses TP 56 base_height, 3795 is a state where TP 37 parametrize is enumerated;
    # both binds used to create coordinate symbols on the live state
    # 3473: TP 23 creates lam[G] (P2-E); 6711: TP 3 write_x (P2-F); 6559: opening read from a
    # point of the directrix, 3466: a Curve read as an ellipse (P2-G)
    for pid in (398, 3795, 3473, 6711, 6559, 3466):
        r = RECORDS[pid]
        tr = search(r["fact_expressions"], r["query_expressions"], max_depth=7, max_nodes=300, prior=r.get("models"))
        again = replay_steps(r["fact_expressions"], r["query_expressions"], tr.steps)
        assert tr.status == again.status == "solved", pid
        assert str(again.answer) == str(tr.answer), pid


def test_bind_does_not_create_coordinates():
    # 3036: P on the ellipse with open coordinates; TP 37's bind must not add x[P], y[P]
    r = RECORDS[3036]
    rep, _ = initial(r["fact_expressions"], r["query_expressions"])
    before = set(rep.quantities)
    for tp in (37, 56):
        for mode in registry.get(tp).modes:
            list(mode.bind(rep))
    assert set(rep.quantities) == before
    assert not rep.has_quantity("P", "x")


def test_mutating_bind_is_an_error():
    def bind(rep):
        rep.quantity("P", "x")                   # creates a symbol: not allowed in bind
        return []
    pattern = Pattern(999, "Mutating", [Mode("probe", "G2A", bind, lambda rep, b: Update())])
    r = RECORDS[3036]
    rep, _ = initial(r["fact_expressions"], r["query_expressions"])
    with pytest.raises(BindMutation):
        apply_pattern(rep, pattern, 0)


def test_solve_time_limit_counts_cpu_time():
    with time_limit(0.2):
        time.sleep(0.4)                          # waiting (as under load) uses no CPU: no timeout
    with pytest.raises(SolveTimeout):
        with time_limit(0.2):
            t0 = time.process_time()
            while time.process_time() - t0 < 2:
                pass
