"""Finite nondegenerate three-point determinant area; no state mutation."""
import sympy as sp
from .transition_primitives import TransitionError


def coordinate_area(coordinates):
    if len(coordinates) != 3 or any(len(p) != 2 for p in coordinates):
        raise TransitionError('inapplicable', 'Three planar coordinates required')
    if any(v.free_symbols or v.is_real is not True or v.is_finite is not True for p in coordinates for v in p):
        raise TransitionError('undetermined', 'Finite real coordinates required')
    a,b,c=coordinates
    determinant=sp.simplify((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))
    if determinant.is_zero is not False:
        raise TransitionError('inapplicable', 'Noncollinear points required')
    return sp.Abs(determinant)/2, determinant
