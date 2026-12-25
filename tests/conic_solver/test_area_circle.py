"""P2-C: triangle metrics and areas (TP 47, 49, 56, 57, 58, 30, 31, 32, 68) and circles
(TP 75, 76), with the representation and closure changes they rely on."""
import pytest

from src.conic_solver.engine.replay import replay
from src.conic_solver.eval.answers import matches
from src.conic_solver.eval.data import load_v3, reference_answer
from src.conic_solver.representation.builder import build

RECORDS = {r["id"]: r for r in load_v3()}

REPLAYS = [
    (1862, [3, 11, 47, 57, 0]),         # ellipse, angle 60°: 100 - 3mn = 36, S = 16√3/3
    (1360, [5, 12, 47, 57, 1]),         # hyperbola, angle 60°: 20 = 16 + mn, S = √3
    (2781, [3, 11, 47, 57, 0]),         # no angle given: cos law at a created angle, S = 4
    (236, [3, 11, 49, 57, 0]),          # right angle: S = 9
    (414, [3, 11, 49, 57, 0]),          # right angle (perpendicular segments): S = 7
    (4958, [5, 12, 61, 56, 53]),        # vertical base PF: S = 3/2
    (2100, [5, 12, 56]),                # base F1F2 on the x-axis (|F1F2| = 2c): S = √5
    (3532, [7, 17, 58]),                # coordinates A(2, 8), B(1/2, -4), F(8, 0): S = 42
    (77, [3, 30]),                      # b^2 tan 60° = √3: minor axis 2
    (592, [5, 31]),                     # b^2 cot(θ/2): 16
    (998, [3, 11, 32]),                 # perimeter 2a + 2c = 16
    (1046, [3, 11, 32]),                # perimeter 10
    (798, [3, 68, 0]),                  # centre O and midpoint of AF: |OB| = |AF'|/2 = 3
    (435, [3, 68, 0]),                  # |ON| = 8/2 = 4
    (5715, [7, 75, 53]),                # circle meets parabola (curve–curve point): p = 8
    (6383, [8, 29, 76, 76, 75]),        # tangent point and centre on the directrix
    (207, [7, 29, 75, 76]),             # centre off the x-axis (≠ condition): r = 14
    (489, [5, 21, 75, 76, 12, 13]),     # circle tangent to both asymptotes: e = √2
    (103, [5, 12, 21, 75, 76, 13]),     # centre F, radius a, tangent to the asymptotes: e = √2
]


@pytest.mark.parametrize("pid,tps", REPLAYS)
def test_family_replay(pid, tps):
    r = RECORDS[pid]
    trace = replay(r["fact_expressions"], r["query_expressions"], tps)
    assert trace.status == "solved", trace.rejections
    assert matches(trace.answer, r["answer_expressions"]), trace.answer


def test_errata_answer_for_48():
    r = RECORDS[48]          # (x - 3)^2 + y^2 = 16 tangent to x = -p/2: p = 2 (reference says 1/16)
    trace = replay(r["fact_expressions"], r["query_expressions"], [7, 29, 75, 76])
    assert matches(trace.answer, reference_answer(r, use_errata=True))
    assert not matches(trace.answer, r["answer_expressions"])


# ---------------------------------------------------------------- representation
def test_diameter_centre_is_midpoint_and_radius_half_length():
    rep, _ = build(RECORDS[1273]["fact_expressions"], RECORDS[1273]["query_expressions"])
    centre = rep.get(rep.find("Center(H)"))
    assert centre.attrs["role"][0] == "MidPoint"
    assert any(c.source == "def:Diameter" for c in rep.constraints)


def test_perimeter_is_sum_of_sides():
    rep, _ = build(RECORDS[181]["fact_expressions"], RECORDS[181]["query_expressions"])
    assert any(c.source == "def:Perimeter" for c in rep.constraints)


def test_bare_axis_segment_reads_as_length():
    rep, _ = build(RECORDS[77]["fact_expressions"], RECORDS[77]["query_expressions"])
    assert rep.goal.kind == "value" and rep.goal.expr is not None


