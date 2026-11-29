"""Design audit for RM57; given lengths are not fabricated RM53 results."""
import hashlib
import json
from pathlib import Path
import re
import sympy as sp
from src.state.transition_state import TransitionState

ROOT = Path(__file__).resolve().parents[2]


def probe(base, side, angle):
    """Independent SAS construction, not solver input or an RM57 execution."""
    base, side, angle = map(sp.sympify, (base, side, angle))
    valid = base > 0 and side > 0 and angle > 0 and angle < sp.pi
    if not valid:
        return {'admissible': False}
    value = sp.simplify(base * side * sp.sin(angle) / 2)
    # Place the common vertex at the origin solely as an independent oracle.
    oracle = sp.Abs(sp.Matrix([[base, 0], [side*sp.cos(angle), side*sp.sin(angle)]]).det()) / 2
    assert sp.simplify(value-oracle) == 0
    assert sp.simplify(value-side*base*sp.sin(angle)/2) == 0
    return {'admissible': True, 'area': str(value), 'constructed_determinant_area': str(oracle)}


def audit():
    raw = (ROOT/'data/train_with_models_v3.json').read_bytes()
    row = next(r for r in json.loads(raw) if r['id'] == 27)
    parts = [p.strip() for p in row['fact_expressions'].split(';')]
    declarations = [p for p in parts if re.fullmatch(r'[ABF]:\s*Point', p)]
    lengths = []
    selected = list(declarations)
    for p in parts:
        m = re.fullmatch(r'Abs\(LineSegmentOf\((\w+),\s*(\w+)\)\)\s*=\s*(\d+)', p)
        if m:
            pair = tuple(sorted(m.group(1, 2)))
            if pair in [('A', 'F'), ('B', 'F')]:
                lengths.append((pair, int(m[3])));selected.append(p)
    angle = next(p for p in parts if p.startswith('AngleOf(A, F, B)'))
    assert angle.split('=')[1].strip() == 'pi/2'
    assert dict(lengths) == {('A', 'F'): 6, ('B', 'F'): 8}
    selected.append(angle)
    facts = ';'.join(selected);query = 'Area(TriangleOf(A,F,B))'
    try:
        state = TransitionState.from_facts(facts, query)
        gap = {'parsed': True, 'answer': str(state.extract_answer())}
    except ValueError as exc:
        gap = {'parsed': False, 'error': str(exc)}
    result = probe(6, 8, sp.pi/2)
    assert result['area'] == '24'
    diagnostics = {str(a): probe(6, 8, a) for a in (sp.pi/6, sp.pi/2, 2*sp.pi/3, 0, sp.pi, 7*sp.pi/6)}
    assert [diagnostics[str(a)]['area'] for a in (sp.pi/6, sp.pi/2, 2*sp.pi/3)] == ['12', '24', '12*sqrt(3)']
    assert all(not diagnostics[str(a)]['admissible'] for a in (0, sp.pi, 7*sp.pi/6))
    return {'stage': 'design_audit_not_rm57_execution', 'dataset_sha256': hashlib.sha256(raw).hexdigest(),
            'id': 27, 'original_facts': row['fact_expressions'], 'original_query': row['query_expressions'],
            'projected_facts': facts, 'diagnostic_query': query, 'given_lengths': lengths,
            'angle_vertex': 'F', 'angle_endpoints': ['A', 'B'], 'result': result,
            'current_parser': gap, 'synthetic_angle_diagnostics': diagnostics,
            'coordinates_invented_for_solver': False, 'rm57_executed': False}


if __name__ == '__main__':
    report = audit()
    (ROOT/'docs/开发规格/artifacts/sine_area_contract.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2)+'\n')
    print('ID27 projection: area 24; acute/right/obtuse and invalid-angle oracles checked; RM57 not executed')
