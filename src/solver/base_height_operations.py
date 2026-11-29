"""Numeric area from an already established positive base and height."""
import sympy as sp
from .transition_primitives import TransitionError


def base_height_area(base, height):
    base,height=map(sp.sympify,(base,height))
    if any(v.free_symbols or v.is_real is not True or v.is_finite is not True or v.is_positive is not True for v in (base,height)):
        raise TransitionError('inapplicable', 'Positive finite base and height required')
    return sp.simplify(base*height/2)
