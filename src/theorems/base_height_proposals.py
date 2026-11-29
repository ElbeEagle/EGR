"""RM56 consumes committed base/height metrics without running dependencies."""
from src.solver.transition_primitives import TransitionError
from src.solver.base_height_operations import base_height_area
from src.state.base_height_area_facts import base_inputs, base_snapshot, base_area_key
from src.state.coordinate_area_facts import verify_area_agreement


def check_base_binding(state, action):
    if action.mode!='derive_base_height_area' or any(v is not None for v in (
        action.curve,action.equation_id,action.relation_id,action.peer_curve,action.peer_equation_id,
        action.coordinate_id,action.coordinate_ids,action.coordinate_snapshot,action.point_role,
        action.incidence_id,action.slope_sum_id)):
        raise TransitionError('inapplicable', 'Only base-height role binding supported')
    b,h,reads,digest=base_inputs(state,action.points,action.base_points,action.point,action.line,action.line_equation_id)
    if action.dependency_snapshot!=digest:
        raise TransitionError('inapplicable', 'Stale metric dependency action')
    return b,h,reads


def derive_base_area(state,action):
    from .bound_application import Proposal
    b,h,reads=check_base_binding(state,action)
    value=base_height_area(b,h)
    verify_area_agreement(state,action.points,value)
    key=base_area_key(action.points,action.base_points)
    return Proposal(properties={key:value},base_height_area_snapshots={key:base_snapshot(state,action,value)},
        read_facts=reads,operations=[{'operation':'base_height_area','base_points':action.base_points,
        'apex':action.point,'base':b,'height':h,'area':value}])


def validate_base_proposal(state, action, proposal):
    """Strictly admit only the expected area and its evidence, including no-op proposals."""
    expected=derive_base_area(state,action)
    if proposal!=expected:
        raise TransitionError('inapplicable', 'Invalid base-height proposal payload')