# ---------------------------------------------------------------- boundaries
def test_no_real_focal_triangle_gives_no_answer():
    r = RECORDS[5263]        # c = 6 < b = 8: no P with PF1 ⊥ PF2 (m + n = 20, m^2 + n^2 = 144)
    trace = replay(r["fact_expressions"], r["query_expressions"], [3, 11, 49, 57, 0])
    assert trace.status != "solved"


def test_circle_with_nonpositive_radius_is_conflict():
    trace = replay("H: Circle;Expression(H) = (x^2 + y^2 - 2*x + 5 = 0)", "Radius(H)", [75])
    statuses = {a.status for tp, att in trace.rejections if tp == 75 for a in att}
    assert "conflict" in statuses


def test_collinear_vertices_area_is_conflict():
    facts = "A: Point;B: Point;C: Point;Coordinate(A) = (0, 0);Coordinate(B) = (1, 1);Coordinate(C) = (2, 2)"
    trace = replay(facts, "Area(TriangleOf(A, B, C))", [58])
    statuses = {a.status for tp, att in trace.rejections if tp == 58 for a in att}
    assert "conflict" in statuses


def test_angle_candidates_stay_inside_zero_pi():
    r = RECORDS[2781]
    trace = replay(r["fact_expressions"], r["query_expressions"], [3, 11, 47, 57, 0])
    for sym, roots in trace.rep.candidates.items():
        if trace.rep.qinfo.get(sym, (None, None))[1] == "angle":
            assert all(0 < float(v) <= 3.1416 for v in roots)


# ---------------------------------------------------------------- fixes found by the v3 probe
def test_inclination_root_is_reduced_modulo_pi_not_dropped():
    r = RECORDS[3811]        # tan θ = ±√3: both π/3 and 2π/3; no single silent answer
    trace = replay(r["fact_expressions"], r["query_expressions"], [7, 17, 55, 55])
    assert trace.answer is None or matches(trace.answer, r["answer_expressions"])


def test_equation_contradicting_a_nonzero_condition_is_conflict():
    r = RECORDS[6161]        # AB ⊥ x-axis gives x_A = x_B against the slope's x_A ≠ x_B
    trace = replay(r["fact_expressions"], r["query_expressions"], [7, 44, 55, 61])
    statuses = {a.status for tp, att in trace.rejections if tp == 61 for a in att}
    assert "conflict" in statuses


def test_solution_family_with_free_unknown_assigns_nothing():
    r = RECORDS[907]         # k*(y_A + y_B) = 0: k = 0 is not the only branch
    trace = replay(r["fact_expressions"], r["query_expressions"], [3, 11, 0, 0, 13, 44, 45, 53, 53, 61, 61])
    assert trace.answer is None or matches(trace.answer, r["answer_expressions"])


def test_zero_area_from_degenerate_branch_is_rejected():
    r = RECORDS[1730]
    trace = replay(r["fact_expressions"], r["query_expressions"], [7, 29, 29, 49, 47, 57, 57])
    assert trace.answer != ("value", 0)


def test_equal_candidate_equations_are_one_answer():
    r = RECORDS[3089]        # r = ±1 gives the same circle
    trace = replay(r["fact_expressions"], r["query_expressions"], [7, 75, 76])
    assert trace.answer[0] == "equation" and matches(trace.answer, r["answer_expressions"])


def test_bare_arccos_answer_parses():
    import sympy as sp
    assert matches(("value", sp.acos(sp.Rational(15, 17))), "arccos15/17")


@pytest.mark.parametrize("pid,tps", [(4275, [5, 21, 21, 75, 76]), (6774, [9, 17, 56, 53, 53]),
                                     (6031, [3, 0, 11, 47, 57])])
def test_errata_answers_reached(pid, tps):
    r = RECORDS[pid]
    trace = replay(r["fact_expressions"], r["query_expressions"], tps)
    assert matches(trace.answer, reference_answer(r, use_errata=True))


def test_unnamed_ellipse_vertex_is_major_or_minor_endpoint():
    r = RECORDS[4126]        # the line meets the minor-axis vertex (0, -1): no major-axis guess, no e = 1
    trace = replay(r["fact_expressions"], r["query_expressions"], [3, 13])
    assert trace.answer != ("value", 1)
    assert any(c.kind == "or" for c in trace.rep.constraints)
