"""P2-E: latus rectum (TP 18–20), focus-to-asymptote distance (TP 22), common-asymptote
family (TP 23), equal-axis hyperbola (TP 24), and the R_0 rules they rely on (R1 feet
of perpendiculars, R2 one asymptote perpendicular to a line)."""
import pytest

from src.conic_solver.engine.applicator import apply_pattern
from src.conic_solver.engine.replay import initial, replay
from src.conic_solver.eval.answers import matches
from src.conic_solver.eval.data import load_v3
from src.conic_solver.patterns import registry
from src.conic_solver.patterns.common import members

RECORDS = {r["id"]: r for r in load_v3()}

REPLAYS = [
    (4413, [4, 18]),            # foci on y, b = 1, 2b^2/a = 1: a = 2, y^2/4 + x^2 = 1
    (5034, [18, 13, 11]),       # 2c = 2b^2/a, ac = a^2 - c^2: e^2 + e - 1 = 0
    (7450, [3, 18, 13, 11]),    # 2b^2/a = a/2: e = √3/2
    (715, [5, 19]),             # a = 4, b^2 = 8: |AB| = 4
    (6057, [5, 19]),            # a^2 = 3, b^2 = 4: |L| = 8√3/3
    (5720, [5, 19, 13, 12]),    # 2b^2/a = 4c: e^2 - 2e - 1 = 0, e = 1 + √2
    (507, [3, 13, 11, 18, 0, 47]),  # |PF1| = b^2/a, angle F1PF2 = 60°: |PF2| = 2|PF1|, e = √3/3
    (4666, [0, 62, 3, 18, 53, 61]),  # |AF2| = b^2/a with the focal chord ratio: x^2 + 3y^2/2 = 1
    (5430, [7, 20]),            # 2p = 3
    (598, [7, 20]),             # inclination π/2 through the focus of y^2 = 4x: |AB| = 4
    (5738, [7, 20]),            # x = a y^2: 2p = 1/a = 4
    (891, [5, 22]),             # b = √3
    (3893, [5, 22]),            # x^2 - y^2/k = 1: b = √k = 2√2, k = 8
    (2725, [22, 12, 77]),       # no equation: b = 2a, e = √5
    (6208, [5, 13, 12, 22, 53]),  # foot D from F: |FD| = b
    (1386, [23]),               # common asymptotes with x^2 - y^2/4 = 1 through (2, 2): λ = 3
    (857, [23]),                # one asymptote y = x/2 through (4, 1): λ = 3 (standard position)
    (3473, [23, 5, 12]),        # right focus (5, 0): λ > 0, 5λ/4 = 25, λ = 20
    (5008, [24]),               # perpendicular asymptotes: e = √2
    (324, [24]),                # x^2/144 - y^2/b^2 = 1 with perpendicular asymptotes: e = √2
]


@pytest.mark.parametrize("pid,tps", REPLAYS)
def test_family_replay(pid, tps):
    r = RECORDS[pid]
    trace = replay(r["fact_expressions"], r["query_expressions"], tps)
    assert trace.status == "solved", trace.rejections
    assert matches(trace.answer, r["answer_expressions"]), trace.answer


def _rep_after(facts, query, tps):
    rep, conflict = initial(facts, query)
    assert conflict is None
    for t, tp in enumerate(tps):
        res = apply_pattern(rep, registry.get(tp), t)
        assert res.status == "applied", [(a.mode, a.reason) for a in res.attempts]
        rep = res.rep
    return rep


def _bindings(rep, tp, mode):
    return registry.get(tp).mode(mode).bind(rep)


# ------------------------------------------------------------- TP 18–20
HALF = ("G: Hyperbola;P: Point;F2: Point;Expression(G) = (x^2/4 - y^2/5 = 1);RightFocus(G) = F2;"
        "PointOnCurve(P, G);IsPerpendicular(LineSegmentOf(P, F2), xAxis)")


def test_19_half_latus_rectum():
    # P on x^2/4 - y^2/5 = 1 with PF2 ⊥ x axis: |PF2| = b^2/a = 5/2
    trace = replay(HALF, "Abs(LineSegmentOf(P, F2))", [5, 19])
    assert trace.status == "solved" and matches(trace.answer, "5/2")
    assert [a.mode for a in trace.steps if a.pattern == 19] == ["half"]


def test_19_chord_not_perpendicular_to_axis_is_not_bound():
    facts = ("G: Hyperbola;l: Line;A: Point;B: Point;Expression(G) = (x^2/4 - y^2/5 = 1);"
             "PointOnCurve(RightFocus(G), l);Slope(l) = 1;Intersection(l, G) = {A, B}")
    rep = _rep_after(facts, "Abs(LineSegmentOf(A, B))", [5])
    assert _bindings(rep, 19, "chord") == [] and _bindings(rep, 19, "half") == []


def test_19_line_along_the_focal_axis_is_not_a_latus_rectum():
    # foci on the y axis: a line through a focus perpendicular to the x axis is the focal axis
    facts = ("G: Hyperbola;l: Line;A: Point;B: Point;Expression(G) = (y^2/4 - x^2/5 = 1);"
             "PointOnCurve(UpperFocus(G), l);IsPerpendicular(l, xAxis);Intersection(l, G) = {A, B}")
    rep = _rep_after(facts, "Abs(LineSegmentOf(A, B))", [6])
    assert _bindings(rep, 19, "chord") == []


