"""Answer parsing and mathematical equivalence.

Both reference answers (strings) and solver outputs are turned into a
canonical answer: a tuple ``(kind, payload)`` with kind in
  value      payload sympy expression
  equation   payload sympy expression ``lhs - rhs`` in x, y
  point      payload (x, y)
  set        payload tuple of canonical answers (unordered)
  interval   payload sympy Set (batch 2)
  multi      payload tuple of canonical answers (ordered, one per query)
"""
from __future__ import annotations

import re

import sympy as sp

from ..lang.parser import ParseError, parse_term
from ..lang.terms import AndT, App, ListT, Num, Rel, SetT, Sym, TupT

X, Y = sp.symbols("x y", real=True)
PM = sp.Symbol("pm__", real=True)
_NOTE = re.compile(r"[（(][^()（）]*[\u4e00-\u9fff][^()（）]*[)）]")


class AnswerError(ValueError):
    pass


def _value(term, params):
    if isinstance(term, Num):
        return term.sympy()
    if isinstance(term, Sym):
        return {"pi": sp.pi, "x": X, "y": Y, "pm": PM, "oo": sp.oo, "E": sp.E}.get(
            term.name, params.setdefault(term.name, sp.Symbol(term.name, real=True)))
    if isinstance(term, App):
        op, args = term.op, term.args
        if op in ("+", "-", "*", "/", "^"):
            a, b = (_value(t, params) for t in args)
            return a + b if op == "+" else a - b if op == "-" else a * b if op == "*" else a / b if op == "/" else a ** b
        if op == "neg":
            return -_value(args[0], params)
        funcs = {"sqrt": sp.sqrt, "Abs": sp.Abs, "Sin": sp.sin, "Cos": sp.cos, "Tan": sp.tan,
                 "ln": sp.log, "lg": lambda t: sp.log(t, 10),
                 "arccos": sp.acos, "arcsin": sp.asin, "arctan": sp.atan}
        if op in funcs:
            return funcs[op](_value(args[0], params))
        if op == "ApplyUnit":
            v = _value(args[0], params)
            return v * sp.pi / 180 if isinstance(args[1], Sym) and args[1].name == "degree" else v
    raise AnswerError(f"unsupported value {term}")


def _expand_pm(expr):
    if hasattr(expr, "has") and expr.has(PM):
        return [expr.subs(PM, 1), expr.subs(PM, -1)]
    return [expr]


def _canon(term, params):
    if isinstance(term, Rel) and term.op == "=":
        e = sp.expand(_value(term.lhs, params) - _value(term.rhs, params))
        alts = [("equation", a) for a in _expand_pm(e)]
        return alts[0] if len(alts) == 1 else ("set", tuple(alts))
    if isinstance(term, AndT):
        eqs = [t for t in term.items if isinstance(t, Rel) and t.op == "="]
        if len(eqs) == 1:
            return _canon(eqs[0], params)          # domain restrictions ignored (batch 2)
        raise AnswerError("conjunction answer")
    if isinstance(term, SetT):
        items = []
        for t in term.items:
            c = _canon(t, params)
            items.extend(c[1] if c[0] == "set" else [c])
        return ("set", tuple(items))
    if isinstance(term, TupT) and len(term.items) == 2:
        a, b = (_value(t, params) for t in term.items)
        if a in (-sp.oo, sp.oo) or b in (-sp.oo, sp.oo):
            return ("interval", sp.Interval.open(a, b))
        pts = [(pa, pb) for pa in _expand_pm(a) for pb in _expand_pm(b)]
        pts = list(dict.fromkeys(pts))
        return ("point", pts[0]) if len(pts) == 1 else ("set", tuple(("point", p) for p in pts))
    if isinstance(term, ListT) and len(term.items) == 2:
        a, b = (_value(t, params) for t in term.items)
        return ("interval", sp.Interval(a, b))
    if isinstance(term, App) and term.op in ("IntervalOC", "IntervalCO"):
        a, b = (_value(t, params) for t in term.args)
        return ("interval", sp.Interval(a, b, left_open=term.op == "IntervalOC", right_open=term.op == "IntervalCO"))
    if isinstance(term, App) and term.op == "+" and any(
            isinstance(t, (TupT, ListT, SetT)) or (isinstance(t, App) and t.op in ("IntervalOC", "IntervalCO", "+"))
            for t in term.args):
        parts = [_canon(t, params) for t in term.args]
        return ("interval", sp.Union(*(_as_set(p) for p in parts)))
    v = _value(term, params)
    alts = [("value", a) for a in _expand_pm(v)]
    return alts[0] if len(alts) == 1 else ("set", tuple(alts))


