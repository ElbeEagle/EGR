from copy import deepcopy
from dataclasses import replace
import pytest
import sympy as sp
from src.state.transition_state import TransitionState
from src.state.hypotenuse_facts import hypotenuse_owner
from src.theorems.bound_application import BoundApplicator, enumerate_actions
from src.solver.hypotenuse_operations import hypotenuse
from src.solver.transition_primitives import TransitionError
from scripts.audit.hypotenuse_contract import audit

FACTS='A:Point;B:Point;F:Point;Abs(LineSegmentOf(A,F))=6;Abs(LineSegmentOf(B,F))=8;AngleOf(A,F,B)=pi/2'
QUERY='Length(LineSegmentOf(A,B))'


def prepare(facts=FACTS,query=QUERY):
    s=TransitionState.from_facts(facts,query)
    return s,enumerate_actions(s,49)[0]


def test_real():
    r=audit();s,a=prepare(r['projected_facts']);app=BoundApplicator()
    assert s.extract_answer() is None and not s.coordinates
    before_given=deepcopy(s.given_lengths)
    t=app.apply(s,a);assert t.status=='applied',t.diagnostic
    assert s.extract_answer()==10 and s.given_lengths==before_given
    assert not s.point_pair_snapshots and not s.sine_area_snapshots
    before=deepcopy(s);assert app.apply(s,a).status=='no_op' and s==before


@pytest.mark.parametrize('query',[QUERY,'Length(LineSegmentOf(B,A))'])
def test_order_and_duplicates(query):
    facts=FACTS+';Abs(LineSegmentOf(F,A))=12/2;AngleOf(B,F,A)=pi/2'
    s,a=prepare(';'.join(reversed(facts.split(';'))),query)
    assert BoundApplicator().apply(s,a).status=='applied' and s.extract_answer()==10


@pytest.mark.parametrize('angle',['pi/3','2*pi/3','0','pi','5*pi/2'])
def test_nonright(angle):
    s=TransitionState.from_facts(FACTS.replace('pi/2',angle),QUERY)
    assert enumerate_actions(s,49)==[] and s.extract_answer() is None


@pytest.mark.parametrize('change',[{'point':'A'},{'points':('A','F','Z')},{'line':'l'},{'base_points':('A','B')},{'dependency_snapshot':'old'},{'coordinate_ids':('a','b')}])
def test_bad_binding(change):
    s,a=prepare();before=deepcopy(s)
    assert BoundApplicator().apply(s,replace(a,**change)).status=='inapplicable' and s==before


@pytest.mark.parametrize('damage',['leg','angle','leg_source','angle_source','length','square','evidence','output_source','new_third','new_coordinate'])
def test_stale(damage):
    s,a=prepare();app=BoundApplicator();assert app.apply(s,a).status=='applied';owner=hypotenuse_owner(('A','B'),'F')
    if damage=='leg':s.given_lengths.pop(('A','F'))
    if damage=='angle':s.angle_facts.clear()
    if damage=='leg_source':s.provenance[s.given_lengths[('A','F')].sources[0]]=()
    if damage=='angle_source':s.angle_facts[('F',('A','B'))]=replace(s.angle_facts[('F',('A','B'))],sources=())
    if damage=='length':s.properties[(owner,'length')]=sp.Integer(99)
    if damage=='square':s.properties[(owner,'length_sq')]=sp.Integer(99)
    if damage=='evidence':s.hypotenuse_snapshots.clear()
    if damage=='output_source':s.provenance[f'property:{owner}:length_sq']=()
    if damage=='new_third':
        other=TransitionState.from_facts(FACTS+';Abs(LineSegmentOf(A,B))=10',QUERY)
        s.given_lengths[('A','B')]=other.given_lengths[('A','B')]
        s.provenance.update(other.provenance)
    if damage=='new_coordinate':
        other=TransitionState.from_facts(FACTS+';Coordinate(A)=(6,0)',QUERY)
        s.coordinates.update(other.coordinates);s.provenance.update(other.provenance)
    before=deepcopy(s);assert s.extract_answer() is None and s==before
    assert app.apply(s,a).status in ('inapplicable','conflict') and s==before