def test_20_needs_the_parabola_frame():
    # 57: y^2 = 4ax, the sign of a is unknown: no frame, TP 20 does not bind
    r = RECORDS[57]
    rep, _ = initial(r["fact_expressions"], r["query_expressions"])
    assert "frame" not in rep.get("G").attrs
    assert _bindings(rep, 20, "chord") == [] and _bindings(rep, 20, "half") == []


# ---------------------------------------------------------------- TP 22
def test_22_distance_from_a_vertex_is_not_bound():
    r = RECORDS[1304]                    # right vertex A to an asymptote
    rep = _rep_after(r["fact_expressions"], r["query_expressions"], [5])
    assert _bindings(rep, 22, "distance") == []


def test_22_distance_to_a_line_not_declared_an_asymptote_is_not_bound():
    r = RECORDS[4768]                    # F to the line bx - ay = 0, not stated to be an asymptote
    rep, _ = initial(r["fact_expressions"], r["query_expressions"])
    assert _bindings(rep, 22, "distance") == []


def test_22_foot_mode_binds_through_r1():
    r = RECORDS[6208]
    rep, _ = initial(r["fact_expressions"], r["query_expressions"])
    (b,) = _bindings(rep, 22, "foot")
    assert b["foot"] == "D" and b["focus"] == "F"


# ---------------------------------------------------------------- TP 23
def test_23_asymptote_not_through_origin_is_inapplicable():
    facts = "G: Hyperbola;P: Point;Coordinate(P) = (4, 1);PointOnCurve(P, G);Expression(OneOf(Asymptote(G))) = (y = x/2 + 1)"
    rep, _ = initial(facts, "Expression(G)")
    assert _bindings(rep, 23, "construct") == []


def test_23_curve_with_equation_is_not_bound():
    r = RECORDS[2]                       # equation given, one asymptote 5x - 2y = 0: TP 21 constrain instead
    rep, _ = initial(r["fact_expressions"], r["query_expressions"])
    assert _bindings(rep, 23, "construct") == []


def test_23_records_lambda_nonzero_and_sign_only_when_axis_known():
    r = RECORDS[1386]
    rep = _rep_after(r["fact_expressions"], r["query_expressions"], [23])
    ineqs = [str(c.expr) for c in rep.inequalities() if ":TP23:" in c.source]
    assert ineqs == ["Ne(lam[C], 0)"]
    r = RECORDS[3473]
    rep = _rep_after(r["fact_expressions"], r["query_expressions"], [23])
    ineqs = sorted(str(c.expr) for c in rep.inequalities() if ":TP23:" in c.source)
    assert ineqs == ["Ne(lam[G], 0)", "lam[G] > 0"]


def test_23_two_stated_asymptotes_need_no_assumption():
    r = RECORDS[1319]                    # Asymptote(G) = {J1, J2}, 2x ∓ √3y = 0
    trace = replay(r["fact_expressions"], r["query_expressions"], [23])
    assert trace.status == "solved" and matches(trace.answer, r["answer_expressions"])
    assert not trace.rep.assumptions


# ---------------------------------------------------------------- TP 24
def test_24_perpendicular_lines_that_are_not_asymptotes_are_not_bound():
    facts = "G: Hyperbola;l1: Line;l2: Line;Expression(G) = (x^2/4 - y^2/b^2 = 1);b: Number;IsPerpendicular(l1, l2)"
    rep, _ = initial(facts, "Eccentricity(G)")
    assert _bindings(rep, 24, "perpendicular") == []


def test_24_relate_from_e_and_repeat_is_no_op():
    facts = "G: Hyperbola;a: Number;b: Number;a>0;b>0;Expression(G) = (x^2/a^2 - y^2/b^2 = 1);Eccentricity(G) = sqrt(2);a = 2"
    trace = replay(facts, "b", [5, 24])
    assert trace.status == "solved" and matches(trace.answer, "2")
    assert [a.mode for a in trace.steps if a.pattern == 24] == ["relate"]
    res = apply_pattern(trace.rep, registry.get(24), 2, mode_filter="relate")
    assert res.status == "rejected"


# ------------------------------------------------------------- R1, R2
def _perpendicular(rep, a, b):
    return bool(rep.relations_of("perpendicular", a, b) or rep.relations_of("perpendicular", b, a))


def test_r2_one_asymptote_perpendicular_to_a_line():
    r = RECORDS[323]                     # IsPerpendicular(Z, OneOf(..)) and FootPoint(Z, OneOf(..)): one member
    rep, _ = initial(r["fact_expressions"], r["query_expressions"])
    group = "Asymptote(G)"
    (m,) = members(rep, group)
    assert rep.relations_of("on", "M", m) and rep.relations_of("on", "M", "Z") and _perpendicular(rep, "Z", m)


def test_r2_relation_with_the_set_is_read_with_one_member():
    r = RECORDS[1048]                    # IsPerpendicular(L, Asymptote(G)), FootPoint(L, Asymptote(G)) = M
    rep, _ = initial(r["fact_expressions"], r["query_expressions"])
    (m,) = members(rep, "Asymptote(G)")
    assert _perpendicular(rep, "L", m) and rep.relations_of("on", "M", m)


def test_r1_argument_order_and_named_asymptotes_kept_apart():
    r = RECORDS[4717]                    # FootPoint(l1, H) = P, the asymptote first; l1 ≠ l2 named
    rep, _ = initial(r["fact_expressions"], r["query_expressions"])
    assert rep.relations_of("on", "P", "l1") and rep.relations_of("on", "P", "H")
    assert rep.find("l1") != rep.find("l2")
    assert len(set(members(rep, "Asymptote(E)"))) == 2
