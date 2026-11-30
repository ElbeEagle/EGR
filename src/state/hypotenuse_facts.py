"""Segment-pair targets and dependency evidence for RM49 results."""
from dataclasses import dataclass
import hashlib
import sympy as sp
from src.solver.transition_primitives import TransitionError
from .side_angle_facts import given_side_angle_inputs


@dataclass(frozen=True)
class SegmentPairLengthQuery:
    points: tuple[str, str]

    def __post_init__(self):
        if len(self.points)!=2 or len(set(self.points))!=2:
            raise ValueError('Segment requires two distinct points')
        object.__setattr__(self,'points',tuple(sorted(self.points)))


def hypotenuse_owner(target, vertex):
    return 'hypotenuse:'+':'.join(target)+':vertex:'+vertex


@dataclass(frozen=True)
class HypotenuseSnapshot:
    points: tuple[str, ...]
    vertex: str
    target: tuple[str, str]
    side_keys: tuple[tuple[str, str], ...]
    angle_key: tuple
    digest: str
    square: sp.Expr
    value: sp.Expr


def hypotenuse_inputs(state, points, vertex):
    first,second,angle,sides,angle_key,reads,digest=given_side_angle_inputs(state,points,vertex)
    if sp.simplify(angle-sp.pi/2)!=0:
        raise TransitionError('inapplicable','Exact right angle required')
    target=tuple(p for p in points if p!=vertex)
    third=state.given_lengths.get(target)
    reads=list(reads)
    if third is not None:
        if third.points!=target or not third.sources or third.value.is_positive is not True:
            raise TransitionError('inapplicable','Invalid given target length')
        if any(not all(f'entity:{p}' in state.provenance.get(src,()) for p in target) for src in third.sources):
            raise TransitionError('inapplicable','Target length source missing')
        reads.extend(third.sources)
    reads=tuple(dict.fromkeys(reads))
    payload=(digest,third,tuple((r,state.provenance.get(r)) for r in reads))
    return first,second,target,sides,angle_key,reads,hashlib.sha256(repr(payload).encode()).hexdigest()


def hypotenuse_snapshot(state, action, square, value):
    _,_,target,sides,angle,_,digest=hypotenuse_inputs(state,action.points,action.point)
    return HypotenuseSnapshot(action.points,action.point,target,sides,angle,digest,square,value)


def hypotenuse_owners(state, target):
    prefix='hypotenuse:'+':'.join(target)+':vertex:'
    return sorted({owner for owner,name in state.properties if owner.startswith(prefix)} |
                  {owner for owner in state.hypotenuse_snapshots if owner.startswith(prefix)})


def read_hypotenuse_record(state, owner):
    e=state.hypotenuse_snapshots.get(owner)
    value=state.properties.get((owner,'length'));square=state.properties.get((owner,'length_sq'))
    if e is None or value is None or square is None:return None
    try:
        _,_,target,sides,angle,reads,digest=hypotenuse_inputs(state,e.points,e.vertex)
        if (owner!=hypotenuse_owner(target,e.vertex) or e.target!=target or e.side_keys!=sides
                or e.angle_key!=angle or e.digest!=digest or e.value!=value or e.square!=square):return None
        for name in ('length','length_sq'):
            sources=state.provenance.get(f'property:{owner}:{name}',())
            if any(r not in sources for r in reads):return None
    except TransitionError:
        return None
    return value


def read_segment_pair_length(state, query):
    owners=hypotenuse_owners(state,query.points)
    values=[read_hypotenuse_record(state,o) for o in owners]
    if not values or any(v is None for v in values):return None
    if any(sp.simplify(v-values[0])!=0 for v in values):return None
    return values[0]


def verify_hypotenuse_agreement(state, target, value):
    for owner in hypotenuse_owners(state,target):
        old=read_hypotenuse_record(state,owner)
        if old is None:
            raise TransitionError('inapplicable','Hypotenuse evidence missing or stale')
        if sp.simplify(old-value)!=0:
            raise TransitionError('conflict','Conflicting hypotenuse results')
