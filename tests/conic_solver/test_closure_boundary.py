"""Closure boundary (docs/核心开发/06): no silent root choice, complete solution lists."""
import sympy as sp

from src.conic_solver.engine import closure
from src.conic_solver.engine.extract import extract
from src.conic_solver.engine.replay import initial, replay
from src.conic_solver.eval.answers import matches
from src.conic_solver.eval.data import load_v3
from src.conic_solver.representation.model import X, Y

RECORDS = {r["id"]: r for r in load_v3()}
x, y = sp.symbols("x y")


# ---------------------------------------------------------------- E2: goal read-out only
def test_indistinguishable_solutions_give_readout_not_values():
    # (a, b) in {(1, 3), (3, 1), (-1, -3), (-3, -1)}: (a + b)^2 = 16 under each, no root is chosen
    rep, conflict = initial("a: Number; b: Number; a^2 + b^2 = 10; a*b = 3", "(a+b)^2")
    assert conflict is None
    assert extract(rep) == ("value", 16)
    assert not rep.values and rep.goal_readout == (16,)


def test_distinguishable_solutions_stay_unread():
    rep, conflict = initial("a: Number; b: Number; a^2 + b^2 = 10; a*b = 3", "a+b")
    assert conflict is None
    assert extract(rep) is None and rep.goal_readout is None and not rep.values


def test_equation_goal_readout_leaves_signs_open():
    # 858: x^2/a^2 + y^2/b^2 = 1 through two points: a = ±3, b = ±sqrt(3) give one equation
    r = RECORDS[858]
    rep, conflict = initial(r["fact_expressions"], r["query_expressions"])
    assert conflict is None
    assert extract(rep, final=True) == ("equation", X**2 / 9 + Y**2 / 3 - 1)
    assert not any(str(s) in ("a", "b") for s in rep.values)


def test_unchosen_eccentric_angle_is_not_a_conflict():
    # 3441: with θ of P left open (F1, F2 unordered), |PF1| + |PF2| - 2a is an identity in θ
    # that sp.solve answers with []; it must not be read as "no admissible root"
    r = RECORDS[3441]
    trace = replay(r["fact_expressions"], r["query_expressions"], [3, 0, 37, 53, 53, 54])
    assert trace.status == "solved" and matches(trace.answer, r["answer_expressions"])
    th = sp.Symbol("t", real=True)
    e = -4 * sp.sqrt(3) + sp.sqrt((2 * sp.sqrt(3) * sp.cos(th) + 3) ** 2 + 3 * sp.sin(th) ** 2) \
        + sp.sqrt((2 * sp.sqrt(3) * sp.cos(th) - 3) ** 2 + 3 * sp.sin(th) ** 2)
    assert closure._vanishes_identically(e, th)
    assert not closure._vanishes_identically(e + sp.cos(th) / 10, th)


# ---------------------------------------------------------------- E3: completeness check
def test_completeness_check_splits_absolute_values():
    system = [sp.Abs(x) - 2, y - x]
    assert closure.missed_real_solution(system, [x, y], [{x: 2, y: 2}]) is True
    assert closure.missed_real_solution(system, [x, y], [{x: 2, y: 2}, {x: -2, y: -2}]) is False


def test_completeness_check_squares_away_two_roots():
    # |PF1| + |PF2| = 4 with F = (±1, 0) (the ellipse x^2/4 + y^2/3 = 1) meets y = 0 at x = ±2
    system = [sp.sqrt((x - 1) ** 2 + y**2) + sp.sqrt((x + 1) ** 2 + y**2) - 4, y]
    assert closure.missed_real_solution(system, [x, y], [{x: 2, y: 0}]) is True
    assert closure.missed_real_solution(system, [x, y], [{x: 2, y: 0}, {x: -2, y: 0}]) is False


def test_line_through_focus_second_intersection_is_found():
    # 2256: SymPy returns only A = (4/3, 1/3) for y = x - 1 with |AF1| + |AF2| = 2√2;
    # A = (0, -1) is the other intersection, so A must not be fixed silently
    system = [-x + y + 1, sp.sqrt(y**2 + (x - 1) ** 2) + sp.sqrt(y**2 + (x + 1) ** 2) - 2 * sp.sqrt(2)]
    assert closure.missed_real_solution(system, [x, y], [{x: sp.Rational(4, 3), y: sp.Rational(1, 3)}]) is True


def test_trigonometric_system_stays_undecided():
    t = sp.Symbol("t", real=True)
    assert closure.missed_real_solution([sp.cos(t) - y, y - sp.Rational(1, 2)], [t, y],
                                        [{t: sp.pi / 3, y: sp.Rational(1, 2)}]) is None


def test_goal_sign_is_decided_numerically():
    # 3389: with F1, F2 unordered the area reads 3·tan(acos(11/14)/2) (= 3√3/5), whose sign
    # SymPy leaves undecided; the positive area must still be admitted
    r = RECORDS[3389]
    trace = replay(r["fact_expressions"], r["query_expressions"], [3, 11, 47, 47, 47, 0, 13, 30])
    assert trace.status == "solved" and matches(trace.answer, r["answer_expressions"])
