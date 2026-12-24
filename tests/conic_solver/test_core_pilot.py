"""P1 pilot tests: parser, representation, closure boundary, replay of pilot TPs."""
import pytest
import sympy as sp

from src.conic_solver.engine.applicator import apply_pattern
from src.conic_solver.engine.closure import close
from src.conic_solver.engine.extract import extract
from src.conic_solver.engine.replay import replay, search
from src.conic_solver.eval.answers import equivalent, matches, parse_answer
from src.conic_solver.eval.data import load_v3
from src.conic_solver.lang.parser import parse_problem, parse_term
from src.conic_solver.patterns import registry
from src.conic_solver.representation.builder import build

RECORDS = {r["id"]: r for r in load_v3()}

# (problem id, pattern sequence) — answers come from the dataset
PILOT_REPLAYS = [
    (2, [5, 21]), (5, [9, 17]), (5, [9, 29, 2, 52]), (9, [3, 11, 5, 12]),
    (7722, [5, 12, 1]), (858, []), (3723, [9, 29, 52]), (946, [9, 29, 52]),
    (1793, [9, 29, 52]), (5988, [3, 11, 13]), (7488, [4, 11, 13]), (1586, [5, 12, 13]),
    (4528, [6, 12, 13]), (65, [5, 21]), (200, [5, 21]), (353, [5, 21]), (380, [6, 21]),
    (549, [6, 21]), (1516, [4]), (149, [5, 12]), (19, [7, 17]), (30, [7, 29, 52]),
    (18, [8, 17]), (226, [9, 17]), (96, [1, 5, 12]), (140, [6, 12]), (2831, [3, 53]),
]


@pytest.mark.parametrize("pid,tps", PILOT_REPLAYS)
def test_pilot_replay(pid, tps):
    r = RECORDS[pid]
    trace = replay(r["fact_expressions"], r["query_expressions"], tps)
    assert trace.status == "solved", trace.rejections
    assert matches(trace.answer, r["answer_expressions"]), trace.answer
    assert all(s.status == "applied" for s in trace.steps)


def test_search_finds_pilot_without_labels():
    r = RECORDS[2]
    trace = search(r["fact_expressions"], r["query_expressions"])
    assert matches(trace.answer, r["answer_expressions"])
    assert [s.pattern for s in trace.steps] == [5, 21]
    assert [s.direction for s in trace.steps] == ["A2G", "G2A"]


def test_closure_applies_no_theorem():
    """Closure must not produce c from a, b: that is TP 11/12's job."""
    rep, _ = build("G: Ellipse;Expression(G) = (x^2/25 + y^2/9 = 1)", "FocalLength(G)")
    assert close(rep) is None
    res = apply_pattern(rep, registry.get(3), 0)
    assert res.status == "applied"
    c = res.rep.quantity("G", "c")
    assert c not in res.rep.values and extract(res.rep) is None
    res2 = apply_pattern(res.rep, registry.get(11), 1)
    assert extract(res2.rep) == ("value", 8)


def test_wrong_orientation_is_rejected():
    rep, _ = build("G: Ellipse;Expression(G) = (y^2/25 + x^2/9 = 1)", "Eccentricity(G)")
    res = apply_pattern(rep, registry.get(3), 0)
    assert res.status == "rejected"
    assert {a.status for a in res.attempts} == {"inapplicable"}
    assert apply_pattern(rep, registry.get(4), 0).status == "applied"


def test_multiple_roots_are_not_chosen():
    # |PF2| = 1 or 33 without the c - a bound would stay undetermined
    rep, _ = build("G: Hyperbola;m: Real;m^2 = 4", "m")
    close(rep)
    assert extract(rep) is None
    assert extract(rep, final=True)[0] == "set"


def test_reapplication_is_no_op():
    r = RECORDS[2]
    rep, _ = build(r["fact_expressions"], r["query_expressions"])
    first = apply_pattern(rep, registry.get(5), 0)
    second = apply_pattern(first.rep, registry.get(5), 1)
    assert second.status == "rejected"


def test_parser_half_open_and_keywords():
    assert str(parse_term("In(r,(0,1])")) == "In(r, IntervalOC(0, 1))"
    p = parse_problem("lambda: Number;lambda>0;A, B: Point", "lambda")
    assert p.ok and ("A", "Point") in p.declarations


def test_builder_records_given_conditions_only():
    rep, _ = build("G: Hyperbola;m: Number;m>0;Expression(G) = (x^2/4 - y^2/m^2 = 1);"
                   "Expression(OneOf(Asymptote(G))) = (5*x - 2*y = 0)", "m")
    assert not rep.opaque and not rep.values
    assert rep.goal.kind == "value"
    assert any(o.type == "LineSet" for o in rep.objects.values())


@pytest.mark.parametrize("a,b,same", [
    ("sqrt(2)/2", "1/sqrt(2)", True), ("3*x+4*y-5=0", "(3/5)*x+(4/5)*y-1=0", True),
    ("x-y=0", "x=y", True), ("(pm*sqrt(2),0)", "{(sqrt(2),0),(-sqrt(2),0)}", True),
    ("y=pm*(sqrt(3)/3)*x", "{y=sqrt(3)*x/3, y=-sqrt(3)*x/3}", True), ("[4, +oo)", "[4,oo)", True),
    ("x^2/4+y^2/3=1", "x^2/3+y^2/4=1", False), ("(1,2)", "(2,1)", False), ("y=2*x", "y=-2*x", False),
])
def test_answer_equivalence(a, b, same):
    assert equivalent(parse_answer(a), parse_answer(b)) is same


def test_label_guided_search_reorders_weak_labels():
    # ID 5 labels [9, 2, 29, 17] put TP 2 before TP 29, which needs the directrix
    r = RECORDS[5]
    trace = search(r["fact_expressions"], r["query_expressions"], prior=r["models"])
    assert matches(trace.answer, r["answer_expressions"])
    order = [s.pattern for s in trace.steps]
    assert order[0] == 9 and (2 not in order or 29 in order[:order.index(2)])


def test_ellipse_has_four_vertices():
    r = RECORDS[4880]
    trace = replay(r["fact_expressions"], r["query_expressions"], [3, 11])
    assert matches(trace.answer, r["answer_expressions"])
