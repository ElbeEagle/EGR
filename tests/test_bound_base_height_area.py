from copy import deepcopy
from dataclasses import replace
from itertools import permutations
import pytest
import sympy as sp
from src.state.transition_state import TransitionState
from src.state.point_pair_distance import PointPairDistanceQuery
from src.state.focal_area_facts import FocalAreaQuery
from src.theorems.bound_application import BoundApplicator, enumerate_actions
from src.state.base_height_area_facts import base_area_key
from src.solver.base_height_operations import base_height_area
from src.solver.transition_primitives import TransitionError
from scripts.audit.base_height_area_contract import audit

FACTS='A:Point;B:Point;C:Point;Coordinate(A)=(1,2);Coordinate(B)=(4,2);Coordinate(C)=(1,6)'


def dependencies(facts=FACTS, names=('C','A','B')):
    apex,a,b=names
    s=TransitionState.from_facts(facts,f'Distance({apex},LineOf({a},{b}))')
    app=BoundApplicator();q=s.query
    for mid in (73,53,52):
        s.query=PointPairDistanceQuery((a,b)) if mid==53 else q
        actions=enumerate_actions(s,mid)
        action=next(a for a in actions if a.point==apex and a.line==q.line) if mid==52 else actions[0]
        t=app.apply(s,action);assert t.status=='applied',t.diagnostic
    s.query=FocalAreaQuery(tuple(sorted(names)))
    return s,enumerate_actions(s,56)[0]


@pytest.mark.parametrize('case',audit()['cases'])
def test_real(case):
    names=(case['probe']['apex'],*case['probe']['base_points'])
    s,a=dependencies(case['projected_facts'],names);app=BoundApplicator()
    assert s.extract_answer() is None
    t=app.apply(s,a);assert t.status=='applied',t.diagnostic
    assert s.extract_answer()==sp.sympify(case['probe']['independent_area'])
    before=deepcopy(s);assert app.apply(s,a).status=='no_op' and s==before


@pytest.mark.parametrize('names',list(permutations(('A','B','C'))))
def test_roles(names):
    s,a=dependencies(';'.join(reversed(FACTS.split(';'))),names)
    assert BoundApplicator().apply(s,a).status=='applied'
    assert s.extract_answer()==6


@pytest.mark.parametrize('damage',['coordinate','line','base_source','height_source','base_evidence','height_evidence','output_evidence','output_source','output_value'])
def test_stale(damage):
    s,a=dependencies();app=BoundApplicator();assert app.apply(s,a).status=='applied'
    key=base_area_key(a.points,a.base_points)
    if damage=='coordinate':s.coordinates['A']=replace(s.coordinates['A'],xy=(sp.Integer(2),sp.Integer(2)))
    if damage=='line':s.equations[a.line_equation_id]=replace(s.equations[a.line_equation_id],source='old')
    if damage=='base_source':s.provenance['property:point_pair:A:B:distance']=()
    if damage=='height_source':s.provenance[f'property:{a.line}:point_line_distance:C:{a.line_equation_id}']=()
    if damage=='base_evidence':s.point_pair_snapshots.clear()
    if damage=='height_evidence':s.distance_snapshots.clear()
    if damage=='output_evidence':s.base_height_area_snapshots.clear()
    if damage=='output_source':s.provenance[f'property:{key[0]}:area']=()
    if damage=='output_value':s.properties[key]=sp.Integer(8)
    before=deepcopy(s);assert s.extract_answer() is None and s==before
    assert app.apply(s,a).status in ('inapplicable','conflict') and s==before


@pytest.mark.parametrize('change',[{'point':'A'},{'base_points':('A','C')},{'line':'other'},{'dependency_snapshot':'old'},{'coordinate_ids':('x','y')},{'points':('A','B','Z')}])
def test_wrong_binding(change):
    s,a=dependencies();before=deepcopy(s)
    assert BoundApplicator().apply(s,replace(a,**change)).status=='inapplicable' and s==before


@pytest.mark.parametrize('first',[56,58])
def test_coordinate_cross_path(first):
    s,a=dependencies();app=BoundApplicator()
    for mid in (first,58 if first==56 else 56):
        assert app.apply(s,enumerate_actions(s,mid)[0]).status=='applied'
    assert s.extract_answer()==6
    s.base_height_area_snapshots.clear()
    assert s.extract_answer() is None
    before=deepcopy(s);assert app.apply(s,enumerate_actions(s,58)[0]).status=='inapplicable' and s==before


@pytest.mark.parametrize('value',[0,-1,sp.oo,sp.I,sp.Symbol('x')])
def test_invalid_metric(value):
    with pytest.raises(TransitionError):base_height_area(value,3)


def test_missing_dependencies_no_mutation():
    s=TransitionState.from_facts(FACTS,'Area(TriangleOf(A,B,C))');before=deepcopy(s)
    assert enumerate_actions(s,56)==[] and s==before


