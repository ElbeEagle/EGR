"""P2-B: point-difference family (TP 44, 45, 46, 40) and collinearity (TP 62),
with the representation and closure changes they rely on."""
import pytest

from src.conic_solver.engine.replay import replay, search
from src.conic_solver.eval.answers import matches
from src.conic_solver.eval.data import load_v3, reference_answer
from src.conic_solver.patterns.base import MISSED_CASE
from src.conic_solver.representation.builder import build

RECORDS = {r["id"]: r for r in load_v3()}

REPLAYS = [
    (364, [7, 44, 72]),                 # parabola midpoint chord: y = x - 1
    (924, [9, 44, 72]),                 # x^2 = 8y: x - 4y + 3 = 0
    (852, [7, 44]),                     # symbolic: k = p / y0
    (1601, [7, 44, 72]),                # chord given as a segment without endpoints: 4x + y - 3 = 0
    (1540, [3, 45, 72]),                # ellipse, segment without endpoints: x + 4y - 5 = 0
    (5642, [5, 46, 12, 13]),            # hyperbola midpoint chord: e = sqrt(2)
    (3227, [4, 40]),                    # k * k_OM = -4 (focal axis y)
    (3756, [4, 40]),                    # k * k_OM = -9
    (1937, [4, 44, 55, 55, 13, 11]),    # e = 3/5
    (309, [3, 11, 13, 44, 62, 62]),     # parallel FP // l, midpoint chord: e = sqrt(2)/2
    (4248, [5, 21, 62, 12]),            # parallel to one asymptote: x^2/5 - y^2/20 = 1
    (98, [7, 62, 44, 55, 59, 78, 34]),  # focus on line AB (three points): y_B = -1
    (6168, [3, 53, 78, 41]),            # ellipse type m > 0 (classify): m = 12
]


@pytest.mark.parametrize("pid,tps", REPLAYS)
def test_family_replay(pid, tps):
    r = RECORDS[pid]
    trace = replay(r["fact_expressions"], r["query_expressions"], tps)
    assert trace.status == "solved", trace.rejections
    assert matches(trace.answer, r["answer_expressions"]), trace.answer


def test_search_finds_point_difference_from_weak_labels():
    r = RECORDS[1937]        # labels [4, 44, 54, 55, 40, 13]: TP 11 is missing
    trace = search(r["fact_expressions"], r["query_expressions"], max_depth=7, max_nodes=300,
                   prior=r["models"], time_budget=20)
    assert trace.status == "solved" and matches(trace.answer, "3/5")


# ---------------------------------------------------------------- representation
def test_chord_segment_without_endpoints_gets_anonymous_ends():
    rep, _ = build(RECORDS[1540]["fact_expressions"], RECORDS[1540]["query_expressions"])
    role = rep.get("H").attrs["role"]
    assert role[0] == "LineSegmentOf" and len(role[1]) == 2
    line = rep.find(rep.goal.target)
    assert rep.get(line).attrs["role"][0] == "LineOf"
    assert rep.relations_of("on", "A", line)          # the midpoint lies on the chord line


def test_two_point_line_is_the_named_line():
    rep, _ = build(RECORDS[364]["fact_expressions"], RECORDS[364]["query_expressions"])
    assert rep.find("LineOf(A,B)") == rep.find("H")


def test_errata_only_on_request():
    r = RECORDS[3365]
    assert reference_answer(r) == "-1/3"
    assert reference_answer(r, use_errata=True) == "3"


# ---------------------------------------------------------------- boundaries
HYPERBOLA_NO_CHORD = ("G: Hyperbola;l: Line;A: Point;B: Point;M: Point;Expression(G) = (x^2 - y^2/2 = 1);"
                      "Coordinate(M) = (1, 1);Intersection(l, G) = {A, B};MidPoint(LineSegmentOf(A, B)) = M")


def test_hyperbola_midpoint_chord_that_does_not_exist_is_conflict():
    trace = replay(HYPERBOLA_NO_CHORD, "Expression(l)", [5, 46])
    assert trace.status == "unresolved"
    statuses = {a.status for tp, att in trace.rejections if tp == 46 for a in att}
    assert "conflict" in statuses


