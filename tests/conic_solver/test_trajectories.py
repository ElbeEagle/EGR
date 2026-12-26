"""Trajectory dataset: instance-level replay and minimisation, records, summary."""
from src.conic_solver.engine.applicator import apply_pattern, binding_signature
from src.conic_solver.engine.replay import initial, minimize, replay, replay_steps
from src.conic_solver.eval.answers import matches, parse_answer
from src.conic_solver.eval.data import load_errata, load_v3
from src.conic_solver.eval.trajectories import build_record, compare, label_diff, summarize
from src.conic_solver.patterns import registry

RECORDS = {r["id"]: r for r in load_v3()}


def _trace(pid, tps):
    r = RECORDS[pid]
    return r, replay(r["fact_expressions"], r["query_expressions"], tps)


def test_replay_steps_reproduces_recorded_instances():
    r, tr = _trace(964, [72, 55, 78, 41, 51])
    again = replay_steps(r["fact_expressions"], r["query_expressions"], tr.steps)
    assert again.status == "solved" and matches(again.answer, r["answer_expressions"])
    assert [(s.pattern, s.mode, binding_signature(s.binding)) for s in again.steps] == \
           [(s.pattern, s.mode, binding_signature(s.binding)) for s in tr.steps]


def test_replay_steps_reports_the_step_that_fails():
    r, tr = _trace(964, [72, 55, 78, 41, 51])
    steps = [{"tp": s.pattern, "mode": s.mode, "binding": binding_signature(s.binding)} for s in tr.steps]
    steps[2]["binding"] = {"curve": "G", "line": "NoSuchLine"}
    again = replay_steps(r["fact_expressions"], r["query_expressions"], steps)
    assert again.status == "failed" and again.failed_at == 2


def test_apply_pattern_with_unavailable_binding_is_inapplicable():
    rep, _ = initial(RECORDS[6347]["fact_expressions"], RECORDS[6347]["query_expressions"])
    res = apply_pattern(rep, registry.get(78), 0, mode_filter="substitute", binding={"line": "x", "curve": "y"})
    assert res.status == "rejected"
    assert any(a.reason == "recorded binding not available" for a in res.attempts)


def test_instance_minimisation_drops_redundant_steps():
    r, tr = _trace(6347, [78, 41, 42, 43, 51])      # 42 / 43 repeat what 41 records
    assert len(tr.steps) >= 3
    m = minimize(r["fact_expressions"], r["query_expressions"], tr)
    assert m.minimized and matches(m.answer, "8")
    for i in range(len(m.steps)):                    # no single step can be dropped
        rest = m.steps[:i] + m.steps[i + 1:]
        assert replay_steps(r["fact_expressions"], r["query_expressions"], rest).status != "solved"


def test_label_diff():
    d = label_diff([5, 1, 56, 52], [5, 12, 61, 56, 53], set(registry.PATTERNS))
    assert d["added"] == [12, 53, 61]
    assert d["unused_implemented"] == [1, 52] and d["unused_unimplemented"] == []
    assert not d["order_changed"] and not d["same_set"]
    assert label_diff([3, 7], [7, 3], set(registry.PATTERNS))["order_changed"]


def test_record_uses_errata_reference_when_needed():
    r, tr = _trace(5871, [7, 78, 42, 43, 17, 17])
    rec = build_record(r, tr, 1.0, {"budget": 20}, {"commit": "test", "dirty": False}, load_errata())
    assert rec["status"] == "solved" and rec["reference"] == "errata"
    assert rec["tps"] == [s["tp"] for s in rec["trajectory"]]
    assert all({"tp", "mode", "direction", "binding"} <= set(s) for s in rec["trajectory"])


def test_errata_corrected_answers_parse():
    # a corrected answer the comparator cannot read silently turns the record into "wrong"
    for entry in load_errata().values():
        if entry.get("corrected_answer") is not None:
            parse_answer(entry["corrected_answer"])


def test_errata_5819_angle_matches_in_another_form():
    r, tr = _trace(5819, [5, 31])
    rec = build_record(r, tr, 1.0, {}, {"commit": "test", "dirty": False}, load_errata())
    assert rec["status"] == "solved" and rec["reference"] == "errata"   # 2·atan(√2/2) = arccos(1/3)


def test_record_of_wrong_answer_is_not_solved():
    r, tr = _trace(6347, [78, 41, 51])
    bad = dict(r, answer_expressions="9")
    rec = build_record(bad, tr, 1.0, {}, {"commit": "test", "dirty": False}, {})
    assert rec["status"] == "wrong"


def test_summary_and_compare():
    a = [{"id": 1, "status": "solved", "tps": [3], "label_diff": label_diff([3], [3], {3}), "reference": "official"},
         {"id": 2, "status": "unresolved", "missing_tps": [38]}]
    b = [{"id": 1, "status": "unresolved", "missing_tps": []},
         {"id": 2, "status": "solved", "tps": [7], "label_diff": label_diff([38], [7], {7}), "reference": "official"}]
    s = summarize(a)
    assert s["solved"] == 1 and s["label_diff"]["same_set"] == 1 and s["missing_tps_in_unsolved"] == {38: 1}
    c = compare(a, b)
    assert c["gained"] == [2] and c["lost"] == [1]
