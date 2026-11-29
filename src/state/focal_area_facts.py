"""Vertex-preserving angle identities and read-only focal-area queries."""
from dataclasses import dataclass
import re
import sympy as sp
from src.solver.transition_primitives import parse_expression

@dataclass(frozen=True)
class AngleFact:
    vertex: str
    endpoints: tuple[str,str]
    value: sp.Expr
    sources: tuple[str,...]

@dataclass(frozen=True)
class FocalAreaQuery:
    """Three-vertex area target; historical name retained for compatibility."""
    points: tuple[str,str,str]

def area_owner(pair,point):
    return 'area:'+':'.join((pair.curve,*pair.points,point))

def collect_angles(state,parts):
    consumed=set()
    for i,text in enumerate(parts):
        m=re.fullmatch(r'AngleOf\(\s*(\w+)\s*,\s*(\w+)\s*,\s*(\w+)\s*\)\s*=\s*(.+)',text)
        if not m:continue
        left,vertex,right,expr=m.groups();ends=tuple(sorted((left,right)))
        if len({left,vertex,right})!=3 or any(state.entities.get(p)!='Point' for p in (left,vertex,right)):
            raise ValueError('Angle requires three distinct declared points')
        value=parse_expression(expr,{**state.symbols,"pi":sp.pi})[0]
        if value.free_symbols or value.is_real is not True or value.is_finite is not True:
            raise ValueError('Only finite numeric radians supported')
        key=(vertex,ends);old=state.angle_facts.get(key)
        if old and sp.simplify(old.value-value)!=0:raise ValueError('Conflicting angle values')
        state.angle_facts[key]=AngleFact(vertex,ends,value,(*(old.sources if old else ()),f'f{i}'));consumed.add(i)
    return consumed

def focal_area_owners(state,points):
    owners=[]
    for pair in state.focus_pairs.values():
        rest=set(points)-set(pair.points)
        if set(pair.points)<=set(points) and len(rest)==1:
            point=next(iter(rest))
            if any(i.point==point and i.curve==pair.curve for i in state.incidences.values()):owners.append(area_owner(pair,point))
    return owners


def read_area(state,query):
    from .coordinate_area_facts import coordinate_area_owner, read_coordinate_area
    owners=focal_area_owners(state,query.points)
    if len(owners)>1:return None
    focal=state.properties.get((owners[0],'area')) if owners else None
    from .base_height_area_facts import base_area_keys, read_base_area
    base_values=[read_base_area(state,k) for k in base_area_keys(state,query.points)]
    if any(v is None for v in base_values):return None
    if base_values:
        if any(sp.simplify(v-base_values[0])!=0 for v in base_values):return None
        if focal is not None and sp.simplify(focal-base_values[0])!=0:return None
        focal=base_values[0]
    from .sine_area_facts import sine_area_keys, read_sine_area
    sine_values=[read_sine_area(state,k) for k in sine_area_keys(state,query.points)]
    if any(v is None for v in sine_values):return None
    if sine_values:
        if any(sp.simplify(v-sine_values[0])!=0 for v in sine_values):return None
        if focal is not None and sp.simplify(focal-sine_values[0])!=0:return None
        focal=sine_values[0]
    key=(coordinate_area_owner(query.points),'area')
    if key in state.properties or key in state.coordinate_area_snapshots:
        coordinate=read_coordinate_area(state,query.points)
        if coordinate is None:return None
        if focal is not None and sp.simplify(focal-coordinate)!=0:return None
        return coordinate
    return focal
