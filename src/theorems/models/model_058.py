"""Bound numeric coordinate triangle area; legacy mutation is unsupported."""
from ..base_model import TheoremModel


class TriangleAreaCoordinate(TheoremModel):
    def __init__(self):
        super().__init__(58, 'Triangle_Area_Coordinate', '三点坐标面积')

    def can_apply(self,state):
        return False

    def apply(self,state):
        return False

    def propose_bound(self,state,action):
        from ..coordinate_area_proposals import derive_coordinate_area
        return derive_coordinate_area(state,action)
