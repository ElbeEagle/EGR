"""Base-role identities and read-only evidence for committed metric areas."""
from dataclasses import dataclass
from itertools import combinations
import hashlib
import sympy as sp
from src.solver.transition_primitives import TransitionError
from .point_pair_distance import PointPairDistanceQuery, read_pair_distance
from .named_distance_evidence import read_named_distance


def base_area_key(points, base):
    return ('base_height_area:'+':'.join(sorted(points))+':base:'+':'.join(sorted(base)), 'area')


@dataclass(frozen=True)
class BaseHeightAreaSnapshot:
    points: tuple[str, ...]
    base_points: tuple[str, str]
    apex: str
    line: str
    line_equation_id: str
    digest: str
    value: sp.Expr


def base_inputs(state, points, base, apex, line, equation_id):
    if (points is None or base is None or len(points)!=3 or len(set(points))!=3
            or tuple(sorted(points))!=points or len(base)!=2 or tuple(sorted(base))!=base
            or len(set(base))!=2 or set(base)|{apex}!=set(points) or apex in base):
        raise TransitionError('inapplicable', 'Canonical triangle and base roles required')
    identity=state.named_lines.get(line);fact=state.equations.get(equation_id)
    if identity is None or identity.endpoints!=base or fact is None:
        raise TransitionError('inapplicable', 'Matching base line required')
    bkey=(PointPairDistanceQuery(base).owner,'distance')
    hkey=(line,f'point_line_distance:{apex}:{equation_id}')
    b=read_pair_distance(state,PointPairDistanceQuery(base))
    h=read_named_distance(state,apex,line,fact)
    if b is None or h is None:
        raise TransitionError('inapplicable', 'Fresh committed base and height required')
    if any(v.free_symbols or v.is_real is not True or v.is_finite is not True or v.is_positive is not True for v in (b,h)):
        raise TransitionError('inapplicable', 'Positive finite base and height required')
    reads=tuple(f'property:{k[0]}:{k[1]}' for k in (bkey,hkey))+(equation_id,f'identity:{line}')
    payload=(points,base,apex,line,repr(fact),b,h,state.point_pair_snapshots[bkey],
             state.distance_snapshots[hkey],tuple((r,state.provenance.get(r)) for r in reads))
    return b,h,reads,hashlib.sha256(repr(payload).encode()).hexdigest()


def base_snapshot(state, action, value):
    _,_,_,digest=base_inputs(state,action.points,action.base_points,action.point,action.line,action.line_equation_id)
    return BaseHeightAreaSnapshot(action.points,action.base_points,action.point,action.line,action.line_equation_id,digest,value)


def base_area_keys(state, points):
    keys={base_area_key(points,b) for b in combinations(sorted(points),2)}
    return sorted(keys & (state.properties.keys() | state.base_height_area_snapshots.keys()))


def read_base_area(state, key):
    e=state.base_height_area_snapshots.get(key);value=state.properties.get(key)
    if e is None or value is None or key!=base_area_key(e.points,e.base_points):return None
    try:
        _,_,reads,digest=base_inputs(state,e.points,e.base_points,e.apex,e.line,e.line_equation_id)
        if e.digest!=digest or e.value!=value:return None
        sources=state.provenance.get(f'property:{key[0]}:{key[1]}',())
        if any(r not in sources for r in reads):return None
    except TransitionError:
        return None
    return value
