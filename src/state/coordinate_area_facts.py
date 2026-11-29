"""Three-coordinate area evidence and cross-path consistency."""
from dataclasses import dataclass
import hashlib
import sympy as sp
from src.solver.transition_primitives import TransitionError


def coordinate_area_owner(points):
    return 'coordinate_area:' + ':'.join(sorted(points))


@dataclass(frozen=True)
class CoordinateAreaSnapshot:
    points: tuple[str, ...]
    coordinate_ids: tuple[str, ...]
    digest: str
    value: sp.Expr


def area_inputs(state, points):
    if len(points) != 3 or len(set(points)) != 3 or tuple(sorted(points)) != points:
        raise TransitionError('inapplicable', 'Canonical three-point tuple required')
    coordinates=[];reads=[]
    for point in points:
        c=state.coordinates.get(point)
        if state.entities.get(point)!='Point' or c is None or c.point!=point:
            raise TransitionError('inapplicable', 'Declared point coordinates required')
        if not state.provenance.get(c.fact_id):
            raise TransitionError('inapplicable', 'Coordinate source required')
        if any(v.free_symbols or v.is_real is not True or v.is_finite is not True for v in c.xy):
            raise TransitionError('undetermined', 'Finite numeric coordinates required')
        coordinates.append(c);reads.extend((f'entity:{point}',c.fact_id))
    payload=(points,tuple(map(repr,coordinates)),tuple((k,state.provenance.get(k)) for k in reads))
    digest=hashlib.sha256(repr(payload).encode()).hexdigest()
    return tuple(coordinates),tuple(dict.fromkeys(reads)),digest


def area_snapshot(state, points, value):
    coords,_,digest=area_inputs(state,points)
    return CoordinateAreaSnapshot(points,tuple(c.fact_id for c in coords),digest,value)


def read_coordinate_area(state, points):
    key=(coordinate_area_owner(points),'area');value=state.properties.get(key);evidence=state.coordinate_area_snapshots.get(key)
    if value is None or evidence is None:return None
    try:
        _,reads,_=area_inputs(state,points)
        if evidence!=area_snapshot(state,points,value):return None
        sources=state.provenance.get(f'property:{key[0]}:{key[1]}',())
        if any(k not in sources for k in reads):return None
    except TransitionError:
        return None
    return value


def verify_area_agreement(state, points, value):
    from .focal_area_facts import focal_area_owners
    from .base_height_area_facts import base_area_keys, read_base_area
    for base_key in base_area_keys(state, points):
        existing = read_base_area(state, base_key)
        if existing is None:
            raise TransitionError('inapplicable', 'Base-height evidence missing or stale')
        if sp.simplify(existing-value) != 0:
            raise TransitionError('conflict', 'Base-height area disagrees')
    from .sine_area_facts import sine_area_keys, read_sine_area
    for sine_key in sine_area_keys(state, points):
        existing = read_sine_area(state, sine_key)
        if existing is None:
            raise TransitionError('inapplicable', 'Sine area evidence missing or stale')
        if sp.simplify(existing-value) != 0:
            raise TransitionError('conflict', 'Sine area disagrees')
    owners = focal_area_owners(state, points)
    if len(owners) > 1:
        raise TransitionError('inapplicable', 'Ambiguous focal area roles')
    key = (coordinate_area_owner(points), 'area')
    if key in state.properties or key in state.coordinate_area_snapshots:
        existing = read_coordinate_area(state, points)
        if existing is None:
            raise TransitionError('inapplicable', 'Coordinate area evidence missing or stale')
        if sp.simplify(existing-value) != 0:
            raise TransitionError('conflict', 'Coordinate area disagrees')
    for owner in owners:
        existing = state.properties.get((owner, 'area'))
        if existing is not None and sp.simplify(existing-value) != 0:
            raise TransitionError('conflict', 'Focal area disagrees')
