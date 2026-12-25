"""P2-A: line–curve intersection family (TP 78, 72, 41–43, 65–67, 50/51, 33–35, 54, 55, 59, 61)."""
import pytest

from src.conic_solver.engine.applicator import apply_pattern
from src.conic_solver.engine.closure import close
from src.conic_solver.engine.extract import extract
from src.conic_solver.engine.replay import replay, search
from src.conic_solver.eval.answers import matches
from src.conic_solver.eval.data import load_v3
from src.conic_solver.patterns import registry
from src.conic_solver.representation.builder import build

RECORDS = {r["id"]: r for r in load_v3()}

FAMILY_REPLAYS = [
    (6347, [78, 42, 43, 51]),          # numeric line, chord length 8
    (3057, [78, 41, 51]),              # sqrt(15)
    (1827, [78, 41, 54]),              # midpoint (1, 2)
    (56, [7, 78, 42, 43, 55, 55]),     # line through M parameterised, slope sum -> 2x + y - 2 = 0
    (4373, [7, 78, 41, 35, 59]),       # focal chord product, dot product -3
    (67, [78, 66]),                    # exactly one common point: {sqrt(2), sqrt(3)}
    (1632, [78, 66]),                  # parabola: {0, 1/2}
    (526, [72, 78, 66]),               # tangent point (2, 1)
    (881, [7, 72, 78, 41, 51, 61]),    # perpendicular line through H, chord sqrt(15)
]


@pytest.mark.parametrize("pid,tps", FAMILY_REPLAYS)
def test_family_replay(pid, tps):
    r = RECORDS[pid]
    trace = replay(r["fact_expressions"], r["query_expressions"], tps)
    assert trace.status == "solved", trace.rejections
    assert matches(trace.answer, r["answer_expressions"]), trace.answer


def _run(facts, query, tps):
    rep, _ = build(facts, query)
    assert close(rep) is None
    results = []
    for i, tp in enumerate(tps):
        res = apply_pattern(rep, registry.get(tp), i)
        results.append(res)
        if res.status == "applied":
            rep = res.rep
    return rep, results


PARABOLA_LINE = "G: Parabola;l: Line;A: Point;B: Point;Expression(G) = (y^2 = 4*x);Expression(l) = ({});Intersection(l, G) = {{A, B}}"


def test_symmetric_pair_not_solved_explicitly():
    rep, res = _run(PARABOLA_LINE.format("y = x - 1"), "Abs(LineSegmentOf(A, B))", [78, 42, 43])
    assert all(r.status == "applied" for r in res)
    for p in ("A", "B"):
        assert rep.quantity(p, "x") not in rep.values
    assert extract(rep) is None                     # the chord length needs TP 50/51


def test_chord_length_requires_vieta():
    rep, res = _run(PARABOLA_LINE.format("y = x - 1"), "Abs(LineSegmentOf(A, B))", [78, 51])
    assert res[1].status == "rejected"


def test_zero_leading_coefficient_blocks_vieta():
    rep, res = _run(PARABOLA_LINE.format("y = 1"), "Abs(LineSegmentOf(A, B))", [78, 42, 67])
    assert res[0].status == "applied"
    assert res[1].status == "rejected" and res[2].status == "rejected"


def test_negative_discriminant_is_conflict():
    rep, res = _run(PARABOLA_LINE.format("y = x + 5"), "Abs(LineSegmentOf(A, B))", [78, 67])
    assert res[1].status == "rejected"
    assert {a.status for a in res[1].attempts} == {"conflict"}


