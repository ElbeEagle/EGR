"""RM58 three-point binding and area proposal."""
from src.solver.transition_primitives import TransitionError
from src.solver.coordinate_area_operations import coordinate_area
from src.state.coordinate_area_facts import area_inputs, area_snapshot, coordinate_area_owner, verify_area_agreement


def check_coordinate_area_binding(state, action):
    if action.mode != 'derive_coordinate_area' or action.points is None or any(v is not None for v in (
        action.curve,action.equation_id,action.line_equation_id,action.relation_id,action.peer_curve,
        action.peer_equation_id,action.point,action.coordinate_id,action.line,action.point_role,
        action.incidence_id,action.slope_sum_id)):
        raise TransitionError('inapplicable', 'Only three-point area binding supported')
    coords,reads,digest=area_inputs(state,action.points)
    if action.coordinate_ids!=tuple(c.fact_id for c in coords) or action.coordinate_snapshot!=digest:
        raise TransitionError('inapplicable', 'Stale coordinate area action')
    return coords,reads


def derive_coordinate_area(state,action):
    from .bound_application import Proposal
    coords,reads=check_coordinate_area_binding(state,action)
    value,determinant=coordinate_area(tuple(c.xy for c in coords))
    verify_area_agreement(state,action.points,value)
    key=(coordinate_area_owner(action.points),'area')
    return Proposal(properties={key:value},coordinate_area_snapshots={key:area_snapshot(state,action.points,value)},
        read_facts=reads,operations=[{'operation':'coordinate_area','points':action.points,
            'coordinates':tuple(c.xy for c in coords),'determinant':determinant,'area':value}])
