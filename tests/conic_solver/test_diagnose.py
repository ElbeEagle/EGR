"""Offline diagnosis tool (eval.diagnose): strata, sampling, extrapolation, failure location."""
from pathlib import Path

from src.conic_solver.eval import diagnose as D
from src.conic_solver.eval.data import load_v3

RECORDS = {r["id"]: r for r in load_v3()}
PKG = Path(D.__file__).resolve().parents[1]


def test_query_types():
    assert D.query_type("Eccentricity(G)") == "eccentricity"
    assert D.query_type("Expression(G)") == "equation"
    assert D.query_type("Coordinate(P)") == "coordinate"
    assert D.query_type("m") == "variable" and D.query_type("k1*k2") == "variable"
    assert D.query_type("Abs(LineSegmentOf(A, B))") == "length"
    assert D.query_type("Perimeter(TriangleOf(A, B, F2))") == "length"
    assert D.query_type("Area(TriangleOf(A, B, O))") == "area"
    assert D.query_type("Slope(LineOf(A, B))") == "slope"
    assert D.query_type("Cos(AngleOf(A, F, B))") == "other"
    assert D.query_type("a;b") == "other"


def test_time_band_and_answer_kind():
    assert D.time_band(20.3) == "full" and D.time_band(5) == "mid" and D.time_band(0.4) == "fast"
    assert D.answer_kind("{x^2=4*y, y^2=-8*x}") == "set"
    assert D.answer_kind("x^2/4+y^2=1") == "equation"
    assert D.answer_kind("pm*2") == "set"


def _population():
    out, pid = [], 0
    for band, qtype, size in (("full", "equation", 40), ("full", "length", 7), ("fast", "equation", 50),
                              ("mid", "area", 3)):
        for _ in range(size):
            pid += 1
            out.append({"id": pid, "band": band, "qtype": qtype})
    return out


def test_stratified_sample_is_deterministic_proportional_and_covers_strata():
    pop = _population()
    a, b = D.stratified_sample(pop, n=20, seed=10), D.stratified_sample(pop, n=20, seed=10)
    assert [x["id"] for x in a] == [x["id"] for x in b]
    by = {}
    for x in a:
        by.setdefault((x["band"], x["qtype"]), []).append(x["id"])
    assert set(by) == {("full", "equation"), ("full", "length"), ("fast", "equation"), ("mid", "area")}
    assert all(len(v) >= 2 for v in by.values())
    assert len(by[("fast", "equation")]) > len(by[("full", "length")])
    assert len(set(x["id"] for x in a)) == len(a)


def test_extrapolation_weights_strata_and_keeps_the_sample_count_as_floor():
    pop = _population()
    smp = D.stratified_sample(pop, n=20, seed=10)
    labels = [{"id": x["id"], "primary": "C" if x["qtype"] == "equation" else "M"} for x in smp]
    est = D.extrapolate(smp, labels)
    assert est["C"]["estimate"] == 90 and est["M"]["estimate"] == 10
    assert est["C"]["low"] <= 90 <= est["C"]["high"] and est["M"]["low"] >= est["M"]["sample"]


def test_locate_finds_a_store_that_fixes_the_goal_c1():
    d = D.locate_one(RECORDS[4732])          # |MF1| + |MF2| = 10 and = 2a: a = 5 (09, C1)
    assert d["sat"]["answer"] is None
    check = d["pool"]["check"]
    assert check["status"] == "unique"
    assert {t["target"]: t["roots"] for t in check["targets"]}["a[G]"] == ["5"]
    assert d["auto"] == "C?"


def test_locate_flags_pm_notation_and_missing_equation():
    d = D.locate_one(RECORDS[876])           # focus written as (0, pm*1)
    assert d["r0"]["pm"] and d["auto"] == "R-pm?"
    # P2-G: x = 0 puts the focus on the y axis, so 4 write_y gives an equation in a, b;
    # pm is still an undetermined parameter, so the store does not fix the goal
    assert d["check"]["status"] == "underdetermined"


def test_solving_path_never_imports_the_diagnosis_module():
    for sub in ("lang", "representation", "patterns", "engine"):
        for f in (PKG / sub).glob("*.py"):
            assert "diagnose" not in f.read_text(encoding="utf-8"), f
