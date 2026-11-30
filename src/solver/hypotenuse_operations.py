"""Positive hypotenuse from two positive finite numeric legs."""
import sympy as sp
from .transition_primitives import TransitionError


def hypotenuse(first, second):
    first, second = map(sp.sympify, (first, second))
    if any(v.free_symbols or v.is_real is not True or v.is_finite is not True for v in (first, second)):
        raise TransitionError('undetermined', 'Finite numeric legs required')
    if any(v.is_positive is not True for v in (first, second)):
        raise TransitionError('inapplicable', 'Positive legs required')
    square = sp.simplify(first**2 + second**2)
    return square, sp.sqrt(square)