@pytest.mark.parametrize('damage',['missing_evidence','extra_property','wrong_value','extra_equation','missing_reads'])
def test_strict_commit(damage):
    s,a=dependencies();app=BoundApplicator();model=app.library.get_model(56);original=model.propose_bound
    def forged(state,action):
        p=original(state,action)
        if damage=='missing_evidence':p.base_height_area_snapshots.clear()
        if damage=='extra_property':p.properties[('other','area')]=sp.Integer(6)
        if damage=='wrong_value':p.properties[next(iter(p.properties))]=sp.Integer(99)
        if damage=='extra_equation':p.equations['extra']=s.equations[a.line_equation_id]
        if damage=='missing_reads':p.read_facts=()
        return p
    model.propose_bound=forged;before=deepcopy(s)
    assert app.apply(s,a).status=='inapplicable' and s==before


def test_metric_republication_invalidates_area():
    s,a=dependencies();app=BoundApplicator();assert app.apply(s,a).status=='applied'
    # Same metric value with new provenance is a different dependency publication.
    source='property:point_pair:A:B:distance'
    s.provenance[source]+= ('action:999',)
    assert s.extract_answer() is None
    fresh=enumerate_actions(s,56)[0];before=deepcopy(s)
    assert fresh.dependency_snapshot!=a.dependency_snapshot
    assert app.apply(s,fresh).status=='inapplicable' and s==before


def test_second_base_in_same_state():
    s,a=dependencies();app=BoundApplicator();assert app.apply(s,a).status=='applied'
    other,b=dependencies(names=('A','B','C'))
    # Merge independently committed prerequisite facts for another base, not its area.
    for field in ('entities','named_lines','equations','properties','point_pair_snapshots','distance_snapshots','provenance'):
        getattr(s,field).update(getattr(other,field))
    actions=enumerate_actions(s,56);assert len(actions)==2
    second=next(x for x in actions if x.base_points==('B','C'))
    t=app.apply(s,second);assert t.status=='applied',t.diagnostic
    assert len(s.base_height_area_snapshots)==2 and s.extract_answer()==6


@pytest.mark.parametrize('first',[30,56])
def test_focal_cross_path(first):
    FOCAL='G:Ellipse;Expression(G)=(x^2/2+y^2=1);F1:Point;F2:Point;P:Point;Focus(G)={F1,F2};PointOnCurve(P,G);AngleOf(F1,P,F2)=pi/2;Coordinate(F1)=(-1,0);Coordinate(F2)=(1,0);Coordinate(P)=(0,1)'
    s,a=dependencies(FOCAL,('P','F1','F2'));app=BoundApplicator()
    for mid,mode in [(3,'extract_parameters'),(11,'derive_c_sq')]:
        assert app.apply(s,enumerate_actions(s,mid,mode)[0]).status=='applied'
    # Curve parameter extraction may change scalar state: rebuild the diagnostic metrics.
    for mid in (first,56 if first==30 else 30):
        actions=enumerate_actions(s,mid)
        assert actions
        t=app.apply(s,actions[0]);assert t.status=='applied',t.diagnostic
    assert s.extract_answer()==1


def test_zero_height_no_candidate():
    facts=FACTS.replace('Coordinate(C)=(1,6)','Coordinate(C)=(2,2)')
    s=TransitionState.from_facts(facts,'Distance(C,LineOf(A,B))');q=s.query;app=BoundApplicator()
    for mid in (73,53,52):
        s.query=PointPairDistanceQuery(('A','B')) if mid==53 else q
        actions=enumerate_actions(s,mid)
        a=next(a for a in actions if a.point=='C') if mid==52 else actions[0]
        assert app.apply(s,a).status=='applied'
    s.query=FocalAreaQuery(('A','B','C'))
    assert enumerate_actions(s,56)==[] and s.extract_answer() is None


@pytest.mark.parametrize('first,second',[(56,58),(58,56),(56,30),(30,56)])
def test_cross_path_conflict_rollback(first,second):
    facts='G:Ellipse;Expression(G)=(x^2/2+y^2=1);F1:Point;F2:Point;P:Point;Focus(G)={F1,F2};PointOnCurve(P,G);AngleOf(F1,P,F2)=pi/2;Coordinate(F1)=(-1,0);Coordinate(F2)=(1,0);Coordinate(P)=(0,1)'
    s,a=dependencies(facts,('P','F1','F2'));app=BoundApplicator()
    for mid,mode in [(3,'extract_parameters'),(11,'derive_c_sq')]:
        assert app.apply(s,enumerate_actions(s,mid,mode)[0]).status=='applied'
    assert app.apply(s,enumerate_actions(s,first)[0]).status=='applied'
    key=next(k for k in s.properties if k[1]=='area');s.properties[key]=sp.Integer(9)
    snapshots=s.base_height_area_snapshots if first==56 else s.coordinate_area_snapshots
    if key in snapshots:snapshots[key]=replace(snapshots[key],value=sp.Integer(9))
    before=deepcopy(s)
    assert app.apply(s,enumerate_actions(s,second)[0]).status=='conflict' and s==before
