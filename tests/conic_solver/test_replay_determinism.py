"""Exact replay and search must not depend on the process's hash seed (PYTHONHASHSEED).

Each check runs in fresh subprocesses with two different seeds: set and dict order
of strings and SymPy symbols changes between them, so a binding or a state that
follows that order shows up as a different digest or a failed replay.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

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
