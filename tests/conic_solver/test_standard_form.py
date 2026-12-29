"""P2-F: TP 3–10 write modes (standard form written in a, b or p once the curve type and
focal axis / opening direction are fixed), the focal-axis and centre judgments they use,
and the TP 77 guard found with them (09 D8)."""
import pytest

from src.conic_solver.engine.applicator import apply_pattern
from src.conic_solver.engine.extract import extract
from src.conic_solver.engine.replay import initial, replay, search
from src.conic_solver.eval.answers import matches
from src.conic_solver.eval.data import load_v3
from src.conic_solver.patterns import registry
from src.conic_solver.patterns.common import (STANDARD_POSITION, focal_axis, parabola_opening,
                                              standard_centre)

RECORDS = {r["id"]: r for r in load_v3()}

# (id, TP sequence, mode of the write step, standard-position assumption expected)
REPLAYS = [
    (486, [3, 44, 11, 72], "write_x", False),   # focus (3, 0), centre O, chord midpoint (2, -1)
    (6711, [3, 13, 11], "write_x", True),       # foci on the x axis, e = √2/2, through (2, 1)
    (2232, [9, 13, 11, 3], "write_x", False),   # vertex = focus of x^2 = 8√3y: axis fixed only after TP 9
    (712, [4, 13, 11, 32], "write_y", False),   # foci on the y axis, e = 1/2, focal triangle
    (2272, [4, 11, 4, 11], "write_y", False),   # same foci as x^2/6 + y^2/9 = 1, through (-1, -2)
    (456, [5, 12, 24], "write_x", False),       # right focus (√2, 0), perpendicular asymptotes
    (6083, [5, 12], "write_x", False),          # F1(-2, 0), F2(2, 0), through (2, √2)
    (4253, [6, 12], "write_y", True),           # vertex (0, 2), focal length 6
    (1425, [9, 6, 13, 12], "write_y", False),   # a focus = focus of y = x^2/8, e = 2
    (788, [5, 12, 7], "write_right", False),    # focus = right focus of x^2/16 - y^2/9 = 1
    (1841, [7, 29], "write_right", True),       # directrix x + 1 = 0
    (527, [8], "write_left", True),             # focus (-1, 0)
    (4348, [8], "write_left", False),           # vertex O, axis x, through (-2, 3)
    (63, [9], "write_up", True),                # focus (0, 1)
    (1021, [9], "write_up", False),             # vertex O, focus on the y axis, through (2, 4)
    (6402, [10], "write_down", False),          # vertex O, focus (0, -3)
    (1399, [10, 29], "write_down", True),       # directrix y = 1
]


@pytest.mark.parametrize("pid,tps,mode,assumed", REPLAYS)
def test_write_replay(pid, tps, mode, assumed):
    r = RECORDS[pid]
    trace = replay(r["fact_expressions"], r["query_expressions"], tps)
    assert trace.status == "solved", trace.rejections
    assert matches(trace.answer, r["answer_expressions"]), trace.answer
    writes = [a for a in trace.steps if a.mode.startswith("write")]
    assert [a.mode for a in writes] == [mode] and writes[0].direction == "G2A"
    standard = [t for t, _ in trace.rep.assumptions if "standard position" in t]
    assert bool(standard) == assumed, trace.rep.assumptions


def _rep(facts, query="Expression(G)", tps=()):
    rep, conflict = initial(facts, query)
    assert conflict is None
    for t, tp in enumerate(tps):
        res = apply_pattern(rep, registry.get(tp), t)
        assert res.status == "applied", [(a.mode, a.reason) for a in res.attempts]
        rep = res.rep
    return rep


def _write_bindings(rep):
    return {(tp, m.name): m.bind(rep) for tp in range(3, 11) for m in registry.get(tp).modes
            if m.name.startswith("write")}


def test_write_modes_are_g2a():
    for tp in range(3, 11):
        writes = [m for m in registry.get(tp).modes if m.name.startswith("write")]
        assert len(writes) == 1 and writes[0].direction == "G2A", tp
        assert registry.get(tp).modes[0].direction == "A2G"           # forward read mode


# --------------------------------------------------- axis cannot be decided
@pytest.mark.parametrize("pid", [1025, 5753])
def test_undecidable_axis_gives_no_binding(pid):
    # 1025: foci on "an axis", focal length and minor axis known (answer: two equations);
    # 5753: the parabola's focus lies on a line (two openings possible)
    r = RECORDS[pid]
    rep, _ = initial(r["fact_expressions"], r["query_expressions"])
    assert all(b == [] for b in _write_bindings(rep).values())


def test_undecidable_axis_is_unresolved():
    r = RECORDS[1025]
    trace = search(r["fact_expressions"], r["query_expressions"], max_depth=7, max_nodes=300,
                   prior=r.get("models"), time_budget=20)
    assert trace.status == "unresolved"
    assert not any(a.mode.startswith("write") for a in trace.steps)


