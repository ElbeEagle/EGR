"""P2-D: homogenisation (TP 77), ellipse / parabola tangents (TP 38, 39), ellipse
parametrisation (TP 37), and the representation and closure changes they rely on
(tangent-point resolution, shape-determined coordinates, connected small systems,
intercepts, axis endpoints)."""
import pytest
import sympy as sp

from src.conic_solver.engine.replay import initial, replay
from src.conic_solver.eval.answers import matches
from src.conic_solver.eval.data import load_v3, reference_answer
from src.conic_solver.patterns.common import PENDING, tangent_point
from src.conic_solver.representation.model import X, Y

RECORDS = {r["id"]: r for r in load_v3()}

REPLAYS = [
    (3372, [5, 12, 21, 77]),            # 2c = 4b, c^2 = a^2 + b^2: b/a = √3/3, asymptotes y = ±(√3/3)x
    (3356, [3, 11, 77]),                # a^2 + b^2 = 3c^2: c/a = √2/2, (a + c)/(a - c) = 3 + 2√2
    (2126, [3, 38]),                    # tangent at P(1, 3/2): x/4 + y/2 = 1
    (5421, [3, 38]),                    # tangent through (2, 1), tangent point M in quadrant 1: (1, 3/2)
    (4964, [7, 39]),                    # tangent at P(2, 2) of y^2 = 2x: 2y = x + 2, y-intercept 1
    (4592, [9, 39, 58, 17]),            # x^2 = 4y, S(OMN) = |x1|^3/16 = 1/2: |AF| = 2
    (3802, [9, 39, 58, 17]),            # x^2 = 2y, S(POQ) = |x1|^3/8 = 1: |AF| = 5/2
    (6407, [9, 39, 39, 39, 78, 41, 50]),  # chord of contact y = x + 1 from P(2, -1): |AB| = 8
    (4265, [9, 39, 39, 39, 78, 41, 59]),  # chord of contact from M(t, -2): OA·OB = -8 + 4 = -4
    (3821, [3, 37, 55, 55]),            # P = (2cos t, √3 sin t): k_PM k_PN = -3/4
    (1128, [5, 61, 12, 13, 47, 53, 53, 53]),  # x_P = -c binds, P substituted into the curve: e = 3/2
    (4403, [5, 12, 13, 47, 53, 53, 53]),      # M(a, b), angle 30° at F1: e = 2
]


@pytest.mark.parametrize("pid,tps", REPLAYS)
def test_family_replay(pid, tps):
    r = RECORDS[pid]
    trace = replay(r["fact_expressions"], r["query_expressions"], tps)
    assert trace.status == "solved", trace.rejections
    assert matches(trace.answer, r["answer_expressions"]), trace.answer


def _applied(trace, tp):
    return [a for a in trace.steps if a.pattern == tp]


# ---------------------------------------------------------------- TP 77
def test_77_eccentricity_mode_gives_equation_in_e():
    r = RECORDS[3356]
    trace = replay(r["fact_expressions"], r["query_expressions"], [3, 11, 13, 77])
    (step,) = _applied(trace, 77)
    assert step.mode == "eccentricity" and "2*e[G]**2 - 1" in step.note
    assert any(":TP77:" in c.source and c.kind == "ineq" for c in trace.rep.constraints)   # e < 1


HOMOGENEOUS = ("G: Hyperbola;a: Number;b: Number;c: Number;a>0;b>0;"
               "Expression(G) = (x^2/a^2 - y^2/b^2 = 1);HalfFocalLength(G) = c;c^2 + 2*a^2 = 3*a*c")


def test_77_range_of_e_drops_root_one():
    # e^2 - 3e + 2 = 0: e = 1 is excluded by e > 1 for a hyperbola, e = 2 remains
    trace = replay(HOMOGENEOUS, "Eccentricity(G)", [5, 12, 77])
    assert trace.status == "solved" and matches(trace.answer, "2")
    assert [a.mode for a in _applied(trace, 77)] == ["eccentricity"]


