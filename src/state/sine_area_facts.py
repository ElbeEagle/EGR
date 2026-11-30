"""Included-angle role binding, coordinate checks and read-only area evidence."""
from dataclasses import dataclass
import sympy as sp
from src.solver.transition_primitives import TransitionError


def sine_area_key(points, vertex):
    return ('sine_area:'+':'.join(sorted(points))+':vertex:'+vertex, 'area')


@dataclass(frozen=True)
class SineAreaSnapshot:
    points: tuple[str, ...]
    vertex: str
    side_keys: tuple[tuple[str, str], ...]
    angle_key: tuple[str, tuple[str, str]]
    digest: str
    value: sp.Expr


def sine_inputs(state, points, vertex):
    """Compatibility entry for RM57; shared checks do not calculate area."""
    from .side_angle_facts import given_side_angle_inputs
    return given_side_angle_inputs(state, points, vertex)


def sine_snapshot(state,action,value):
    *_,sides,angle,reads,digest=sine_inputs(state,action.points,action.point)
    return SineAreaSnapshot(action.points,action.point,sides,angle,digest,value)


def sine_area_keys(state, points):
    keys={sine_area_key(points,p) for p in points}
    return sorted(keys & (state.properties.keys() | state.sine_area_snapshots.keys()))


def read_sine_area(state,key):
    evidence=state.sine_area_snapshots.get(key);value=state.properties.get(key)
    if evidence is None or value is None or key!=sine_area_key(evidence.points,evidence.vertex):return None
    try:
        *_,sides,angle,reads,digest=sine_inputs(state,evidence.points,evidence.vertex)
        if (evidence.side_keys!=sides or evidence.angle_key!=angle
                or evidence.digest!=digest or evidence.value!=value):return None
        sources=state.provenance.get(f'property:{key[0]}:{key[1]}',())
        if any(r not in sources for r in reads):return None
    except TransitionError:
        return None
    return value
