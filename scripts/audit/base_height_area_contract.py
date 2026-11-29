"""RM56 design audit consuming existing committed metric dependencies."""
from copy import deepcopy
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sympy as sp
from src.state.transition_state import TransitionState
from src.state.point_pair_distance import PointPairDistanceQuery, read_pair_distance
from src.state.named_distance_evidence import read_named_distance
from src.theorems.bound_application import BoundApplicator, enumerate_actions

ROOT=Path(__file__).resolve().parents[2]
CASES={870:('H','F1','F2'),3239:('Z','F1','F2')}


def probe(facts, apex, first, second):
    s=TransitionState.from_facts(facts,f'Distance({apex},LineOf({first},{second}))')
    original_query=s.query;app=BoundApplicator();executed=[]
    a=next(a for a in enumerate_actions(s,73) if a.line==original_query.line)
    t=app.apply(s,a);assert t.status=='applied';executed.append(73)
    line_id=f'derived:{original_query.line}:two_points'
    s.query=PointPairDistanceQuery((first,second))
    t=app.apply(s,enumerate_actions(s,53)[0]);assert t.status=='applied';executed.append(53)
    base_query=s.query
    s.query=original_query
    a=next(a for a in enumerate_actions(s,52) if a.point==apex and a.line==original_query.line)
    assert app.apply(s,a).status=='applied';executed.append(52)
    base=read_pair_distance(s,base_query)
    height=read_named_distance(s,apex,original_query.line,s.equations[line_id])
    assert base>0 and height>0
    area=sp.simplify(base*height/2)
    points=[s.coordinates[n].xy for n in (apex,first,second)]
    oracle=sp.Abs(sp.Matrix([[*p,1] for p in points]).det())/2
    assert sp.simplify(area-oracle)==0
    changed=deepcopy(s);c=changed.coordinates[first]
    changed.coordinates[first]=replace(c,xy=(c.xy[0]+1,c.xy[1]+1))
    assert read_pair_distance(changed,base_query) is None
    assert read_named_distance(changed,apex,original_query.line,changed.equations[line_id]) is None
    independent=TransitionState.from_facts(facts,f'Area(TriangleOf({apex},{first},{second}))')
    assert app.apply(independent,enumerate_actions(independent,58)[0]).status=='applied'
    assert independent.extract_answer()==area
    return dict(executed_models=executed,base_points=base_query.points,apex=apex,line=original_query.line,
                line_equation_id=line_id,base=str(base),height=str(height),independent_area=str(area),
                rm58_cross_check=str(independent.extract_answer()),stale_dependencies_rejected=True,
                rm56_executed=False)


def audit():
    raw=(ROOT/'data/train_with_models_v3.json').read_bytes();rows={r['id']:r for r in json.loads(raw)};cases=[]
    for pid,names in CASES.items():
        r=rows[pid];parts=[p.strip() for p in r['fact_expressions'].split(';')]
        facts=';'.join(p for p in parts if any(p==f'{n}: Point' or p.startswith(f'Coordinate({n})') for n in names))
        cases.append(dict(id=pid,original_query=r['query_expressions'],original_facts=r['fact_expressions'],projected_facts=facts,
                          probe=probe(facts,*names),alternative_base=probe(facts,names[1],names[0],names[2])))
    assert [c['probe']['independent_area'] for c in cases]==['6','3']
    return dict(stage='design_audit_dependency_replays_not_rm56',dataset_sha256=hashlib.sha256(raw).hexdigest(),cases=cases)


if __name__=='__main__':
    report=audit()
    (ROOT/'docs/开发规格/artifacts/base_height_area_contract.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print('870/3239: committed base/height -> independent 6/3; alternate bases and stale dependencies verified')
