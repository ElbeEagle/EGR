from copy import deepcopy
from dataclasses import replace
import pytest
import sympy as sp
from src.state.transition_state import TransitionState
from src.state.sine_area_facts import sine_area_key
from src.theorems.bound_application import BoundApplicator, enumerate_actions
from src.solver.sine_area_operations import sine_area
from src.solver.transition_primitives import TransitionError
from scripts.audit.sine_area_contract import audit

FACTS='A:Point;B:Point;F:Point;Abs(LineSegmentOf(A,F))=6;Abs(LineSegmentOf(B,F))=8;AngleOf(A,F,B)=pi/2'
QUERY='Area(TriangleOf(A,F,B))'


def prepare(facts=FACTS):
    s=TransitionState.from_facts(facts,QUERY)
    return s,enumerate_actions(s,57)[0]


def test_real_projection():
    r=audit();s,a=prepare(r['projected_facts']);app=BoundApplicator()
    assert s.extract_answer() is None and not s.coordinates and not s.point_pair_snapshots
    t=app.apply(s,a);assert t.status=='applied',t.diagnostic
    assert s.extract_answer()==24
    before=deepcopy(s);assert app.apply(s,a).status=='no_op' and s==before


@pytest.mark.parametrize('angle,value',[('pi/6',12),('pi/2',24),('2*pi/3',12*sp.sqrt(3))])
def test_angles(angle,value):
    s,a=prepare(FACTS.replace('pi/2',angle));assert BoundApplicator().apply(s,a).status=='applied'
    assert s.extract_answer()==value


@pytest.mark.parametrize('literal',['0','-1','1/0','sqrt(2)','x','6+1','6abc','1.5'])
def test_reject_length(literal):
    with pytest.raises(ValueError):TransitionState.from_facts(FACTS.replace('=6;',f'={literal};'),QUERY)


def test_rational_and_reorder():
    facts=FACTS.replace('=6;','=12/2;')+';Abs(LineSegmentOf(F,A))=6;AngleOf(B,F,A)=pi/2'
    s,a=prepare(';'.join(reversed(facts.split(';'))))
    assert len(s.given_lengths[('A','F')].sources)==2
    assert BoundApplicator().apply(s,a).status=='applied' and s.extract_answer()==24


@pytest.mark.parametrize('extra',['Abs(LineSegmentOf(F,A))=7','Abs(LineSegmentOf(A,A))=6','Abs(LineSegmentOf(A,Z))=6'])
def test_given_conflict(extra):
    with pytest.raises(ValueError):TransitionState.from_facts(FACTS+';'+extra,QUERY)


@pytest.mark.parametrize('angle',['0','pi','7*pi/6','-pi/2'])
def test_invalid_angle(angle):
    s=TransitionState.from_facts(FACTS.replace('pi/2',angle),QUERY)
    assert enumerate_actions(s,57)==[] and s.extract_answer() is None


@pytest.mark.parametrize('damage',['side','angle','side_source','angle_source','value','evidence','output_source','new_coordinate','coordinate_source'])
def test_stale_atomic(damage):
    s,a=prepare();app=BoundApplicator();assert app.apply(s,a).status=='applied';key=sine_area_key(a.points,a.point)
    if damage=='side':s.given_lengths.pop(('A','F'))
    if damage=='angle':s.angle_facts[('F',('A','B'))]=replace(s.angle_facts[('F',('A','B'))],value=sp.pi/3)
    if damage=='side_source':s.provenance[s.given_lengths[('A','F')].sources[0]]=()
    if damage=='angle_source':s.angle_facts[('F',('A','B'))]=replace(s.angle_facts[('F',('A','B'))],sources=())
    if damage=='value':s.properties[key]=sp.Integer(99)
    if damage=='evidence':s.sine_area_snapshots.clear()
    if damage=='output_source':s.provenance[f'property:{key[0]}:area']=()
    if damage in ('new_coordinate','coordinate_source'):
        other=TransitionState.from_facts(FACTS+';Coordinate(A)=(6,0)',QUERY)
        s.coordinates.update(other.coordinates)
        if damage=='new_coordinate':s.provenance.update({other.coordinates['A'].fact_id:('entity:A',)})
    before=deepcopy(s);assert s.extract_answer() is None and s==before
    assert app.apply(s,a).status in ('inapplicable','conflict') and s==before


