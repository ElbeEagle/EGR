"""Verified trajectory dataset (offline training data for the pattern predictor).

For every v3 record: label-guided bounded search, verification against the
reference answer, instance-level minimisation, and one JSON record with the
canonical trajectory (TP + mode + direction + binding per step), its difference
from the weak ``models`` labels and its provenance.  The original data files are
never modified; the dataset is derived and regenerable (one version per export).

CLI:
  python3 -m src.conic_solver.eval.trajectories export [--out data/trajectories] [--subset all|ids:FILE]
                                                       [--workers 9] [--budget 20] [--min-budget 60]
  python3 -m src.conic_solver.eval.trajectories compare OLD.jsonl NEW.jsonl

Workers import the package from a frozen copy of ``src/`` taken at start, so the
code may be edited while an export runs.  Top-level imports are standard library
only for that reason.
"""
from __future__ import annotations

import argparse
import collections
import json
import multiprocessing as mp
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SEARCH = {"max_depth": 7, "max_nodes": 300}


class CapExceeded(BaseException):      # BaseException: not swallowed by `except Exception`
    pass


# ------------------------------------------------------------------ provenance
def code_version(root=ROOT):
    """Short commit id and whether src/ has uncommitted changes."""
    def git(*args):
        return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True).stdout.strip()
    commit = git("rev-parse", "--short", "HEAD") or "unknown"
    dirty = bool(git("status", "--porcelain", "--", "src"))
    return {"commit": commit, "dirty": dirty}


# ------------------------------------------------------------------ one record
def label_diff(models, tps, implemented):
    """How the canonical TP sequence differs from the weak labels."""
    lab, used = list(dict.fromkeys(models)), list(dict.fromkeys(tps))
    shared_lab = [t for t in lab if t in used]
    shared_used = [t for t in used if t in lab]
    unused = [t for t in lab if t not in used]
    return {
        "added": sorted(set(used) - set(lab)),
        "unused_implemented": sorted(t for t in unused if t in implemented),
        "unused_unimplemented": sorted(t for t in unused if t not in implemented),
        "order_changed": shared_lab != shared_used,
        "same_set": set(lab) == set(used),
    }


def step_record(t, attempt, names):
    from ..engine.applicator import binding_signature
    return {"t": t, "tp": attempt.pattern, "name": names.get(attempt.pattern, ""), "mode": attempt.mode,
            "direction": attempt.direction, "binding": binding_signature(attempt.binding), "note": attempt.note}


def build_record(rec, trace, seconds, params, version, errata):
    """The dataset entry for one problem from a (minimised) search trace."""
    from ..eval.answers import matches
    from ..eval.data import reference_answer
    from ..patterns import registry
    implemented = set(registry.PATTERNS)
    out = {"id": rec["id"], "split": rec.get("split", "train"), "weak_models": list(rec.get("models", [])),
           "search": dict(params, seconds=round(seconds, 2)), "code_version": version}
    status = trace.status
    if status == "solved":
        official = rec["answer_expressions"]
        corrected = reference_answer(rec, use_errata=True, errata=errata)
        if not official.strip() and not corrected.strip():
            status = "no_gold"
        elif official.strip() and matches(trace.answer, official):
            out["reference"] = "official"
        elif corrected != official and matches(trace.answer, corrected):
            out["reference"] = "errata"
        else:
            status = "wrong"
        out["answer"] = str(trace.answer)
        out["assumptions"] = [a[0] for a in trace.rep.assumptions] if trace.rep is not None else []
        steps = [step_record(t, a, registry.NAMES) for t, a in enumerate(trace.steps)]
        out["trajectory"] = steps
        out["tps"] = [s["tp"] for s in steps]
        out["minimized"] = bool(getattr(trace, "minimized", False))
        out["steps_before_min"] = getattr(trace, "steps_before_min", len(steps))
        out["label_diff"] = label_diff(out["weak_models"], out["tps"], implemented)
    else:
        out["missing_tps"] = sorted(set(out["weak_models"]) - implemented)
    out["status"] = status
    return out


