"""P2-G: reading a given standard form (TP 3–10 read modes).

The focal axis (opening direction) is taken from the equation (denominators nonzero
by its meaning) together with the same focal-axis / opening hints the P2-F write
modes use; Curve / ConicSection objects are typed by their equation; contradictory
or missing evidence is undetermined (never a choice).  Also TP 54 for a stated
midpoint merged into a point with another role."""
import pytest
import sympy as sp

from src.conic_solver.engine.applicator import apply_pattern
from src.conic_solver.engine.replay import initial, replay, replay_steps
from src.conic_solver.eval.answers import matches
from src.conic_solver.eval.data import load_v3
from src.conic_solver.patterns import registry
from src.conic_solver.patterns.common import conic_kind, curves, parabola_opening

RECORDS = {r["id"]: r for r in load_v3()}

# (id, TP sequence, read / midpoint modes used, in order)
REPLAYS = [
    (7, [3, 11], ["read_x"]),                         # focus on the x axis: m = 5
    (1913, [3, 0, 47, 13, 53], ["read_x"]),           # left / right foci, a, b > 0 only
    (332, [7, 3, 13, 11], ["read_right", "read_x"]),  # a focus = focus (3, 0) of the parabola
    (2244, [4, 11], ["read_y"]),                      # focus (0, √2)
    (6915, [4, 11], ["read_y"]),                      # focus (0, -2)
    (5657, [9, 4, 11], ["read_up", "read_y"]),        # same focus as the parabola x^2 = 4y
    (5581, [5, 21, 13, 12, 77], ["read_x"]),          # x^2/a^2 - y^2/b^2 = 1 without a, b > 0
    (4708, [5, 21, 12, 77], ["read_x"]),              # the same, asymptote y = 2x
    (3246, [5, 13, 3, 11, 21, 12], ["read_x", "read_x"]),
    (296, [9, 6, 13, 12], ["read_up", "read_y"]),     # a focus = focus of the parabola
    (679, [13, 9, 6, 12], ["read_up", "read_y"]),
    (3646, [6, 21, 13, 12, 77], ["read_y"]),          # y^2/a^2 - x^2/b^2 = 1 without signs
    (4535, [3, 11, 7, 29], ["read_x", "read_right"]),  # focus = right focus (2, 0) of the ellipse
    (5110, [7, 29], ["read_right"]),                  # directrix x = -2: a = 2
    (6559, [7, 29, 55], ["read_right"]),              # A(-2, 3) on the directrix
    (7384, [5, 8, 12], ["read_x", "read_left"]),      # focus = left focus of the hyperbola
    (1486, [8, 29], ["read_left"]),
    (6853, [9, 29], ["read_up"]),                     # directrix y = -1/2
    (3507, [9, 29], ["read_up"]),
    (4789, [10, 29], ["read_down"]),                  # y = ax^2, directrix y = 2
    (5741, [10, 29], ["read_down"]),
    (5814, [10, 29], ["read_down"]),
    (3466, [3, 58, 47, 0, 53, 53], ["read_x"]),       # C1: Curve x^2/6 + y^2/2 = 1
    (5019, [4, 11], ["read_y"]),                      # Curve x^2 + y^2/5 = 1: foci (0, ±2)
    (318, [6, 13, 12], ["read_y"]),                   # ConicSection kx^2 + 3y^2 = 1, k = -4
    (4104, [3, 11, 54, 61], ["read_x", "midpoint"]),  # MidPoint(MF) = B, the upper vertex
    (6773, [7, 29, 54, 53], ["read_right", "midpoint"]),  # MidPoint(AB) = F, the focus
]


@pytest.mark.parametrize("pid,tps,modes", REPLAYS)
def test_reading_replay(pid, tps, modes):
    r = RECORDS[pid]
    trace = replay(r["fact_expressions"], r["query_expressions"], tps)
    assert trace.status == "solved", trace.rejections
    assert matches(trace.answer, r["answer_expressions"]), trace.answer
    used = [a.mode for a in trace.steps if 3 <= a.pattern <= 10 or a.pattern == 54]
    assert used == modes
    assert all(a.direction == ("A2G" if a.mode.startswith("read") else "G2A") for a in trace.steps
               if 3 <= a.pattern <= 10 or a.pattern == 54)


