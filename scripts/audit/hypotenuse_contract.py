"""RM49 design audit: existing role checks plus independent hypotenuse oracle."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sympy as sp
from src.state.transition_state import TransitionState
from src.state.sine_area_facts import sine_inputs

ROOT = Path(__file__).resolve().parents[2]


def probe(facts, points=('A', 'B', 'F'), vertex='F'):
    # Existing distance target only permits parsing; no model or query derivation runs.
    state = TransitionState.from_facts(facts, 'Distance(A,B)')
    a, b, angle, sides, angle_key, reads, digest = sine_inputs(state, points, vertex)
    if sp.simplify(angle-sp.pi/2) != 0:
        return {'admissible': False, 'reason': 'not_right_angle'}
    square = sp.simplify(a*a+b*b)
    value = sp.sqrt(square)
    oracle = sp.Point(a, 0).distance(sp.Point(0, b))
    assert sp.simplify(value-oracle) == 0
    assert state.extract_answer() is None
    side = state.given_lengths[sides[0]]
    state.given_lengths[sides[0]] = replace(side, sources=(*side.sources, 'diagnostic_new_source'))
    state.provenance['diagnostic_new_source'] = tuple(f'entity:{p}' for p in side.points)
    assert sine_inputs(state, points, vertex)[-1] != digest
    return {'admissible': True, 'legs': [str(a), str(b)], 'leg_keys': sides,
            'angle_key': angle_key, 'hypotenuse_points': sorted(set(points)-{vertex}),
            'square': str(square), 'length': str(value), 'oracle': str(oracle),
            'source_refresh_changes_digest': True, 'read_facts': reads}


def audit():
    raw = (ROOT/'data/train_with_models_v3.json').read_bytes()
    row = next(r for r in json.loads(raw) if r['id'] == 27)
    parts = [p.strip() for p in row['fact_expressions'].split(';')]
    selected = [p for p in parts if p in ('A: Point', 'B: Point', 'F: Point')
                or p.startswith(('Abs(LineSegmentOf(A, F))', 'Abs(LineSegmentOf(B, F))', 'AngleOf(A, F, B)'))]
    facts = ';'.join(selected)
    result = probe(facts)
    assert result['legs'] == ['6', '8'] and result['length'] == '10'
    reversed_facts = ';'.join(reversed(selected)).replace('LineSegmentOf(A, F)', 'LineSegmentOf(F, A)').replace('AngleOf(A, F, B)', 'AngleOf(B, F, A)')
    assert probe(reversed_facts)['length'] == '10'
    nonright = probe(facts.replace('pi/2', 'pi/3'))
    assert not nonright['admissible']
    query = 'Length(LineSegmentOf(A,B))'
    try:
        state = TransitionState.from_facts(facts, query)
        parser = {'parsed': True, 'answer': str(state.extract_answer())}
    except ValueError as exc:
        parser = {'parsed': False, 'error': str(exc)}
    return {'stage': 'design_audit_not_rm49_execution', 'dataset_sha256': hashlib.sha256(raw).hexdigest(),
            'id': 27, 'original_facts': row['fact_expressions'], 'original_query': row['query_expressions'],
            'projected_facts': facts, 'proposed_query': query, 'result': result,
            'reversed_reordered_verified': True, 'nonright_diagnostic': nonright,
            'current_query_parser': parser, 'rm49_executed': False,
            'root_output_diagnostic': str(sp.sqrt(1+1))}


if __name__ == '__main__':
    report = audit()
    (ROOT/'docs/开发规格/artifacts/hypotenuse_contract.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2)+'\n')
    print('ID27: hypotenuse 10; reversed facts and non-right rejection checked; RM49 not executed')