def _as_set(canon):
    kind, payload = canon
    if kind == "interval":
        return payload
    if kind == "value":
        return sp.FiniteSet(payload)
    if kind == "set" and all(k == "value" for k, _ in payload):
        return sp.FiniteSet(*(v for _, v in payload))
    if kind == "point":
        return sp.Interval.open(*payload)
    raise AnswerError("cannot form a union")


def _canon_part(text, params):
    """A bare comma list ("pm*1, pm*sqrt(5)") lists values; a parenthesised pair is a point."""
    term = parse_term(text)
    if isinstance(term, TupT) and not text.lstrip().startswith("("):
        items = []
        for t in term.items:
            c = _canon(t, params)
            items.extend(c[1] if c[0] == "set" else [c])
        return ("set", tuple(items))
    return _canon(term, params)


_ARC_BARE = re.compile(r"arc(cos|sin|tan)\s*([0-9][0-9./]*)")     # "arccos15/17" -> "arccos(15/17)"


def parse_answer(text: str):
    text = _NOTE.sub("", (text or "").strip())
    text = _ARC_BARE.sub(lambda m: f"arc{m.group(1)}({m.group(2)})", text)
    if not text:
        raise AnswerError("empty answer")
    parts = [p.strip() for p in re.split(r"[\n;]", text) if p.strip()]
    params = {}
    try:
        canon = [_canon_part(p, params) for p in parts]
    except (ParseError, TypeError, ValueError) as exc:
        raise AnswerError(str(exc)) from exc
    return canon[0] if len(canon) == 1 else ("multi", tuple(canon))


def _num_close(a, b):
    try:
        da, db = complex(sp.N(a, 30)), complex(sp.N(b, 30))
    except (TypeError, ValueError):
        return False
    return abs(da - db) <= 1e-8 * max(1.0, abs(db))


def _same_value(a, b):
    try:
        if sp.simplify(a - b) == 0:
            return True
    except (TypeError, ValueError):
        return False
    free = (getattr(a, "free_symbols", set()) | getattr(b, "free_symbols", set()))
    if not free:
        return _num_close(a, b)
    # random numeric probe for symbolic answers
    probe = {s: sp.Rational(7 + 3 * i, 5 + i) for i, s in enumerate(sorted(free, key=str))}
    return _num_close(a.subs(probe), b.subs(probe)) and _num_close(
        a.subs({s: v + 1 for s, v in probe.items()}), b.subs({s: v + 1 for s, v in probe.items()}))


def _same_equation(a, b):
    """Equal up to a non-zero constant factor (after clearing denominators)."""
    if a == 0 or b == 0:
        return a == b
    na, nb = sp.fraction(sp.together(a))[0], sp.fraction(sp.together(b))[0]
    try:
        pa, pb = sp.Poly(sp.expand(na), X, Y), sp.Poly(sp.expand(nb), X, Y)
    except sp.PolynomialError:
        ratio = sp.simplify(sp.together(a / b))
        return not (ratio.free_symbols & {X, Y}) and ratio != 0
    monos = set(pa.monoms()) | set(pb.monoms())
    ca = [pa.coeff_monomial(m) for m in monos]
    cb = [pb.coeff_monomial(m) for m in monos]
    # vectors proportional: all 2x2 minors vanish
    for i in range(len(ca)):
        for j in range(i + 1, len(ca)):
            if not _same_value(ca[i] * cb[j], ca[j] * cb[i]):
                return False
    return True


def equivalent(pred, gold):
    kp, kg = pred[0], gold[0]
    if kp == "set" and kg != "set":
        return len(pred[1]) == 1 and equivalent(pred[1][0], gold)
    if kg == "set" and kp != "set":
        return len(gold[1]) == 1 and equivalent(pred, gold[1][0])
    if kp != kg:
        if {kp, kg} == {"value", "point"}:
            return False
        return False
    if kp == "value":
        return _same_value(pred[1], gold[1])
    if kp == "equation":
        return _same_equation(pred[1], gold[1])
    if kp == "point":
        return all(_same_value(a, b) for a, b in zip(pred[1], gold[1]))
    if kp == "interval":
        return sp.simplify(pred[1].symmetric_difference(gold[1])) == sp.EmptySet
    if kp == "set":
        remaining = list(gold[1])
        if len(pred[1]) != len(remaining):
            return False
        for item in pred[1]:
            for i, g in enumerate(remaining):
                if equivalent(item, g):
                    del remaining[i]
                    break
            else:
                return False
        return True
    if kp == "multi":
        return len(pred[1]) == len(gold[1]) and all(equivalent(a, b) for a, b in zip(pred[1], gold[1]))
    return False


def matches(pred, gold_text: str) -> bool:
    try:
        gold = parse_answer(gold_text)
    except AnswerError:
        return False
    return pred is not None and equivalent(pred, gold)
