from copy import deepcopy
from dataclasses import replace
import pytest
import sympy as sp
from scripts.audit.ellipse_directrix_contract import audit
from src.state.transition_state import TransitionState
from src.state.directrix_pair_query import DirectrixPairQuery, pair_keys
from src.theorems.bound_application import BoundApplicator, enumerate_actions
from src.solver.directrix_pair_operations import directrix_pair
from src.solver.transition_primitives import TransitionError

FACTS='G:Ellipse;Expression(G)=(x^2/4+y^2/3=1)'


def prepare(facts=FACTS,curve='G',standard=3):
    s=TransitionState.from_facts(facts,f'Expression(Directrix({curve}))');app=BoundApplicator()
    a=next(a for a in enumerate_actions(s,27) if a.curve==curve)
    assert s.extract_answer() is None and app.apply(s,a).status=='inapplicable'
    for mid,mode in ((standard,'extract_parameters'),(11,'derive_c_sq')):
        t=app.apply(s,next(a for a in enumerate_actions(s,mid,mode) if a.curve==curve));assert t.status=='applied',t.diagnostic
    return s,a


@pytest.mark.parametrize('case',audit()['cases'])
def test_real(case):
    p=case['probe'];curve='G' if case['id']==5491 else 'H'
    s,a=prepare(case['projected_facts'],curve,p['executed_models'][0]);app=BoundApplicator()
    assert app.apply(s,a).status=='applied'
    u=s.symbols[p['axis']];d=sp.sympify(p['offset'])
    assert s.extract_answer()==frozenset((u+d,u-d))
    assert all(s.equations[k].source.startswith('RM27:') for k in pair_keys(curve))
    before=deepcopy(s);assert app.apply(s,a).status=='no_op' and s==before


@pytest.mark.parametrize('damage',['c','source','wrong_source','frame','stale','type','parameter','extra','output','producer'])
def test_stale_atomic(damage):
    s,a=prepare();app=BoundApplicator();assert app.apply(s,a).status=='applied'
    key=pair_keys('G')[0]
    if damage=='c':del s.properties['G','c_sq']
    if damage=='source':s.provenance['property:G:c_sq']=()
    if damage=='wrong_source':s.provenance['property:G:c_sq']=('other',)
    if damage=='frame':s.provenance['frame:G']=()
    if damage=='stale':s.equations[a.equation_id]=replace(s.equations[a.equation_id],expression=s.symbols['x']**2+s.symbols['y']**2-1)
    if damage=='type':s.entities['G']='Hyperbola'
    if damage=='parameter':s.properties['G','c_sq']=sp.Integer(9)
    if damage=='extra':s.equations['extra']=replace(s.equations[key],fact_id='extra')
    if damage=='output':s.equations[key]=replace(s.equations[key],expression=s.symbols['x']-99)
    if damage=='producer':s.equations[key]=replace(s.equations[key],source=s.equations[key].source.replace('RM27:','RM28:'))
    before=deepcopy(s);assert s.extract_answer() is None and s==before
    assert app.apply(s,a).status in ('inapplicable','conflict') and s==before


def test_scaled_partial():
    s,a=prepare('G:Ellipse;Expression(G)=(3*x^2+4*y^2=12)');app=BoundApplicator()
    assert app.apply(s,a).status=='applied';left,right=pair_keys('G')
    s.equations[left]=replace(s.equations[left],expression=3*s.equations[left].expression)
    assert s.extract_answer()==frozenset((s.symbols['x']+4,s.symbols['x']-4))
    del s.equations[right];assert s.extract_answer() is None
    assert app.apply(s,a).status=='applied' and s.equations[left].expression==3*(s.symbols['x']+4)


@pytest.mark.parametrize('damage',['missing','extra','source','value','reads'])
def test_strict_commit(damage):
    s,a=prepare();app=BoundApplicator();model=app.library.get_model(27);original=model.propose_bound
    def forged(state,action):
        p=original(state,action);key=pair_keys('G')[0]
        if damage=='missing':p.equations.pop(key)
        if damage=='extra':p.properties[('G','eccentricity')]=sp.Rational(1,2)
        if damage=='source':p.equations[key]=replace(p.equations[key],source='RM28:fake')
        if damage=='value':p.equations[key]=replace(p.equations[key],expression=s.symbols['x']-99)
        if damage=='reads':p.read_facts=()
        return p
    model.propose_bound=forged;before=deepcopy(s)
    assert app.apply(s,a).status=='inapplicable' and s==before


@pytest.mark.parametrize('parameters',[(1,1,0),(1,2,-1),(4,3,7),(4,-1,5),(sp.Symbol('a',positive=True),1,1),(sp.oo,1,1)])
def test_invalid_parameters(parameters):
    x,y=sp.symbols('x y')
    with pytest.raises(TransitionError):directrix_pair(x,y,*map(sp.sympify,parameters),'x',kind='Ellipse')


@pytest.mark.parametrize('facts',['G:Ellipse;Expression(G)=(x^2+y^2=1)','G:Ellipse;Expression(G)=((x-1)^2/4+y^2/3=1)','G:Ellipse;Expression(G)=(x^2+x*y+y^2=1)'])
def test_excluded(facts):
    s=TransitionState.from_facts(facts,'Expression(Directrix(G))');a=enumerate_actions(s,27)[0];before=deepcopy(s)
    assert BoundApplicator().apply(s,a).status=='inapplicable' and s==before


def test_type_and_curve_isolation():
    s,a=prepare(FACTS+';H:Hyperbola;Expression(H)=(x^2/4-y^2/3=1)');app=BoundApplicator()
    assert len(enumerate_actions(s,27))==1 and len(enumerate_actions(s,28))==1
    before=deepcopy(s);assert app.apply(s,replace(a,curve='H')).status=='inapplicable' and s==before
    assert app.apply(s,a).status=='applied'
    s.query=DirectrixPairQuery('H');assert s.extract_answer() is None


def test_no_query_calculation(monkeypatch):
    s,a=prepare();assert BoundApplicator().apply(s,a).status=='applied'
    def forbidden(*args,**kwargs):raise AssertionError('Query must not calculate directrices')
    monkeypatch.setattr('src.solver.directrix_pair_operations.directrix_pair',forbidden)
    before=deepcopy(s);assert s.extract_answer()==frozenset((s.symbols['x']+4,s.symbols['x']-4)) and s==before
