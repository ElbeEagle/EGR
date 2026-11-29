"""Exact given segment lengths, distinct from computed point distances."""
from dataclasses import dataclass
import re
import sympy as sp


@dataclass(frozen=True)
class GivenSegmentLengthFact:
    points: tuple[str, str]
    value: sp.Rational
    sources: tuple[str, ...]


def collect_given_lengths(state, parts):
    consumed = set()
    pattern = r'Abs\(\s*LineSegmentOf\(\s*(\w+)\s*,\s*(\w+)\s*\)\s*\)\s*=\s*(.+)'
    for i, text in enumerate(parts):
        match = re.fullmatch(pattern, text)
        if not match:
            continue
        first, second, literal = match.groups()
        points = tuple(sorted((first, second)))
        if first == second or any(state.entities.get(p) != 'Point' for p in points):
            raise ValueError('Given length requires two distinct declared points')
        number = re.fullmatch(r'(\d+)(?:\s*/\s*(\d+))?', literal)
        if number is None:
            raise ValueError('Given length only supports positive integer/rational literals')
        numerator, denominator = int(number[1]), int(number[2] or 1)
        if numerator <= 0 or denominator <= 0:
            raise ValueError('Given length must be positive and finite')
        value = sp.Rational(numerator, denominator)
        old = state.given_lengths.get(points)
        if old is not None and old.value != value:
            raise ValueError('Conflicting given segment lengths')
        source = f'f{i}'
        state.given_lengths[points] = GivenSegmentLengthFact(
            points, value, (*(old.sources if old else ()), source))
        state.provenance[source] = tuple(f'entity:{p}' for p in points)
        consumed.add(i)
    return consumed
