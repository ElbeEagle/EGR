"""Included-angle role binding, coordinate checks and read-only area evidence."""
from dataclasses import dataclass
import hashlib
import sympy as sp
from src.solver.transition_primitives import TransitionError
from src.solver.sine_area_operations import check_sine_inputs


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
    if (points is None or len(points)!=3 or len(set(points))!=3
            or tuple(sorted(points))!=points or vertex not in points
            or any(state.entities.get(p)!='Point' for p in points)):
        raise TransitionError('inapplicable', 'Canonical triangle and angle vertex required')
    ends=tuple(p for p in points if p!=vertex)
    angle_key=(vertex,ends)
    angle=state.angle_facts.get(angle_key)
    side_keys=tuple(tuple(sorted((vertex,p))) for p in ends)
    sides=tuple(state.given_lengths.get(k) for k in side_keys)
    if angle is None or not angle.sources or angle.vertex!=vertex or angle.endpoints!=ends:
        raise TransitionError('inapplicable', 'Matching sourced angle required')
    reads=[f'entity:{p}' for p in points]
    for key, side in zip(side_keys,sides):
        if side is None or side.points!=key or not side.sources:
            raise TransitionError('inapplicable', 'Matching given sides required')
        if any(not all(f'entity:{p}' in state.provenance.get(src,()) for p in key) for src in side.sources):
            raise TransitionError('inapplicable', 'Given side source missing')
        reads.extend(side.sources)
    reads.extend(angle.sources)
    first,second,theta=check_sine_inputs(sides[0].value,sides[1].value,angle.value)
    coords={p:state.coordinates[p] for p in points if p in state.coordinates}
    for p,c in coords.items():
        if c.point!=p or not state.provenance.get(c.fact_id):
            raise TransitionError('inapplicable', 'Coordinate identity/source missing')
        if any(v.free_symbols or v.is_real is not True or v.is_finite is not True for v in c.xy):
            raise TransitionError('undetermined', 'Numeric coordinates required for consistency')
        reads.append(c.fact_id)
    for key,side in zip(side_keys,sides):
        if all(p in coords for p in key):
            delta=tuple(a-b for a,b in zip(coords[key[0]].xy,coords[key[1]].xy))
            residual=sp.simplify(sum(v*v for v in delta)-side.value**2)
            if residual.is_zero is not True:
                raise TransitionError('conflict' if residual.is_zero is False else 'undetermined',
                                      'Given length disagrees with coordinates or cannot be verified')
    if len(coords)==3:
        vectors=[tuple(a-b for a,b in zip(coords[p].xy,coords[vertex].xy)) for p in ends]
        dot=sum(a*b for a,b in zip(*vectors))
        residual=sp.simplify(dot-first*second*sp.cos(theta))
        if residual.is_zero is not True:
            raise TransitionError('conflict' if residual.is_zero is False else 'undetermined',
                                  'Included angle disagrees with coordinates or cannot be verified')
    reads=tuple(dict.fromkeys(reads))
    payload=(points,vertex,side_keys,sides,angle,tuple((p,repr(coords.get(p))) for p in points),
             tuple((r,state.provenance.get(r)) for r in reads))
    digest=hashlib.sha256(repr(payload).encode()).hexdigest()
    return first,second,theta,side_keys,angle_key,reads,digest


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