def test_77_excludes_root_with_negative_b():
    # 267: (|PF1| + |PF2|)^2 - 4|PF1||PF2| = 4a^2 gives 9b^2 - 9ab - 4a^2 = 0; eliminating b also
    # yields e = √10/3, which needs b = -a/3, so only e = 5/3 is recorded
    r = RECORDS[267]
    trace = replay(r["fact_expressions"], r["query_expressions"], [5, 1, 12, 77])
    (step,) = _applied(trace, 77)
    assert "excluded e = sqrt(10)/3" in step.note
    assert trace.status == "solved" and trace.answer == ("value", sp.Rational(5, 3))


def test_77_needs_parameter_relation_when_b_occurs():
    r = RECORDS[3356]
    trace = replay(r["fact_expressions"], r["query_expressions"], [3, 77])
    assert not _applied(trace, 77)
    reasons = {a.reason for tp, att in trace.rejections if tp == 77 for a in att}
    assert any("parameter relation" in x or "do not fix" in x for x in reasons)


# ---------------------------------------------------------------- tangent points (D4)
def _tangent_points(rep):
    return {tuple(rep.find(a) for a in r.args[:2]): tangent_point(rep, r) for r in rep.relations_of("tangent")}


def test_two_tangents_from_a_point_have_their_own_tangent_points():
    rep, _ = initial(RECORDS[6407]["fact_expressions"], RECORDS[6407]["query_expressions"])
    pts = _tangent_points(rep)
    assert pts[("l1", "E")][0] == rep.find("A") and pts[("l2", "E")][0] == rep.find("B")
    assert all(p[0] != "P" for p in pts.values())           # P is outside the parabola
    assert rep.relations_of("on", "P", "l1") and rep.relations_of("on", "P", "l2")


def test_named_tangent_point_overrides_the_point_the_tangent_passes():
    rep, _ = initial(RECORDS[664]["fact_expressions"], RECORDS[664]["query_expressions"])
    (point, _), = [v for k, v in _tangent_points(rep).items() if "H" in k]
    assert point == rep.find("E")


def test_derived_point_waits_for_its_coordinates_then_is_outside():
    r = RECORDS[1218]        # tangent from the right focus F(2, 0) to x^2 + (y + 1)^2 = 1/2
    rep, _ = initial(r["fact_expressions"], r["query_expressions"])
    rel = rep.relations_of("tangent")[0]
    assert tangent_point(rep, rel)[0] == PENDING
    trace = replay(r["fact_expressions"], r["query_expressions"], [5])
    rel = trace.rep.relations_of("tangent")[0]
    assert tangent_point(trace.rep, rel) == (None, None)


def test_free_point_is_taken_as_tangent_point_with_an_assumption():
    r = RECORDS[1362]        # y = x^2, tangent at P is 6x - y - 9 = 0, P not stated on the curve
    trace = replay(r["fact_expressions"], r["query_expressions"], [9, 39])
    assert matches(trace.answer, r["answer_expressions"])
    assert any("TangentOfPoint without PointOnCurve" in text for text, _ in trace.rep.assumptions)


def test_6868_still_solved_through_the_discriminant():
    r = RECORDS[6868]
    trace = replay(r["fact_expressions"], r["query_expressions"], [72, 61, 78, 66])
    assert matches(trace.answer, r["answer_expressions"])


def test_outside_point_is_not_used_as_tangent_point():
    r = RECORDS[7250]        # tangents from (-1, 0) to y^2 = 4x: two lines, never a single wrong one
    for tps in ([7, 29, 72, 78, 66], [7, 29, 39]):
        trace = replay(r["fact_expressions"], r["query_expressions"], tps)
        assert trace.answer is None or matches(trace.answer, r["answer_expressions"])


def test_tangent_at_point_twice_is_no_op():
    r = RECORDS[4964]
    trace = replay(r["fact_expressions"], r["query_expressions"], [7, 39, 39])
    assert len(_applied(trace, 39)) == 1


# ---------------------------------------------------------------- closure and representation
def test_coordinate_fixed_by_shape_quantity_is_bound():
    r = RECORDS[1128]
    trace = replay(r["fact_expressions"], r["query_expressions"], [5, 61])
    rep = trace.rep
    c = rep.quantity("G", "c")
    assert sp.simplify(rep.evaluate(rep.quantity("P", "x")) + c) == 0
    assert any("substitute(P,G)" in con.source for con in rep.constraints)