def test_vertical_chord_through_axis_midpoint_is_a_missed_case():
    facts = ("G: Ellipse;l: Line;A: Point;B: Point;M: Point;Expression(G) = (x^2/4 + y^2 = 1);"
             "Coordinate(M) = (1, 0);Intersection(l, G) = {A, B};MidPoint(LineSegmentOf(A, B)) = M")
    trace = replay(facts, "Expression(l)", [44])
    assert trace.status != "solved"
    rej = [a for tp, att in trace.rejections if tp == 44 for a in att]
    applied = [s for s in trace.steps if s.pattern == 44]
    assert rej or applied
    if applied:
        assert any(MISSED_CASE in a[0] for a in trace.rep.assumptions)


def test_known_nonzero_midpoint_height_excludes_vertical_chord():
    trace = replay(RECORDS[852]["fact_expressions"], RECORDS[852]["query_expressions"], [7, 44])
    assert trace.status == "solved" and not trace.rep.assumptions


def test_ratio_without_betweenness_is_undetermined():
    facts = ("G: Hyperbola;l: Line;A: Point;B: Point;F: Point;Expression(G) = (x^2 - y^2/3 = 1);"
             "RightFocus(G) = F;PointOnCurve(F, l);Intersection(l, G) = {A, B};"
             "Abs(LineSegmentOf(A, F)) = 2*Abs(LineSegmentOf(B, F))")
    trace = replay(facts, "Slope(l)", [5, 62])
    rej = {(a.mode, a.status) for tp, att in trace.rejections if tp == 62 for a in att}
    assert ("ratio", "undetermined") in rej


def test_multiple_solutions_are_not_chosen_silently():
    r = RECORDS[6070]        # y_Q = ±..., the line through P and F has two answers
    trace = replay(r["fact_expressions"], r["query_expressions"], [7, 29, 72])
    assert trace.status == "unresolved"
    assert any(len(v) == 2 for v in trace.rep.candidates.values())


def test_classify_does_not_set_a_frame():
    r = RECORDS[6168]
    trace = replay(r["fact_expressions"], r["query_expressions"], [3])
    assert trace.steps and trace.steps[0].mode == "classify"
    assert "frame" not in trace.rep.get("G").attrs


# ---------------------------------------------------------------- fixes found by the family probe
def test_parameter_answer_waits_for_saturation():
    r = RECORDS[309]         # e = a/(2b) is readable early; TP 11 later eliminates a, b
    trace = search(r["fact_expressions"], r["query_expressions"], max_depth=7, max_nodes=300,
                   prior=r["models"], time_budget=20)
    assert trace.status == "solved" and matches(trace.answer, "sqrt(2)/2")


def test_candidate_filter_reads_inequality_through_values():
    r = RECORDS[5946]        # Quadrant(A) = 1 gives y_A > 0 with y_A = m: only m = sqrt(2)
    trace = replay(r["fact_expressions"], r["query_expressions"], [7, 17, 17, 78, 41])
    assert matches(trace.answer, "sqrt(2)")


def test_complex_branch_does_not_give_goal_value():
    r = RECORDS[2969]        # a complex tangent slope must not make d = 0
    trace = replay(r["fact_expressions"], r["query_expressions"], [3, 0, 72, 52, 78, 66])
    assert trace.answer is None or matches(trace.answer, r["answer_expressions"])


def test_known_midpoint_excludes_vertical_missed_case():
    r = RECORDS[2737]        # x = 2 meets the curve twice, but its chord midpoint is not M
    trace = replay(r["fact_expressions"], r["query_expressions"], [54, 72, 78, 41])
    assert trace.status == "solved" and matches(trace.answer, "3")


def test_midpoint_chord_line_by_hand():
    r = RECORDS[7300]        # x^2/4 + y^2/3 = 1, M(1, 1): k = -3/4 (reference answer has the slope inverted)
    trace = replay(r["fact_expressions"], r["query_expressions"], [44, 72])
    assert matches(trace.answer, "3*x + 4*y - 7 = 0")