def test_midpoint_that_is_a_focus_replays():
    # 6877: MidPoint(LineSegmentOf(A, C)) = F (the focus), recorded instance by instance
    r = RECORDS[6877]
    steps = [[7, "read_right", {"curve": "G"}], [17, "relate", {"curve": "G", "focus": "F", "point": "A"}],
             [29, "construct", {"curve": "G"}],
             [44, "point_difference", {"curve": "G", "line": "H", "mid": "None", "p": "A", "q": "B"}],
             [53, "compute", {"a": "A", "b": "B", "segment": "LineSegmentOf(A,B)"}],
             [54, "midpoint", {"mid": "F", "p": "A", "q": "C"}],
             [78, "parameterize", {"curve": "G", "line": "H", "point": "F"}], [42, "sum", {"elim": "Elim(H,G)"}],
             [34, "focal_chord", {"curve": "G", "elim": "Elim(H,G)", "p": "A", "q": "B"}]]
    trace = replay_steps(r["fact_expressions"], r["query_expressions"],
                         [{"tp": t, "mode": m, "binding": b} for t, m, b in steps])
    assert trace.status == "solved" and matches(trace.answer, r["answer_expressions"])


def _rep(facts, query="Eccentricity(G)", tps=()):
    rep, conflict = initial(facts, query)
    assert conflict is None
    for t, tp in enumerate(tps):
        res = apply_pattern(rep, registry.get(tp), t)
        assert res.status == "applied", [(a.mode, a.reason) for a in res.attempts]
        rep = res.rep
    return rep


def _attempts(rep, tp):
    res = apply_pattern(rep, registry.get(tp), 0)
    return res, {a.mode: (a.status, a.reason) for a in res.attempts}


# ------------------------------------------------- undetermined, never a choice
def test_equation_and_hint_disagree():
    rep = _rep("G: Ellipse;Expression(G) = (x^2/2 + y^2/5 = 1);PointOnCurve(Focus(G), xAxis)")
    for tp in (3, 4):
        res, att = _attempts(rep, tp)
        assert res.status == "rejected"
        assert att[f"read_{'x' if tp == 3 else 'y'}"][0] == "undetermined", att
    assert "frame" not in rep.get("G").attrs


def test_no_evidence_is_undetermined():
    rep = _rep("G: Ellipse;m: Number;Expression(G) = (x^2/m + y^2/4 = 1)")
    _, att = _attempts(rep, 3)
    assert att["read_x"][0] == "undetermined"
    res = apply_pattern(rep, registry.get(3), 0, mode_filter="classify")
    assert res.status == "applied"                   # type conditions only, axis left open


def test_hint_fixes_the_axis_and_classify_steps_aside():
    rep = _rep("G: Ellipse;m: Number;Expression(G) = (x^2/m + y^2/4 = 1);PointOnCurve(Focus(G), xAxis)")
    res = apply_pattern(rep, registry.get(3), 0, mode_filter="classify")
    assert [a.status for a in res.attempts] == ["inapplicable"]
    res = apply_pattern(rep, registry.get(3), 0, mode_filter="read_x")
    assert res.status == "applied"
    m = rep.params["m"]
    assert sp.Gt(m, 4) in [c.expr for c in res.rep.inequalities()]      # A > B: m > 4


def test_circle_is_not_read_as_an_ellipse():
    rep = _rep("G: Ellipse;Expression(G) = (x^2/3 + y^2/3 = 1);PointOnCurve(Focus(G), xAxis)")
    for tp in (3, 4):
        _, att = _attempts(rep, tp)
        assert att[f"read_{'x' if tp == 3 else 'y'}"][0] == "inapplicable", att


def test_conic_section_type_not_fixed_by_hints():
    r = RECORDS[385]           # ConicSection x^2 + m y^2 = 1, focus on the x axis
    rep, _ = initial(r["fact_expressions"], r["query_expressions"])
    _, att = _attempts(rep, 3)
    assert att["read_x"] == ("undetermined", "curve type not established by its equation")
    assert conic_kind(rep, "G") == "ConicSection" and "G" not in curves(rep, "Ellipse")


def test_parabola_hint_along_the_other_axis():
    rep = _rep("G: Parabola;p: Number;F: Point;Expression(G) = (y^2 = 2*p*x);Focus(G) = F;Coordinate(F) = (0, 2)")
    _, att = _attempts(rep, 7)
    assert att["read_right"][0] == "undetermined", att


