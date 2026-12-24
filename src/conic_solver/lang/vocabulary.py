"""Operator classes of the Conic10K formal language.

Every operator is classified once here; the representation builder decides
what to do from the class, never from a per-problem rule.
"""

# Declarable concepts (object types).
CURVE_TYPES = {"Ellipse", "Hyperbola", "Parabola", "Circle", "ConicSection", "Curve"}
CONCEPTS = CURVE_TYPES | {
    "Point", "Origin", "Line", "LineSegment", "Ray", "Vector", "Triangle",
    "Angle", "Number", "Real", "Axis", "axis", "xAxis", "yAxis",
}
SCALAR_TYPES = {"Number", "Real"}

# Operators returning a geometric object (or a set of objects).
OBJECT_OPS = {
    "Focus": "Point", "LeftFocus": "Point", "RightFocus": "Point",
    "UpperFocus": "Point", "LowerFocus": "Point",
    "Vertex": "Point", "LeftVertex": "Point", "RightVertex": "Point",
    "UpperVertex": "Point", "LowerVertex": "Point",
    "Center": "Point", "MidPoint": "Point", "FootPoint": "Point",
    "Projection": "Point", "TangentPoint": "Point", "Incenter": "Point",
    "Orthocenter": "Point", "Circumcenter": "Point", "Endpoint": "Point",
    "Directrix": "Line", "LeftDirectrix": "Line", "RightDirectrix": "Line",
    "Asymptote": "Line", "LineOf": "Line", "TangentOfPoint": "Line",
    "PerpendicularBisector": "Line", "SymmetryAxis": "Line",
    "OverlappingLine": "Line",
    "LineSegmentOf": "LineSegment", "InterceptChord": "LineSegment",
    "MajorAxis": "LineSegment", "MinorAxis": "LineSegment",
    "RealAxis": "LineSegment", "ImageinaryAxis": "LineSegment",
    "Diameter": "LineSegment",
    "TriangleOf": "Triangle", "VectorOf": "Vector",
    "CircumCircle": "Circle", "InscribedCircle": "Circle",
    "Intersection": "PointSet",
    "LeftPart": "Curve", "RightPart": "Curve",
}

# Operators returning a value (number, expression, equation, tuple).
ATTRIBUTE_OPS = {
    "Expression", "Coordinate", "XCoordinate", "YCoordinate", "Eccentricity",
    "Slope", "Length", "Distance", "Area", "Perimeter", "FocalLength",
    "HalfFocalLength", "Radius", "Inclination", "Intercept", "AngleOf",
    "DotProduct", "NumIntersection", "Quadrant", "LocusEquation", "Locus",
}

# Boolean predicates used as standalone facts.
RELATION_OPS = {
    "PointOnCurve", "IsPerpendicular", "IsParallel", "IsTangent", "IsChordOf",
    "IsDiameter", "IsIntersect", "IsOutTangent", "IsInTangent",
    "IsInscribedCircle", "IsCircumCircle", "InterReciprocal", "Between", "In",
    "Negation",
}

# Query/optimisation wrappers.
GOAL_OPS = {"Range", "Max", "Min", "WhenMax", "WhenMin"}

# Plain mathematical functions.
FUNCTION_OPS = {"sqrt", "Abs", "Sin", "Cos", "Tan", "ln", "lg"}

# Pseudo operators.
PSEUDO_OPS = {"OneOf", "ApplyUnit", "And", "Eq", "IntervalOC", "IntervalCO"}

ALL_OPS = (set(OBJECT_OPS) | ATTRIBUTE_OPS | RELATION_OPS | GOAL_OPS
           | FUNCTION_OPS | PSEUDO_OPS)

# Canonical spelling fixes (raw data keeps its own spelling).
ALIASES = {"axis": "Axis", "TangentOnPoint": "TangentOfPoint", "TangetOnPoint": "TangentOfPoint"}

# Constants that are names, not symbols.
CONSTANT_NAMES = {"pi", "E", "oo", "degree", "pm", "True", "False", "x", "y"}


def op_class(name):
    if name in OBJECT_OPS:
        return "object"
    if name in ATTRIBUTE_OPS:
        return "attribute"
    if name in RELATION_OPS:
        return "relation"
    if name in GOAL_OPS:
        return "goal"
    if name in FUNCTION_OPS:
        return "function"
    if name in PSEUDO_OPS:
        return "pseudo"
    return "unknown"