def test_contradictory_axis_hints_give_no_binding():
    rep = _rep("G: Ellipse;F: Point;PointOnCurve(Focus(G), xAxis);OneOf(Focus(G)) = F;Coordinate(F) = (0, 2)")
    assert focal_axis(rep, "G") is None
    assert all(b == [] for b in _write_bindings(rep).values())


def test_ellipse_vertex_does_not_fix_the_axis():
    # 444: the vertex (0, 2) may be a minor-axis endpoint; the focus fixes the axis once
    # TP 7 has read the parabola whose focus it is
    r = RECORDS[444]
    rep, _ = initial(r["fact_expressions"], r["query_expressions"])
    assert focal_axis(rep, "H") is None
    rep = _rep(r["fact_expressions"], r["query_expressions"], [7])
    assert focal_axis(rep, "H") == "x"


def test_hyperbola_vertex_and_parabola_point_fix_the_axis():
    r = RECORDS[4253]
    rep, _ = initial(r["fact_expressions"], r["query_expressions"])
    assert focal_axis(rep, "G") == "y"
    r = RECORDS[4348]
    rep, _ = initial(r["fact_expressions"], r["query_expressions"])
    assert parabola_opening(rep, "G") == ("x", -1)


def test_major_axis_on_a_coordinate_axis_fixes_the_axis():
    r = RECORDS[2623]                    # OverlappingLine(MajorAxis(G), yAxis)
    rep, _ = initial(r["fact_expressions"], r["query_expressions"])
    assert focal_axis(rep, "G") == "y"


# ------------------------------------------------------------------ centre
@pytest.mark.parametrize("facts", [
    "G: Ellipse;F1: Point;F2: Point;Focus(G) = {F1, F2};Coordinate(F1) = (1, 0);Coordinate(F2) = (3, 0)",
    "G: Ellipse;C: Point;Center(G) = C;Coordinate(C) = (1, 1);PointOnCurve(Focus(G), xAxis)",
])
def test_centre_off_the_origin_gives_no_binding(facts):
    rep = _rep(facts)
    assert standard_centre(rep, "G") is False
    assert all(b == [] for b in _write_bindings(rep).values())


def test_centre_fixed_by_symmetry_axes_or_asymptotes():
    for pid, curve in ((3879, "G"), (177, "G")):   # SymmetryAxis(G) = axis; Center(G) = O
        r = RECORDS[pid]
        rep, _ = initial(r["fact_expressions"], r["query_expressions"])
        assert standard_centre(rep, curve) is True, pid
    rep = _rep("G: Hyperbola;Expression(Asymptote(G)) = (y = pm*(2*x));PointOnCurve(Focus(G), xAxis)")
    assert standard_centre(rep, "G") is True        # the pair y = ±2x meets at the origin


def test_standard_position_assumption_text():
    r = RECORDS[6711]
    rep = _rep(r["fact_expressions"], r["query_expressions"], [3])
    assert (STANDARD_POSITION.format(g="C"), "step:0:TP3:write_x") in rep.assumptions


# ----------------------------------------------------------- answer, reuse
def test_equation_goal_with_open_parameters_is_not_read():
    # 856: foci on the x axis and e = 1/3 only: the equation keeps a free scale
    r = RECORDS[856]
    trace = replay(r["fact_expressions"], r["query_expressions"], [3, 13, 11])
    assert trace.status == "unresolved"
    assert extract(trace.rep, final=True, allow_params=False) is None


def test_curve_with_equation_or_frame_is_not_rewritten():
    r = RECORDS[715]                                   # x^2/16 - y^2/8 = 1 is given
    rep, _ = initial(r["fact_expressions"], r["query_expressions"])
    assert all(b == [] for b in _write_bindings(rep).values())
    r = RECORDS[6711]
    rep = _rep(r["fact_expressions"], r["query_expressions"], [3])
    assert all(b == [] for b in _write_bindings(rep).values())
    assert registry.get(3).mode("read_x").bind(rep) == []


def test_ellipse_records_a_greater_than_b():
    r = RECORDS[6711]
    rep = _rep(r["fact_expressions"], r["query_expressions"], [3])
    a, b = rep.quantity("C", "a"), rep.quantity("C", "b")
    assert any(rep.evaluate(c.expr) == (a > b) for c in rep.inequalities())


# ------------------------------------------------------------- TP 77 guard
def test_77_does_not_homogenise_with_a_numeric_c():
    # 2349: c = 4 is known; dividing by a with a = 1 used to give e = c = 4 (09 D8)
    r = RECORDS[2349]
    rep = _rep(r["fact_expressions"], r["query_expressions"], [5, 1, 12, 13])
    assert registry.get(77).mode("eccentricity").bind(rep) == []
    trace = search(r["fact_expressions"], r["query_expressions"], max_depth=7, max_nodes=300,
                   prior=r.get("models"), time_budget=20)
    assert trace.status != "solved" or matches(trace.answer, r["answer_expressions"])
