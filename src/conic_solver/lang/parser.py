"""Parser: Conic10K formal sentences -> term trees.

The formal language is close to Python expression syntax.  After a small
normalisation (``^`` -> ``**``, single ``=`` -> ``==``, keyword-safe names)
each sentence is parsed by :mod:`ast` and converted into :mod:`terms` nodes.
"""
from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field

from .vocabulary import ALIASES
from .terms import AndT, App, ListT, Num, Rel, SetT, Sym, Term, TupT

_DECL = re.compile(r"^\s*([A-Za-z_][\w]*(?:\s*,\s*[A-Za-z_][\w]*)*)\s*:\s*([A-Za-z_]\w*)\s*$")
_SINGLE_EQ = re.compile(r"(?<![<>!=])=(?!=)")
_KEYWORDS = {"lambda", "in", "is", "not", "or", "and", "if", "else", "for", "def",
             "class", "return", "yield", "pass", "from", "import", "as", "with",
             "global", "del", "try", "while", "break", "continue", "assert",
             "raise", "except", "finally", "async", "await", "nonlocal", "None"}
_KEYWORD_RE = re.compile(r"\b(" + "|".join(sorted(_KEYWORDS)) + r")\b")
_REL = {ast.Eq: "=", ast.NotEq: "!=", ast.Lt: "<", ast.Gt: ">",
        ast.LtE: "<=", ast.GtE: ">="}
_BIN = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/", ast.Pow: "^"}

KEYWORD_SUFFIX = "_kw"


class ParseError(ValueError):
    pass


@dataclass
class ParsedProblem:
    """Syntax-level view of one problem.

    declarations: ordered (name, type) pairs from ``A, B: Point``.
    facts: (sentence_index, raw_text, Term) for every non-declaration fact.
    queries: (raw_text, Term) for each query sentence.
    errors: (where, raw_text, message) for sentences that failed to parse.
    """
    declarations: list = field(default_factory=list)
    facts: list = field(default_factory=list)
    queries: list = field(default_factory=list)
    errors: list = field(default_factory=list)

    @property
    def ok(self):
        return not self.errors


def fix_half_open(text: str) -> str:
    """Rewrite half-open intervals ``(a, b]`` / ``[a, b)`` as calls.

    ``(a, b]`` becomes ``IntervalOC(a, b)`` (open-closed) and ``[a, b)``
    becomes ``IntervalCO(a, b)``; matched brackets are left untouched.
    """
    chars = list(text)
    stack = []
    pairs = {")": "(", "]": "["}
    for i, ch in enumerate(chars):
        if ch in "([":
            stack.append(i)
        elif ch in ")]" and stack:
            j = stack.pop()
            if chars[j] != pairs[ch]:
                name = "IntervalOC(" if chars[j] == "(" else "IntervalCO("
                chars[j] = name
                chars[i] = ")"
    return "".join(chars)


def normalize(text: str) -> str:
    s = fix_half_open(text.strip())
    s = s.replace("^", "**")
    s = s.replace("（", "(").replace("）", ")").replace("，", ",")
    s = _SINGLE_EQ.sub("==", s)
    s = _KEYWORD_RE.sub(lambda m: m.group(1) + KEYWORD_SUFFIX, s)
    return s


def original_name(name: str) -> str:
    return name[: -len(KEYWORD_SUFFIX)] if name.endswith(KEYWORD_SUFFIX) and name[: -len(KEYWORD_SUFFIX)] in _KEYWORDS else name


def parse_term(text: str) -> Term:
    try:
        tree = ast.parse(normalize(text), mode="eval")
    except SyntaxError as exc:
        raise ParseError(f"syntax: {exc.msg}") from exc
    return _convert(tree.body)


def _convert(node) -> Term:
    if isinstance(node, ast.Name):
        return Sym(original_name(node.id))
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool):
            return Sym(str(node.value))
        if isinstance(node.value, (int, float)):
            return Num(repr(node.value))
        raise ParseError(f"unsupported constant {node.value!r}")
    if isinstance(node, ast.BinOp):
        if isinstance(node.op, ast.BitAnd):
            return AndT(_flatten_and(node))
        op = _BIN.get(type(node.op))
        if op is None:
            raise ParseError(f"unsupported operator {type(node.op).__name__}")
        return App(op, (_convert(node.left), _convert(node.right)))
    if isinstance(node, ast.UnaryOp):
        if isinstance(node.op, ast.USub):
            return App("neg", (_convert(node.operand),))
        if isinstance(node.op, ast.UAdd):
            return _convert(node.operand)
        raise ParseError("unsupported unary operator")
    if isinstance(node, ast.Compare):
        parts = []
        left = node.left
        for op, right in zip(node.ops, node.comparators):
            rel = _REL.get(type(op))
            if rel is None:
                raise ParseError(f"unsupported comparison {type(op).__name__}")
            parts.append(Rel(rel, _convert(left), _convert(right)))
            left = right
        return parts[0] if len(parts) == 1 else AndT(tuple(parts))
    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.keywords:
            raise ParseError("unsupported call form")
        name = original_name(node.func.id)
        return App(ALIASES.get(name, name), tuple(_convert(a) for a in node.args))
    if isinstance(node, ast.Tuple):
        return TupT(tuple(_convert(e) for e in node.elts))
    if isinstance(node, ast.Set):
        return SetT(tuple(_convert(e) for e in node.elts))
    if isinstance(node, ast.List):
        return ListT(tuple(_convert(e) for e in node.elts))
    if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.And):
        return AndT(tuple(_convert(v) for v in node.values))
    raise ParseError(f"unsupported syntax {type(node).__name__}")


def _flatten_and(node):
    out = []
    for side in (node.left, node.right):
        if isinstance(side, ast.BinOp) and isinstance(side.op, ast.BitAnd):
            out.extend(_flatten_and(side))
        else:
            out.append(_convert(side))
    return tuple(out)


def split_sentences(text: str):
    return [s.strip() for s in (text or "").split(";") if s.strip()]


def parse_problem(fact_expressions: str, query_expressions: str) -> ParsedProblem:
    result = ParsedProblem()
    for index, sentence in enumerate(split_sentences(fact_expressions)):
        decl = _DECL.match(sentence)
        if decl:
            names = [n.strip() for n in decl.group(1).split(",")]
            result.declarations.extend((n, decl.group(2)) for n in names)
            continue
        try:
            result.facts.append((index, sentence, parse_term(sentence)))
        except ParseError as exc:
            result.errors.append(("fact", sentence, str(exc)))
    for sentence in split_sentences(query_expressions):
        try:
            result.queries.append((sentence, parse_term(sentence)))
        except ParseError as exc:
            result.errors.append(("query", sentence, str(exc)))
    return result
