from copy import deepcopy
from dataclasses import replace
from itertools import permutations
import pytest
import sympy as sp
from scripts.audit.coordinate_area_contract import audit
from src.state.transition_state import TransitionState
from src.state.focal_area_facts import FocalAreaQuery
from src.state.coordinate_area_facts import coordinate_area_owner
from src.theorems.bound_application import BoundApplicator,enumerate_actions
from src.solver.coordinate_area_operations import coordinate_area
from src.solver.transition_primitives import TransitionError

FACTS='A:Point;B:Point;C:Point;Coordinate(A)=(1,2);Coordinate(B)=(4,2);Coordinate(C)=(1,6)'
FOCAL='G:Ellipse;Expression(G)=(x^2/2+y^2=1);F1:Point;F2:Point;P:Point;Focus(G)={F1,F2};PointOnCurve(P,G);AngleOf(F1,P,F2)=pi/2;Coordinate(F1)=(-1,0);Coordinate(F2)=(1,0);Coordinate(P)=(0,1)'


def prepare(facts=FACTS,query='Area(TriangleOf(A,B,C))'):
    s=TransitionState.from_facts(facts,query)
    return s,enumerate_actions(s,58)[0]


@pytest.mark.parametrize('case',audit()['cases'])
def test_real(case):
    s,a=prepare(case['projected_facts'],case['probe']['query']);app=BoundApplicator();assert s.extract_answer() is None
    t=app.apply(s,a);assert t.status=='applied',t.diagnostic
    assert s.extract_answer()==sp.sympify(case['probe']['area'])
    before=deepcopy(s);assert app.apply(s,a).status=='no_op' and s==before


@pytest.mark.parametrize('points',list(permutations(('A','B','C'))))
def test_permutations(points):
    s,a=prepare(';'.join(reversed(FACTS.split(';'))),'Area(TriangleOf('+','.join(points)+'))')
    assert BoundApplicator().apply(s,a).status=='applied' and s.extract_answer()==6


@pytest.mark.parametrize('damage',['source','id','value','snapshot','output','output_source','extra'])
def test_stale_atomic(damage):
    s,a=prepare();app=BoundApplicator();assert app.apply(s,a).status=='applied';key=(coordinate_area_owner(a.points),'area')
    if damage=='source':s.provenance[s.coordinates['A'].fact_id]=()
    if damage=='id':s.coordinates['A']=replace(s.coordinates['A'],fact_id='other')
    if damage=='value':
        for p,c in list(s.coordinates.items()):s.coordinates[p]=replace(c,xy=(c.xy[0]+1,c.xy[1]))
    if damage=='snapshot':s.coordinate_area_snapshots.clear()
    if damage=='output':s.properties[key]=sp.Integer(99)
    if damage=='output_source':s.provenance[f'property:{key[0]}:area']=()
    if damage=='extra':a=replace(a,line='l')
    before=deepcopy(s)
    if damage!='extra':assert s.extract_answer() is None and s==before
    assert app.apply(s,a).status in ('inapplicable','conflict') and s==before


@pytest.mark.parametrize('points',[((0,0),(1,1),(2,2)),((1,1),(1,1),(2,3))])
def test_degenerate(points):
    with pytest.raises(TransitionError):coordinate_area(tuple(tuple(map(sp.Integer,p)) for p in points))


@pytest.mark.parametrize('value',[sp.oo,sp.I,sp.Symbol('u',real=True)])
def test_non_numeric(value):
    with pytest.raises(TransitionError):coordinate_area(((value,sp.S.Zero),(sp.S.One,sp.S.Zero),(sp.S.Zero,sp.S.One)))


def focal():
    s=TransitionState.from_facts(FOCAL,'Area(TriangleOf(F1,P,F2))');app=BoundApplicator()
    for mid,mode in [(3,'extract_parameters'),(11,'derive_c_sq')]:assert app.apply(s,enumerate_actions(s,mid,mode)[0]).status=='applied'
    return s


@pytest.mark.parametrize('order',[(30,58),(58,30)])
def test_both_orders(order):
    s=focal();app=BoundApplicator()
    for mid in order:
        t=app.apply(s,enumerate_actions(s,mid)[0]);assert t.status=='applied',t.diagnostic
    assert s.extract_answer()==1
    s.coordinates['P']=replace(s.coordinates['P'],xy=(sp.S.Zero,sp.Integer(2)))
    assert s.extract_answer() is None


@pytest.mark.parametrize('first,second',[(30,58),(58,30)])
def test_cross_conflict(first,second):
    s=focal();app=BoundApplicator();assert app.apply(s,enumerate_actions(s,first)[0]).status=='applied'
    key=next(k for k in s.properties if k[1]=='area');s.properties[key]=sp.Integer(99)
    if first==58:
        from src.state.coordinate_area_facts import area_snapshot
        s.coordinate_area_snapshots[key]=area_snapshot(s,s.query.points,sp.Integer(99))
    before=deepcopy(s);t=app.apply(s,enumerate_actions(s,second)[0]);assert t.status=='conflict' and s==before


def test_ambiguity_and_read_conflict():
    s=focal();app=BoundApplicator()
    for mid in (30,58):assert app.apply(s,enumerate_actions(s,mid)[0]).status=='applied'
    focal_key=next(k for k in s.properties if k[0].startswith('area:') and k[1]=='area');s.properties[focal_key]=sp.Integer(2)
    assert s.extract_answer() is None
    s.properties[focal_key]=sp.S.One
    pair=s.focus_pairs['G'];s.focus_pairs['H']=replace(pair,curve='H')
    inc=next(iter(s.incidences.values()));s.incidences['other']=replace(inc,fact_id='other',curve='H')
    before=deepcopy(s);assert s.extract_answer() is None
    assert app.apply(s,enumerate_actions(s,58)[0]).status=='inapplicable' and s==before


def test_lengths_and_isolation():
    s,a=prepare(FACTS+';D:Point;Coordinate(D)=(3,8)');app=BoundApplicator()
    before=deepcopy(s);assert app.apply(s,replace(a,model_id=53,mode='derive_point_distance')).status=='inapplicable' and s==before
    assert app.apply(s,a).status=='applied'
    s.query=FocalAreaQuery(('A','B','D'));assert s.extract_answer() is None
    assert app.apply(s,enumerate_actions(s,58)[0]).status=='applied' and s.extract_answer()==9
    with pytest.raises(ValueError):TransitionState.from_facts(FACTS,'Area(TriangleOf(A,A,B))')