# ------------------------------------------------------------------ worker
def _init(snapshot):
    """Worker start-up: import the package from the frozen snapshot only."""
    for name in [m for m in sys.modules if m == "src" or m.startswith("src.")]:
        del sys.modules[name]
    sys.path.insert(0, snapshot)
    signal.signal(signal.SIGVTALRM, _cap)


def _cap(signum, frame):
    raise CapExceeded()


def run_one(args):
    """Search, minimise and record one problem (runs inside a worker)."""
    rec, params, version, cap = args
    from src.conic_solver.engine.replay import minimize, search
    from src.conic_solver.eval import trajectories as T
    from src.conic_solver.eval.data import load_errata
    t0 = time.time()
    signal.setitimer(signal.ITIMER_VIRTUAL, cap)
    try:
        trace = search(rec["fact_expressions"], rec["query_expressions"], max_depth=params["max_depth"],
                       max_nodes=params["max_nodes"], prior=rec.get("models") if params["prior"] else None,
                       time_budget=params["budget"], minimize_result=False)
        if trace.status == "solved" and trace.steps:
            before = len(trace.steps)
            trace = minimize(rec["fact_expressions"], rec["query_expressions"], trace,
                             time.monotonic() + params["min_budget"])
            trace.steps_before_min = before
        signal.setitimer(signal.ITIMER_VIRTUAL, 0)
        return T.build_record(rec, trace, time.time() - t0, params, version, load_errata())
    except CapExceeded:
        status, error = "timeout", ""
    except Exception as exc:                       # implementation error: record, keep going
        signal.setitimer(signal.ITIMER_VIRTUAL, 0)
        status, error = "crash", f"{type(exc).__name__}: {str(exc)[:160]}"
    return {"id": rec["id"], "split": rec.get("split", "train"), "weak_models": list(rec.get("models", [])),
            "status": status, "error": error, "search": dict(params, seconds=round(time.time() - t0, 2)),
            "code_version": version}


# ------------------------------------------------------------------ summary and comparison
def summarize(records):
    """Coverage, precision and label-difference statistics of one dataset version."""
    status = collections.Counter(r["status"] for r in records)
    solved = [r for r in records if r["status"] == "solved"]
    first = len(records) - status["unsupported_goal"]
    wrong = status["wrong"]
    diff = collections.Counter()
    added, unused_unimpl, missing = collections.Counter(), collections.Counter(), collections.Counter()
    for r in solved:
        d = r["label_diff"]
        has_add, has_unused = bool(d["added"]), bool(d["unused_implemented"] or d["unused_unimplemented"])
        diff["same_set" if d["same_set"] else "added_only" if has_add and not has_unused
             else "unused_only" if has_unused and not has_add else "added_and_unused"] += 1
        diff["order_changed"] += d["order_changed"]
        added.update(d["added"])
        unused_unimpl.update(d["unused_unimplemented"])
    for r in records:
        if r["status"] in ("unresolved", "timeout"):
            missing.update(r.get("missing_tps", []))
    return {
        "records": len(records), "status": dict(status), "first_batch": first,
        "solved": len(solved), "coverage": round(len(solved) / first, 4) if first else None,
        "precision": round(len(solved) / (len(solved) + wrong), 4) if solved or wrong else None,
        "by_reference": dict(collections.Counter(r.get("reference") for r in solved)),
        "with_assumptions": sum(bool(r.get("assumptions")) for r in solved),
        "minimized": sum(r.get("minimized", False) for r in solved),
        "mean_steps": round(sum(len(r["tps"]) for r in solved) / len(solved), 2) if solved else None,
        "label_diff": dict(diff), "added_tps": dict(added.most_common(15)),
        "unused_unimplemented_tps": dict(unused_unimpl.most_common(15)),
        "missing_tps_in_unsolved": dict(missing.most_common(15)),
        "code_version": records[0].get("code_version") if records else None,
    }