@pytest.mark.parametrize('change',[{'point':'A'},{'points':('A','B','Z')},{'dependency_snapshot':'old'},{'line':'l'},{'base_points':('A','B')}])
def test_bad_action(change):
    s,a=prepare();before=deepcopy(s)
    assert BoundApplicator().apply(s,replace(a,**change)).status=='inapplicable' and s==before


@pytest.mark.parametrize('damage',['missing','extra','value','reads'])
def test_strict_payload(damage):
    s,a=prepare();app=BoundApplicator();model=app.library.get_model(57);original=model.propose_bound
    def forged(state,action):
        p=original(state,action)
        if damage=='missing':p.sine_area_snapshots.clear()
        if damage=='extra':p.properties[('extra','area')]=sp.Integer(24)
        if damage=='value':p.properties[next(iter(p.properties))]=sp.Integer(99)
        if damage=='reads':p.read_facts=()
        return p
    model.propose_bound=forged;before=deepcopy(s)
    assert app.apply(s,a).status=='inapplicable' and s==before


def test_supplementary_angle_coordinate_conflict():
    # Both angles have the same sine; length consistency alone cannot distinguish them.
    # Typed diagnostic coordinates do not extend the input parser.
    s,a=prepare(FACTS.replace('pi/2','pi/3'))
    from src.state.transition_state import PointCoordinates
    for p,xy in {'F':(0,0),'A':(6,0),'B':(-4,4*sp.sqrt(3))}.items():
        s.coordinates[p]=PointCoordinates('diag:'+p,p,tuple(map(sp.sympify,xy)), 'diagnostic')
        s.provenance['diag:'+p]=('entity:'+p,)
    before=deepcopy(s)
    assert enumerate_actions(s,57)==[]
    assert BoundApplicator().apply(s,a).status=='conflict' and s==before


@pytest.mark.parametrize('first',[57,58])
def test_coordinate_path(first):
    s,a=prepare(FACTS+';Coordinate(F)=(0,0);Coordinate(A)=(6,0);Coordinate(B)=(0,8)');app=BoundApplicator()
    for mid in (first,58 if first==57 else 57):
        t=app.apply(s,enumerate_actions(s,mid)[0]);assert t.status=='applied',t.diagnostic
    assert s.extract_answer()==24
    s.sine_area_snapshots.clear();assert s.extract_answer() is None
    before=deepcopy(s);assert app.apply(s,enumerate_actions(s,58)[0]).status=='inapplicable' and s==before


@pytest.mark.parametrize('first',[30,57])
def test_focal_path(first):
    facts='G:Ellipse;Expression(G)=(x^2/4+y^2=1);F1:Point;F2:Point;P:Point;Focus(G)={F1,F2};PointOnCurve(P,G);AngleOf(F1,P,F2)=2*pi/3;Abs(LineSegmentOf(P,F1))=2;Abs(LineSegmentOf(P,F2))=2'
    s=TransitionState.from_facts(facts,'Area(TriangleOf(P,F1,F2))');app=BoundApplicator()
    for mid,mode in ((3,'extract_parameters'),(11,'derive_c_sq')):
        assert app.apply(s,enumerate_actions(s,mid,mode)[0]).status=='applied'
    for mid in (first,57 if first==30 else 30):
        t=app.apply(s,enumerate_actions(s,mid)[0]);assert t.status=='applied',t.diagnostic
    assert s.extract_answer()==sp.sqrt(3)