@pytest.mark.parametrize('third,status',[(10,'applied'),(9,'conflict')])
def test_given_target(third,status):
    s,a=prepare(FACTS+f';Abs(LineSegmentOf(A,B))={third}');before=deepcopy(s)
    assert s.extract_answer() is None
    assert BoundApplicator().apply(s,a).status==status
    if status=='conflict':assert s==before
    else:assert s.extract_answer()==10


@pytest.mark.parametrize('xy,status',[('(0,8)','applied'),('(0,9)','conflict')])
def test_target_coordinates_without_vertex(xy,status):
    s,a=prepare(FACTS+';Coordinate(A)=(6,0);Coordinate(B)='+xy);before=deepcopy(s)
    assert BoundApplicator().apply(s,a).status==status
    if status=='conflict':assert s==before


@pytest.mark.parametrize('damage',['evidence','extra','value','reads','square'])
def test_strict_commit(damage):
    s,a=prepare();app=BoundApplicator();model=app.library.get_model(49);original=model.propose_bound
    def forged(state,action):
        p=original(state,action)
        owner=next(iter(p.hypotenuse_snapshots))
        if damage=='evidence':p.hypotenuse_snapshots.clear()
        if damage=='extra':p.properties[('other','length')]=sp.Integer(1)
        if damage=='value':p.properties[(owner,'length')]=sp.Integer(11)
        if damage=='reads':p.read_facts=()
        if damage=='square':p.properties.pop((owner,'length_sq'))
        return p
    model.propose_bound=forged;before=deepcopy(s)
    assert app.apply(s,a).status=='inapplicable' and s==before


@pytest.mark.parametrize('second_leg,status',[(8,'applied'),(9,'conflict')])
def test_multiple_vertices(second_leg,status):
    facts=FACTS+f';H:Point;Abs(LineSegmentOf(A,H))=6;Abs(LineSegmentOf(B,H))={second_leg};AngleOf(A,H,B)=pi/2'
    s,a=prepare(facts);app=BoundApplicator();actions=enumerate_actions(s,49);assert len(actions)==2
    assert app.apply(s,actions[0]).status=='applied'
    before=deepcopy(s);assert app.apply(s,actions[1]).status==status
    if status=='conflict':assert s==before
    else:
        assert s.extract_answer()==10
        s.hypotenuse_snapshots.pop(hypotenuse_owner(('A','B'),'F'))
        assert s.extract_answer() is None


def test_source_refresh_no_repair():
    s,a=prepare();app=BoundApplicator();assert app.apply(s,a).status=='applied'
    side=s.given_lengths[('A','F')];s.given_lengths[side.points]=replace(side,sources=(*side.sources,'new'))
    s.provenance['new']=('entity:A','entity:F')
    fresh=enumerate_actions(s,49)[0];assert fresh.dependency_snapshot!=a.dependency_snapshot
    before=deepcopy(s);assert s.extract_answer() is None
    assert app.apply(s,fresh).status=='inapplicable' and s==before


def test_read_only(monkeypatch):
    s,a=prepare();assert BoundApplicator().apply(s,a).status=='applied'
    def forbidden(*args):raise AssertionError('Read must not compute hypotenuse')
    monkeypatch.setattr('src.solver.hypotenuse_operations.hypotenuse',forbidden)
    before=deepcopy(s);assert s.extract_answer()==10 and s==before


def test_root_output_and_distance_isolation():
    s,a=prepare(FACTS.replace('=6;','=1;').replace('=8;','=1;'))
    assert BoundApplicator().apply(s,a).status=='applied' and s.extract_answer()==sp.sqrt(2)
    from src.state.point_pair_distance import PointPairDistanceQuery
    s.query=PointPairDistanceQuery(('A','B'));assert s.extract_answer() is None


@pytest.mark.parametrize('bad',[0,-1,sp.Symbol('u'),sp.oo,sp.I])
def test_bad_numeric(bad):
    with pytest.raises(TransitionError):hypotenuse(bad,1)


@pytest.mark.parametrize('query',['Length(LineSegmentOf(A,A))','Length(LineSegmentOf(A,Z))'])
def test_invalid_query(query):
    with pytest.raises(ValueError):TransitionState.from_facts(FACTS,query)
