"""Problem representation model R_t = (objects, relations, constraints).

Design ("attributes as symbols + constraint store"):

* Every geometric object (curve, point, line, segment, set of points ...) is an
  :class:`Obj`.  Its algebraic part is held in ``attrs`` (curve/line equation,
  orientation frame, ...) and in *quantity symbols* such as ``x[A]`` or
  ``a[G]``.  A quantity symbol stands for one attribute of one object.
* Everything numeric that is known is an equation or inequality in the
  constraint store over quantity symbols and problem parameters.  The symbolic
  closure (engine.closure) solves the store and records ``values``.
* Relations are typed predicates over object ids (``on``, ``tangent`` ...).
* Every entry carries a provenance string: ``given:<i>``, ``type:<name>`` or
  ``step:<t>:TP<id>:<mode>`` / ``closure:<t>``.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field

import sympy as sp

X, Y = sp.symbols("x y", real=True)

# Quantity attributes whose symbols are positive by definition.
POSITIVE_ATTRS = {"a", "b", "c", "p", "r", "e", "len", "dist", "area", "perimeter"}
NONNEG_ATTRS = {"len", "dist"}


@dataclass
class Obj:
    """One geometric object.

    type: concept name (Ellipse, Point, Line, LineSegment, PointSet, LineSet ...).
    term: canonical construction key for derived objects (e.g. ``Focus(G)``).
    members: ids of member objects for set-valued objects.
    attrs: non-numeric attributes, e.g. ``equation`` (sympy expr == 0 in x, y),
           ``domain`` (list of sympy relations), ``frame`` (dict), ``role``.
    """
    id: str
    type: str
    term: str | None = None
    members: list = field(default_factory=list)
    attrs: dict = field(default_factory=dict)
    sources: list = field(default_factory=list)


@dataclass
class Constraint:
    """``expr == 0`` (kind 'eq') or ``rel`` holding (kind 'ineq' / 'ne')."""
    kind: str
    expr: object
    source: str


@dataclass
class Relation:
    kind: str
    args: tuple
    source: str
    data: dict = field(default_factory=dict)


@dataclass
class Representation:
    objects: dict = field(default_factory=dict)
    alias: dict = field(default_factory=dict)          # name -> canonical id
    params: dict = field(default_factory=dict)         # parameter name -> Symbol
    quantities: dict = field(default_factory=dict)     # (obj_id, attr) -> Symbol
    qinfo: dict = field(default_factory=dict)          # Symbol -> (obj_id, attr)
    constraints: list = field(default_factory=list)
    relations: list = field(default_factory=list)
    values: dict = field(default_factory=dict)         # Symbol -> exact value
    candidates: dict = field(default_factory=dict)     # Symbol -> admissible roots (not chosen)
    assumptions: list = field(default_factory=list)    # (text, source): e.g. "slope of l exists"
    opaque: list = field(default_factory=list)         # (source, text, reason)
    goal: object = None
    goal_value: object = None                          # goal read through store equations (closure)
    goal_readout: object = None                        # per goal part: same under every solution (closure)
    applied: set = field(default_factory=set)          # TP instance keys
    history: list = field(default_factory=list)
    revision: int = 0
    counter: int = 0

    # ------------------------------------------------------------------ ids
    def find(self, name):
        seen = []
        while name in self.alias and self.alias[name] != name:
            seen.append(name)
            name = self.alias[name]
        for s in seen:
            self.alias[s] = name
        return name

    def get(self, name):
        return self.objects.get(self.find(name))

    def fresh(self, prefix):
        self.counter += 1
        return f"{prefix}#{self.counter}"

    def add_object(self, oid, otype, term=None, source=""):
        oid = self.find(oid)
        if oid in self.objects:
            obj = self.objects[oid]
            if obj.type in ("Curve", "ConicSection", "Unknown") and otype not in ("Curve", "ConicSection", "Unknown"):
                obj.type = otype
            return obj
        obj = Obj(oid, otype, term, sources=[source] if source else [])
        self.objects[oid] = obj
        self.alias[oid] = oid
        return obj

    def objects_of(self, *types):
        return [o for o in self.objects.values() if o.type in types]

    # ----------------------------------------------------------- quantities
    def quantity(self, obj_id, attr):
        obj_id = self.find(obj_id)
        key = (obj_id, attr)
        if key not in self.quantities:
            assumptions = {"real": True}
            if attr in POSITIVE_ATTRS and attr not in NONNEG_ATTRS:
                assumptions = {"positive": True}
            elif attr in NONNEG_ATTRS:
                assumptions = {"nonnegative": True}
            sym = sp.Symbol(f"{attr}[{obj_id}]", **assumptions)
            self.quantities[key] = sym
            self.qinfo[sym] = key
        return self.quantities[key]

    def has_quantity(self, obj_id, attr):
        return (self.find(obj_id), attr) in self.quantities

    def param(self, name, positive=False):
        if name not in self.params:
            self.params[name] = sp.Symbol(name, **({"positive": True} if positive else {"real": True}))
        return self.params[name]

    def unknown_symbols(self, expr):
        """Quantity/parameter symbols in ``expr`` that have no value yet (x, y excluded)."""
        expr = self.evaluate(expr)
        return {s for s in getattr(expr, "free_symbols", set()) if s not in (X, Y)}

    def evaluate(self, expr):
        if not self.values or not hasattr(expr, "subs"):
            return expr
        prev = None
        cur = expr
        for _ in range(6):
            if cur == prev:
                break
            prev, cur = cur, cur.xreplace(self.values)
        return sp.simplify(cur) if cur != expr else cur

    def is_determined(self, expr):
        return not self.unknown_symbols(expr)

    # ---------------------------------------------------------- constraints
    def add_eq(self, expr, source):
        expr = sp.sympify(expr)
        if expr == 0:
            return False
        for c in self.constraints:       # cheap duplicate test (e == 0 and -e == 0 are one equation)
            if c.kind == "eq" and (c.expr == expr or sp.expand(c.expr - expr) == 0
                                   or sp.expand(c.expr + expr) == 0):
                return False
        self.constraints.append(Constraint("eq", expr, source))
        return True

    def add_rel(self, rel, source, kind="ineq"):
        if rel is sp.true:
            return False
        for c in self.constraints:
            if c.kind == kind and c.expr == rel:
                return False
        self.constraints.append(Constraint(kind, rel, source))
        return True

    def add_or(self, branches, source):
        """Disjunction: list of branches, each a list of sympy relations (Eq/Ne/Gt ...)."""
        key = tuple(tuple(str(r) for r in br) for br in branches)
        for c in self.constraints:
            if c.kind == "or" and c.source == source and tuple(tuple(str(r) for r in br) for br in c.expr) == key:
                return False
        self.constraints.append(Constraint("or", [list(br) for br in branches], source))
        return True

    def equations(self):
        return [c for c in self.constraints if c.kind == "eq"]

    def inequalities(self):
        return [c for c in self.constraints if c.kind in ("ineq", "ne")]

    # ------------------------------------------------------------ relations
    def add_relation(self, kind, args, source, **data):
        args = tuple(self.find(a) if isinstance(a, str) else a for a in args)
        for r in self.relations:
            if r.kind == kind and tuple(self.find(a) if isinstance(a, str) else a for a in r.args) == args:
                return r
        rel = Relation(kind, args, source, data)
        self.relations.append(rel)
        return rel

    def relations_of(self, kind, *args):
        out = []
        for r in self.relations:
            if r.kind != kind:
                continue
            rargs = tuple(self.find(a) if isinstance(a, str) else a for a in r.args)
            if all(a is None or (i < len(rargs) and rargs[i] == self.find(a)) for i, a in enumerate(args)):
                out.append(r)
        return out

    # ---------------------------------------------------------------- misc
    def equation_of(self, obj_id):
        obj = self.get(obj_id)
        return None if obj is None else obj.attrs.get("equation")

    def copy(self):
        return deepcopy(self)

    def summary(self):
        lines = []
        for o in self.objects.values():
            extra = []
            if "equation" in o.attrs:
                extra.append(f"eq: {sp.Eq(o.attrs['equation'], 0)}")
            if "frame" in o.attrs:
                extra.append(f"frame: {o.attrs['frame']}")
            if o.members:
                extra.append(f"members: {o.members}")
            lines.append(f"{o.id}: {o.type} {'; '.join(extra)}")
        for r in self.relations:
            lines.append(f"rel {r.kind}{r.args}")
        for c in self.constraints:
            lines.append(f"{c.kind}: {c.expr}  <{c.source}>")
        for s, v in self.values.items():
            lines.append(f"value {s} = {v}")
        return "\n".join(lines)