@pytest.mark.parametrize('first',[56,57])
def test_base_height_path(first):
    from src.state.point_pair_distance import PointPairDistanceQuery
    from src.state.focal_area_facts import FocalAreaQuery
    facts=FACTS+';Coordinate(F)=(0,0);Coordinate(A)=(6,0);Coordinate(B)=(0,8)'
    s=TransitionState.from_facts(facts,'Distance(B,LineOf(A,F))');q=s.query;app=BoundApplicator()
    for mid in (73,53,52):
        s.query=PointPairDistanceQuery(('A','F')) if mid==53 else q
        actions=enumerate_actions(s,mid)
        a=next(a for a in actions if a.point=='B' and a.line==q.line) if mid==52 else actions[0]
        assert app.apply(s,a).status=='applied'
    s.query=FocalAreaQuery(('A','B','F'))
    for mid in (first,57 if first==56 else 56):
        assert app.apply(s,enumerate_actions(s,mid)[0]).status=='applied'
    assert s.extract_answer()==24


def test_multiple_vertices():
    facts=FACTS.replace('=8;','=6;').replace('pi/2','pi/3')+';Abs(LineSegmentOf(A,B))=6;AngleOf(F,A,B)=pi/3'
    s,a=prepare(facts);app=BoundApplicator();actions=enumerate_actions(s,57);assert len(actions)==2
    for a in actions:assert app.apply(s,a).status=='applied'
    assert len(s.sine_area_snapshots)==2 and s.extract_answer()==9*sp.sqrt(3)


@pytest.mark.parametrize('first,second',[(57,58),(58,57)])
def test_conflicting_path_rollback(first,second):
    s,a=prepare(FACTS+';Coordinate(F)=(0,0);Coordinate(A)=(6,0);Coordinate(B)=(0,8)');app=BoundApplicator()
    assert app.apply(s,enumerate_actions(s,first)[0]).status=='applied'
    key=next(k for k in s.properties if k[1]=='area');s.properties[key]=sp.Integer(25)
    snapshots=s.sine_area_snapshots if first==57 else s.coordinate_area_snapshots
    snapshots[key]=replace(snapshots[key],value=sp.Integer(25))
    before=deepcopy(s);assert app.apply(s,enumerate_actions(s,second)[0]).status=='conflict' and s==before


def test_same_value_new_source():
    s,a=prepare();app=BoundApplicator();assert app.apply(s,a).status=='applied'
    side=s.given_lengths[('A','F')];s.given_lengths[side.points]=replace(side,sources=(*side.sources,'new'))
    s.provenance['new']=('entity:A','entity:F')
    fresh=enumerate_actions(s,57)[0];assert fresh.dependency_snapshot!=a.dependency_snapshot
    before=deepcopy(s);assert s.extract_answer() is None
    assert app.apply(s,fresh).status=='inapplicable' and s==before


def test_no_rm53_dependency_and_isolation():
    s,a=prepare(FACTS+';X:Point;Y:Point;Z:Point;Abs(LineSegmentOf(X,Y))=1;Abs(LineSegmentOf(Y,Z))=1;AngleOf(X,Y,Z)=pi/2')
    assert len(enumerate_actions(s,57))==1
    assert BoundApplicator().apply(s,a).status=='applied'
    assert not s.point_pair_snapshots and not s.base_height_area_snapshots


@pytest.mark.parametrize('missing',['Abs(LineSegmentOf(A,F))=6;','AngleOf(A,F,B)=pi/2'])
def test_incomplete_facts(missing):
    s=TransitionState.from_facts(FACTS.replace(missing,''),QUERY)
    assert enumerate_actions(s,57)==[] and s.extract_answer() is None


def test_query_does_not_compute_area(monkeypatch):
    s,a=prepare();assert BoundApplicator().apply(s,a).status=='applied'
    def forbidden(*args):raise AssertionError('Query must not calculate area')
    monkeypatch.setattr('src.solver.sine_area_operations.sine_area',forbidden)
    before=deepcopy(s);assert s.extract_answer()==24 and s==before
