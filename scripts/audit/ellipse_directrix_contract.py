"""RM27 finite-case design audit; runtime RM27 is not executed."""
import hashlib
import json
from pathlib import Path
import sympy as sp
from src.state.transition_state import TransitionState
from src.theorems.bound_application import BoundApplicator, enumerate_actions

ROOT=Path(__file__).resolve().parents[2]
CASES=((5491,'G',3,'x'),(5290,'H',4,'y'))


def probe(facts,curve,standard,axis):
    query=f'Expression(Directrix({curve}))'
    try:
        initial=TransitionState.from_facts(facts,query)
        parser={'parsed':True,'answer':str(initial.extract_answer())}
    except ValueError as exc:
        parser={'parsed':False,'error':str(exc)}
    # Existing unrelated target enables parameter replay only, not a query bypass claim.
    state=TransitionState.from_facts(facts,f'Eccentricity({curve})')
    app=BoundApplicator()
    for mid,mode in ((standard,'extract_parameters'),(11,'derive_c_sq')):
        action=next(a for a in enumerate_actions(state,mid,mode) if a.curve==curve)
        result=app.apply(state,action)
        assert result.status=='applied',result.diagnostic
    aa,bb,cc=(state.properties[curve,p] for p in ('a_sq','b_sq','c_sq'))
    assert aa>bb>0 and cc==aa-bb and state.frames[curve].axis==axis
    offset=sp.simplify(aa/sp.sqrt(cc))
    # At the positive axial vertex, independently verify both focus/directrix ratios.
    ratios=[sp.simplify((sp.sqrt(aa)-sign*sp.sqrt(cc))**2/(sp.sqrt(aa)-sign*offset)**2) for sign in (-1,1)]
    assert all(sp.simplify(r-cc/aa)==0 for r in ratios)
    return {'query':query,'current_parser':parser,'executed_models':[standard,11],
            'axis':axis,'a_sq':str(aa),'b_sq':str(bb),'c_sq':str(cc),
            'offset':str(offset),'expected_equations':[f'{axis} = -({offset})',f'{axis} = {offset}'],
            'both_squared_distance_ratios':list(map(str,ratios)),'rm27_executed':False}


def audit():
    raw=(ROOT/'data/train_with_models_v3.json').read_bytes()
    rows={r['id']:r for r in json.loads(raw)};cases=[]
    for pid,curve,standard,axis in CASES:
        row=rows[pid]
        facts=';'.join(p.strip() for p in row['fact_expressions'].split(';')
                       if p.strip()==f'{curve}: Ellipse' or p.strip().startswith(f'Expression({curve})'))
        cases.append({'id':pid,'original_query':row['query_expressions'],'original_facts':row['fact_expressions'],
                      'projected_facts':facts,'probe':probe(facts,curve,standard,axis)})
    assert [c['probe']['offset'] for c in cases]==['4','10/3']
    return {'stage':'parameter_replay_and_independent_oracle_not_rm27','dataset_sha256':hashlib.sha256(raw).hexdigest(),'cases':cases}


if __name__=='__main__':
    report=audit()
    (ROOT/'docs/开发规格/artifacts/ellipse_directrix_contract.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print('5491/5290 projections: x=±4, y=±10/3; parameter replays and both distance ratios verified')
