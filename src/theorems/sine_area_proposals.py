"""RM57 given-side/angle proposals and strict transaction payload validation."""
from src.solver.transition_primitives import TransitionError
from src.solver.sine_area_operations import sine_area
from src.state.sine_area_facts import sine_inputs, sine_snapshot, sine_area_key
from src.state.coordinate_area_facts import verify_area_agreement


def check_sine_binding(state,action):
    if action.mode!='derive_sine_area' or any(v is not None for v in (
        action.curve,action.equation_id,action.line_equation_id,action.relation_id,action.peer_curve,
        action.peer_equation_id,action.coordinate_id,action.coordinate_ids,action.coordinate_snapshot,
        action.line,action.point_role,action.incidence_id,action.slope_sum_id,action.base_points)):
        raise TransitionError('inapplicable','Only given-side and included-angle binding supported')
    data=sine_inputs(state,action.points,action.point)
    if action.dependency_snapshot!=data[-1]:
        raise TransitionError('inapplicable','Stale side-angle dependencies')
    return data


def derive_sine_area(state,action):
    from .bound_application import Proposal
    first,second,angle,sides,angle_key,reads,_=check_sine_binding(state,action)
    value=sine_area(first,second,angle)
    verify_area_agreement(state,action.points,value)
    key=sine_area_key(action.points,action.point)
    return Proposal(properties={key:value},sine_area_snapshots={key:sine_snapshot(state,action,value)},
        read_facts=reads,operations=[{'operation':'sine_area','side_keys':sides,'angle_key':angle_key,
        'sides':(first,second),'angle':angle,'area':value}])


def validate_sine_proposal(state,action,proposal):
    if proposal!=derive_sine_area(state,action):
        raise TransitionError('inapplicable','Invalid sine area proposal payload')
