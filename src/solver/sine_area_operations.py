"""Finite positive side lengths and an included interior angle in radians."""
import sympy as sp
from .transition_primitives import TransitionError


def check_sine_inputs(first, second, angle):
    first, second, angle = map(sp.sympify, (first, second, angle))
    if any(v.free_symbols or v.is_real is not True or v.is_finite is not True for v in (first, second, angle)):
        raise TransitionError('undetermined', 'Finite numeric sides and angle required')
    if any(v.is_positive is not True for v in (first, second, angle, sp.pi-angle)):
        raise TransitionError('inapplicable', 'Positive sides and interior angle required')
    return first, second, angle


def sine_area(first, second, angle):
    first, second, angle = check_sine_inputs(first, second, angle)
    return sp.simplify(first*second*sp.sin(angle)/2)
