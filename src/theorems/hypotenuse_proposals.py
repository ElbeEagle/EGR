"""RM49 right-angle binding, hypotenuse proposals and strict payload checks."""
import sympy as sp
from src.solver.transition_primitives import TransitionError
from src.solver.hypotenuse_operations import hypotenuse
from src.state.hypotenuse_facts import (
    hypotenuse_inputs, hypotenuse_owner, hypotenuse_snapshot, verify_hypotenuse_agreement,
)


def check_hypotenuse_binding(state,action):
    if action.mode!='derive_hypotenuse' or any(v is not None for v in (
        action.curve,action.equation_id,action.line_equation_id,action.relation_id,action.peer_curve,
        action.peer_equation_id,action.coordinate_id,action.coordinate_ids,action.coordinate_snapshot,
        action.line,action.point_role,action.incidence_id,action.slope_sum_id,action.base_points)):
        raise TransitionError('inapplicable','Only given-leg hypotenuse binding supported')
    data=hypotenuse_inputs(state,action.points,action.point)
    if action.dependency_snapshot!=data[-1]:
        raise TransitionError('inapplicable','Stale hypotenuse dependencies')
    return data


def derive_hypotenuse(state,action):
    from .bound_application import Proposal
    first,second,target,sides,angle,reads,_=check_hypotenuse_binding(state,action)
    square,value=hypotenuse(first,second)
    third=state.given_lengths.get(target)
    residuals=[]
    if third is not None:residuals.append(sp.simplify(third.value**2-square))
    if all(p in state.coordinates for p in target):
        delta=tuple(a-b for a,b in zip(*(state.coordinates[p].xy for p in target)))
        residuals.append(sp.simplify(sum(v*v for v in delta)-square))
    for residual in residuals:
        if residual.is_zero is not True:
            raise TransitionError('conflict' if residual.is_zero is False else 'undetermined',
                                  'Target length disagrees or cannot be verified')
    verify_hypotenuse_agreement(state,target,value)
    owner=hypotenuse_owner(target,action.point)
    return Proposal(properties={(owner,'length_sq'):square,(owner,'length'):value},
        hypotenuse_snapshots={owner:hypotenuse_snapshot(state,action,square,value)},read_facts=reads,
        operations=[{'operation':'hypotenuse','legs':(first,second),'side_keys':sides,'angle_key':angle,
                     'target':target,'square':square,'length':value}])


def validate_hypotenuse_proposal(state,action,proposal):
    if proposal!=derive_hypotenuse(state,action):
        raise TransitionError('inapplicable','Invalid hypotenuse proposal payload')