def test_parameterized_direction_coverage():
    # parabola: the horizontal line through the focus meets the curve once -> no assumption
    rep, res = _run("G: Parabola;l: Line;A: Point;B: Point;Expression(G) = (y^2 = 4*x);"
                    "PointOnCurve(Focus(G), l);Intersection(l, G) = {A, B}", "Abs(LineSegmentOf(A, B))", [7, 78])
    assert res[1].status == "applied" and not rep.assumptions
    # ellipse: the horizontal line through a focus is a real chord -> recorded assumption
    rep, res = _run("G: Ellipse;l: Line;A: Point;B: Point;F: Point;Expression(G) = (x^2/4 + y^2/3 = 1);"
                    "RightFocus(G) = F;PointOnCurve(F, l);Intersection(l, G) = {A, B}",
                    "Abs(LineSegmentOf(A, B))", [3, 11, 78])
    assert res[2].status == "applied"
    assert rep.assumptions and "not horizontal" in rep.assumptions[0][0]


def test_asymmetric_condition_solves_pair_jointly():
    r = RECORDS[5871]        # |FA| = 2|FB| with k > 0 -> k = 2*sqrt(2)/3
    trace = replay(r["fact_expressions"], r["query_expressions"], [7, 78, 42, 43, 17, 17])
    assert matches(trace.answer, "2*sqrt(2)/3")


def test_repeat_substitution_is_no_op():
    rep, res = _run(PARABOLA_LINE.format("y = x - 1"), "Abs(LineSegmentOf(A, B))", [78, 78])
    assert res[0].status == "applied" and res[1].status == "rejected"


def test_vertical_tangent_is_a_missed_case():
    r = RECORDS[7348]        # tangent to y^2 = 6x through (0, 2): x = 0 is also tangent
    trace = replay(r["fact_expressions"], r["query_expressions"], [7, 72, 78, 66])
    assert trace.status == "unresolved"          # no silent single-line answer
    assert any("missed case x = 0" in a[0] for a in trace.rep.assumptions)


def test_candidates_filtered_through_alias_inequality():
    r = RECORDS[7456]        # slope(l) = k, k > 0: only y = x - 1 survives
    trace = replay(r["fact_expressions"], r["query_expressions"], [7, 78, 42, 33])
    assert trace.status == "solved" and trace.answer[0] == "equation"
    assert matches(trace.answer, "y = x - 1")


def test_bare_comma_list_is_a_value_set():
    assert matches(("set", tuple(("value", v) for v in (1, -1, 5 ** 0.5, -(5 ** 0.5)))), "pm*1, pm*sqrt(5)")
    assert not matches(("point", (1, 2)), "1, 2")


def test_inclination_links_parameterised_line():
    r = RECORDS[357]         # inclination pi/4 sets k; closure states k*t = 1 for x = t(y - y0) + x0
    trace = replay(r["fact_expressions"], r["query_expressions"], [7, 78, 55, 42, 43, 51])
    assert trace.status == "solved" and matches(trace.answer, "8")


def test_known_inclination_excludes_vertical_missed_case():
    r = RECORDS[964]         # point-slope form before k is read: inclination pi/4 already rules out x = 1
    trace = replay(r["fact_expressions"], r["query_expressions"], [72, 55, 78, 41, 51])
    assert trace.status == "solved" and matches(trace.answer, "2*sqrt(6)")
    assert not trace.rep.assumptions


def test_search_completes_incomplete_labels_and_minimizes():
    r = RECORDS[964]         # labels [7, 72, 41, 42, 51] lack TP 55 and TP 78
    trace = search(r["fact_expressions"], r["query_expressions"], max_depth=7, max_nodes=300, prior=r["models"])
    assert trace.status == "solved" and matches(trace.answer, "2*sqrt(6)")
    tps = [s.pattern for s in trace.steps]
    assert 78 in tps and 55 in tps
    shorter = replay(r["fact_expressions"], r["query_expressions"], tps[:-1])
    assert shorter.status != "solved" or not matches(shorter.answer, "2*sqrt(6)")


def test_search_time_budget_returns_unresolved():
    r = RECORDS[964]
    trace = search(r["fact_expressions"], r["query_expressions"], max_depth=7, max_nodes=300,
                   prior=r["models"], time_budget=0)
    assert trace.status == "unresolved"