def test_coordinate_tied_to_another_point_is_not_bound():
    facts = "G: Ellipse;a: Number;b: Number;P: Point;Q: Point;Expression(G) = (x^2/a^2 + y^2/b^2 = 1);" \
            "XCoordinate(P) = XCoordinate(Q) + a"
    rep, _ = initial(facts, "YCoordinate(P)")
    assert rep.quantity("P", "x") not in rep.values


def test_subsystem_solution_must_satisfy_inequalities_jointly():
    # 7131: a = ±5, b = 4 read the same goal; a = -5 passes each per-symbol check but breaks a > b
    r = RECORDS[7131]
    trace = replay(r["fact_expressions"], r["query_expressions"], [3, 62, 11, 62])
    assert trace.status == "solved" and matches(trace.answer, r["answer_expressions"])


def test_absolute_values_are_split_into_sign_cases():
    # 2768: 1/|a| + 1/(ae) = 3e/|ae - a| with a^2(1 - e^2) = 3; SymPy refuses |u| of unknown sign
    r = RECORDS[2768]
    trace = replay(r["fact_expressions"], r["query_expressions"], [3, 11, 53, 53, 53, 13])
    assert trace.status == "solved" and matches(trace.answer, r["answer_expressions"])


def test_abs_case_that_is_an_identity_gives_no_root():
    # 180: |AF| = d(A, directrix) reads p/2 + x_A = |p + 2x_A|/2, true for all x_A >= -p/2;
    # the other sign case alone (x_A = -p/2) must not be taken as the solution
    r = RECORDS[180]
    trace = replay(r["fact_expressions"], r["query_expressions"], [7, 17, 29, 2, 52])
    assert trace.status != "solved" or matches(trace.answer, r["answer_expressions"])


def test_point_set_alias_is_not_a_second_point():
    # 1998: Focus(G) = {F1, F2} with RightFocus(G) = F2; the joint check must not see F2 twice
    r = RECORDS[1998]
    trace = replay(r["fact_expressions"], r["query_expressions"], [3, 11, 56, 13])
    assert trace.status == "solved" and matches(trace.answer, r["answer_expressions"])


def test_incomplete_sympy_solution_list_is_not_assigned():
    # 717 (formalisation typo A(x1, x2)): |AB| = 16 with A, B on y^2 = 8x gives
    # (t + 8)·(septic) = 0; sp.solve returns only t = -8 although the septic has a real root
    r = RECORDS[717]
    trace = replay(r["fact_expressions"], r["query_expressions"], [53])
    assert trace.status != "solved"


def test_axis_endpoints_get_coordinates():
    r = RECORDS[3821]
    trace = replay(r["fact_expressions"], r["query_expressions"], [3])
    xs = {trace.rep.evaluate(trace.rep.quantity(p, "x")) for p in ("M", "N")}
    assert xs == {2, -2} or any(c.kind == "eq" for c in trace.rep.constraints)
    ys = {trace.rep.evaluate(trace.rep.quantity(p, "y")) for p in ("M", "N")}
    assert ys == {0}


def test_errata_7348_corrected_line():
    r = RECORDS[7348]
    assert matches(("set", (("equation", X), ("equation", 3 * X - 4 * Y + 8))), reference_answer(r, use_errata=True))
    assert not matches(("set", (("equation", X), ("equation", 3 * X - 4 * Y + 8))), r["answer_expressions"])


def test_errata_1857_circle_through_0_2():
    r = RECORDS[1857]
    ours = ("equation", X ** 2 - 5 * X + Y ** 2 - 4 * Y + 4)       # P(4, 4), centre (5/2, 2), r = 5/2
    assert matches(ours, reference_answer(r, use_errata=True))
    assert not matches(ours, r["answer_expressions"])


def test_numeric_root_failure_is_undecided(monkeypatch):
    # 3435 crashed when nroots failed to converge: the failure must make the completeness check undecided
    from mpmath.libmp.libhyper import NoConvergence
    from src.conic_solver.engine import closure

    def fail(self, *args, **kwargs):
        raise NoConvergence("no convergence")

    monkeypatch.setattr(sp.Poly, "nroots", fail)
    x, y = sp.symbols("x y")
    assert closure._numeric_real_solutions([x**2 + y - 3, y - 2], [x, y]) is None
    assert closure.missed_real_solution([x**2 + y - 3, y - 2], [x, y], [{x: 1, y: 2}]) is None