def test_parabola_equation_and_directrix_disagree():
    rep = _rep("G: Parabola;Expression(G) = (y^2 = 4*x);Expression(Directrix(G)) = (x = 1)")
    for tp in (7, 8):
        _, att = _attempts(rep, tp)
        assert att[f"read_{'right' if tp == 7 else 'left'}"][0] == "undetermined", att


def test_point_on_directrix_fixes_the_opening():
    r = RECORDS[6559]
    rep, _ = initial(r["fact_expressions"], r["query_expressions"])
    assert parabola_opening(rep, "C", "x") == ("x", 1)
    assert parabola_opening(rep, "C") is None        # without the axis of the equation: no hint


# ------------------------------------------------- denominators nonzero (D2, option A)
def test_nonzero_denominators_read_without_signs():
    rep = _rep("G: Hyperbola;a: Number;b: Number;Expression(G) = (x^2/a^2 - y^2/b^2 = 1)")
    res = apply_pattern(rep, registry.get(5), 0, mode_filter="read_x")
    assert res.status == "applied"
    a, b = rep.params["a"], rep.params["b"]
    new = [c.expr for c in res.rep.inequalities() if c.source.startswith("step:0")]
    assert sp.Gt(a ** 2, 0) in new and sp.Lt(-b ** 2, 0) in new
    assert not any(isinstance(e, sp.Ne) for e in new)                # no separate d != 0
    assert res.rep.get("G").attrs["frame"]["axis"] == "x"


def test_numeric_equation_reading_unchanged():
    rep = _rep("G: Hyperbola;Expression(G) = (x^2/4 - y^2/9 = 1)")
    res = apply_pattern(rep, registry.get(5), 0, mode_filter="read_x")
    assert res.status == "applied"
    assert not [c for c in res.rep.inequalities() if c.source.startswith("step:0")]


# ------------------------------------------------- parameter letters keep both signs (D9, option A)
def test_parameter_squares_are_not_given_a_sign():
    # 2305: x^2/a^2 - y^2/b^2 = 1 without a, b > 0; a^2 = 1, b^2 = 4 read as the full
    # solution sets (no root chosen; the reference 1, 2 uses a notation convention the
    # data does not follow uniformly, 11 D9)
    r = RECORDS[2305]
    steps = [[5, "read_x", {"curve": "C1"}], [5, "read_x", {"curve": "C2"}], [21, "construct", {"curve": "C1"}],
             [21, "constrain", {"curve": "C2", "line": "Asymptote(C1)#+"}], [12, "relate", {"curve": "C1"}]]
    trace = replay_steps(r["fact_expressions"], r["query_expressions"],
                         [{"tp": t, "mode": m, "binding": b} for t, m, b in steps])
    assert matches(trace.answer, "{-1, 1}\n{-2, 2}"), trace.answer
    assert not trace.rep.assumptions


# ------------------------------------------------- TP 54: stated midpoint with another role
def test_midpoint_merged_into_a_focus_is_bound_once():
    r = RECORDS[6773]
    rep, _ = initial(r["fact_expressions"], r["query_expressions"])
    binds = registry.get(54).modes[0].bind(rep)
    assert binds == [{"mid": "F", "p": "A", "q": "B"}] or binds == [{"mid": "F", "p": "B", "q": "A"}]


def test_midpoint_that_is_an_endpoint_is_not_bound():
    # the focus F keeps its role; the stated midpoint survives as an alias whose point is an endpoint
    rep = _rep("G: Parabola;Expression(G) = (y^2 = 4*x);F: Point;Focus(G) = F;A: Point;"
               "MidPoint(LineSegmentOf(A, F)) = F", "Coordinate(A)")
    assert rep.find("MidPoint(LineSegmentOf(A,F))") == "F"
    assert registry.get(54).modes[0].bind(rep) == []


def test_centre_from_symmetric_foci_in_shape_quantities():
    # 724: Z shares the foci of G; after reading G they are (±c[G], 0), so Z's centre is
    # the origin and its write mode records no standard-position assumption
    from src.conic_solver.patterns.common import standard_centre
    r = RECORDS[724]
    rep = _rep(r["fact_expressions"], r["query_expressions"], [5])
    assert standard_centre(rep, "Z") is True
    res = apply_pattern(rep, registry.get(5), 1, mode_filter="write_x")
    assert res.status == "applied" and not res.rep.assumptions