def load(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def compare(old, new):
    """Per-problem changes between two versions (lists of records)."""
    a, b = {r["id"]: r for r in old}, {r["id"]: r for r in new}
    ids = sorted(set(a) & set(b))
    gained = [i for i in ids if b[i]["status"] == "solved" and a[i]["status"] != "solved"]
    lost = [i for i in ids if a[i]["status"] == "solved" and b[i]["status"] != "solved"]
    newly_wrong = [i for i in ids if b[i]["status"] == "wrong" and a[i]["status"] != "wrong"]
    changed = [i for i in ids if a[i]["status"] == b[i]["status"] == "solved" and a[i]["tps"] != b[i]["tps"]]
    return {"gained": gained, "lost": lost, "newly_wrong": newly_wrong, "changed_trajectory": changed,
            "lost_status": dict(collections.Counter(b[i]["status"] for i in lost))}


# ------------------------------------------------------------------ export
def export(out_dir, subset="all", workers=9, budget=20.0, min_budget=60.0, prior=True, cap=None):
    from .data import load_v3
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    version = code_version()
    tag = version["commit"] + ("-dirty" if version["dirty"] else "")
    path = out_dir / f"v3_{tag}.jsonl"
    records = load_v3()
    if subset.startswith("ids:"):
        keep = set(json.loads(Path(subset[4:]).read_text()))
        records = [r for r in records if r["id"] in keep]
        path = out_dir / f"v3_{tag}_subset.jsonl"
    snapshot = tempfile.mkdtemp(prefix="conic_snapshot_")
    shutil.copytree(ROOT / "src", Path(snapshot) / "src", ignore=shutil.ignore_patterns("__pycache__"))
    for d in ("model", "data", "Conic10K"):
        os.symlink(ROOT / d, Path(snapshot) / d)
    params = dict(SEARCH, budget=budget, min_budget=min_budget, prior=prior)
    cap = cap or 2 * (budget + min_budget)
    print(f"{len(records)} problems, {workers} workers, version {tag}, snapshot {snapshot}", flush=True)
    done, t0 = [], time.time()
    ctx = mp.get_context("spawn")
    with ctx.Pool(workers, initializer=_init, initargs=(snapshot,), maxtasksperchild=25) as pool, \
            open(path, "w", encoding="utf-8") as f:
        jobs = [(r, params, version, cap) for r in records]
        for i, rec in enumerate(pool.imap_unordered(run_one, jobs), 1):
            done.append(rec)
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            if i % 100 == 0 or i == len(records):
                st = collections.Counter(r["status"] for r in done)
                print(f"[{i}/{len(records)} {time.time() - t0:.0f}s] {dict(st)}", flush=True)
    done.sort(key=lambda r: r["id"])
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in done), encoding="utf-8")
    summary = summarize(done)
    summary["seconds"] = round(time.time() - t0)
    summary_path = path.with_name(path.stem + "_summary.json")
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.rmtree(snapshot, ignore_errors=True)
    print(json.dumps({k: summary[k] for k in ("status", "solved", "coverage", "precision")}, ensure_ascii=False))
    return path, summary


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export")
    e.add_argument("--out", default=str(ROOT / "data" / "trajectories"))
    e.add_argument("--subset", default="all")
    e.add_argument("--workers", type=int, default=9)
    e.add_argument("--budget", type=float, default=20.0)
    e.add_argument("--min-budget", type=float, default=60.0)
    e.add_argument("--no-prior", action="store_true")
    c = sub.add_parser("compare")
    c.add_argument("old")
    c.add_argument("new")
    args = ap.parse_args(argv)
    if args.cmd == "export":
        export(args.out, args.subset, args.workers, args.budget, args.min_budget, not args.no_prior)
    else:
        result = compare(load(args.old), load(args.new))
        print(json.dumps({k: (v if isinstance(v, dict) else {"count": len(v), "ids": v[:50]})
                          for k, v in result.items()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
