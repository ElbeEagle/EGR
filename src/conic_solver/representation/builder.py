"""Procedure 1: formal input -> initial problem representation R_0.

Only stated conditions are recorded.  Each sentence is interpreted by the
class of its head operator (see lang.vocabulary); a sentence that cannot be
interpreted is kept in ``rep.opaque`` instead of raising, so parsing never
blocks solving and the gap can be measured.
"""
from __future__ import annotations

import sympy as sp

from ..lang.parser import parse_problem
from ..lang.terms import AndT, App, ListT, Num, Rel, SetT, Sym, TupT
from ..lang.vocabulary import CURVE_TYPES, OBJECT_OPS, RELATION_OPS, SCALAR_TYPES
from .model import Representation, X, Y

PM = sp.Symbol("pm__", real=True)

SET_VALUED = {
    # op: curve types for which the result is a set of objects
    "Focus": {"Ellipse", "Hyperbola", "ConicSection", "Curve"},
    "Vertex": {"Ellipse", "Hyperbola", "ConicSection", "Curve"},
    "Directrix": {"Ellipse", "Hyperbola", "ConicSection", "Curve"},
    "Asymptote": {"Hyperbola", "ConicSection", "Curve"},
}
SET_MEMBER_OF = {
    "LeftFocus": "Focus", "RightFocus": "Focus", "UpperFocus": "Focus", "LowerFocus": "Focus",
    "LeftVertex": "Vertex", "RightVertex": "Vertex", "UpperVertex": "Vertex", "LowerVertex": "Vertex",
    "LeftDirectrix": "Directrix", "RightDirectrix": "Directrix",
}
UNORDERED_OPS = {"LineOf", "LineSegmentOf", "Intersection", "TriangleOf", "InterceptChord"}
# definitional values of curve-derived terms (not theorems): term -> (attr, factor)
DEFINITIONAL = {
    "FocalLength": ("c", 2), "HalfFocalLength": ("c", 1),
}
AXIS_SEGMENTS = {"MajorAxis": ("a", 2), "RealAxis": ("a", 2), "MinorAxis": ("b", 2), "ImageinaryAxis": ("b", 2)}


class NotInterpretable(ValueError):
    pass


class VecLin:
    """Linear combination of vectors ``VectorOf(A,B)`` (object id -> coefficient)."""

    def __init__(self, terms=None):
        self.terms = {k: v for k, v in (terms or {}).items() if v != 0}

    def _lift(self, other):
        if isinstance(other, VecLin):
            return other
        if other == 0:
            return VecLin()
        raise NotInterpretable("vector combined with scalar")

    def __add__(self, other):
        other = self._lift(other)
        out = dict(self.terms)
        for k, v in other.terms.items():
            out[k] = out.get(k, 0) + v
        return VecLin(out)

    __radd__ = __add__

    def __neg__(self):
        return VecLin({k: -v for k, v in self.terms.items()})

    def __sub__(self, other):
        return self + (-self._lift(other))

    def __rsub__(self, other):
        return self._lift(other) - self

    def __mul__(self, other):
        if isinstance(other, VecLin):
            raise NotInterpretable("vector times vector")
        return VecLin({k: v * other for k, v in self.terms.items()})

    __rmul__ = __mul__

    def __truediv__(self, other):
        return self * (1 / sp.sympify(other))

    def components(self, rep):
        cx = cy = sp.Integer(0)
        for key, coeff in self.terms.items():
            start, end = rep.get(key).attrs["role"][1]
            cx += coeff * (rep.quantity(end, "x") - rep.quantity(start, "x"))
            cy += coeff * (rep.quantity(end, "y") - rep.quantity(start, "y"))
        return cx, cy


class Builder:
    def __init__(self, rep: Representation):
        self.rep = rep
        self.object_names = set()

    # ------------------------------------------------------------ objects
    def declare(self, name, otype, source):
        rep = self.rep
        if otype in SCALAR_TYPES:
            rep.param(name)
            return
        if otype in ("Axis", "axis"):
            rep.add_object(name, "Line", source=source)
            self.object_names.add(name)
            return
        kind = "Point" if otype == "Origin" else otype
        obj = rep.add_object(name, kind, source=source)
        self.object_names.add(name)
        if otype == "Origin":
            obj.attrs["origin"] = True
            rep.add_eq(rep.quantity(name, "x"), "type:Origin")
            rep.add_eq(rep.quantity(name, "y"), "type:Origin")

    def builtin(self, name):
        rep = self.rep
        if name in ("xAxis", "yAxis") and rep.get(name) is None:
            obj = rep.add_object(name, "Line", source="type:axis")
            obj.attrs["equation"] = Y if name == "xAxis" else X
            obj.attrs["axis_line"] = name
            self.object_names.add(name)
        if name in ("axis", "Axis") and rep.get("axis") is None:
            rep.add_object("axis", "Line", source="type:axis").attrs["any_axis"] = True
            self.object_names.add("axis")

    def is_object_term(self, term):
        if isinstance(term, Sym):
            self.builtin(term.name)
            return term.name in self.object_names or self.rep.find(term.name) in self.rep.objects
        if isinstance(term, App):
            return term.op in OBJECT_OPS or term.op == "OneOf"
        if isinstance(term, SetT):
            return all(self.is_object_term(t) for t in term.items)
        return False

    def curve_type(self, oid):
        obj = self.rep.get(oid)
        return obj.type if obj else "Unknown"

    def object_of(self, term, source):
        rep = self.rep
        if isinstance(term, Sym):
            self.builtin(term.name)
            if term.name in self.object_names or rep.find(term.name) in rep.objects:
                return rep.find(term.name)
            if term.name[:1].isupper() and term.name not in ("True", "False", "E"):
                rep.add_object(term.name, "Curve", source=f"implicit:{source}")
                self.object_names.add(term.name)
                return term.name
            raise NotInterpretable(f"not an object: {term.name}")
        if not isinstance(term, App):
            raise NotInterpretable(f"not an object term: {term}")
        if term.op == "OneOf":
            group = self.object_of(term.args[0], source)
            gobj = rep.get(group)
            if not gobj.type.endswith("Set") and (gobj.attrs.get("role") or ("",))[0] == "TangentOfPoint":
                return group          # one tangent line written as OneOf(...) is that line
            member_type = gobj.attrs.get("member_type", "Point")
            mid = rep.fresh(f"OneOf({group})")
            rep.add_object(mid, member_type, term=f"OneOf({group})", source=source)
            self.add_member(group, mid)
            return mid
        if term.op not in OBJECT_OPS:
            raise NotInterpretable(f"operator {term.op} does not build an object")
        if term.op == "InterceptChord" and len(term.args) == 2:
            return self.intercept_chord(term, source)
        if term.op == "OverlappingLine" and len(term.args) == 1:
            inner = self.object_of(term.args[0], source)
            role = rep.get(inner).attrs.get("role")
            if role and role[0] == "LineSegmentOf":       # the line of a segment PQ is LineOf(P, Q)
                return self.object_of(App("LineOf", tuple(Sym(a) for a in role[1])), source)
        args = [self.object_of(a, source) for a in term.args]
        key_args = sorted(args) if term.op in UNORDERED_OPS else args
        key = f"{term.op}({','.join(key_args)})"
        existing = rep.find(key)
        if existing in rep.objects:
            return existing
        otype = OBJECT_OPS[term.op]
        base = args[0] if args else None
        ctype = self.curve_type(base) if base else None
        if term.op in SET_VALUED and ctype in SET_VALUED[term.op]:
            member_type = "Line" if otype == "Line" else "Point"
            obj = rep.add_object(key, member_type + "Set", term=key, source=source)
            obj.attrs["member_type"] = member_type
            obj.attrs["role"] = (term.op, base)
            return key
        if term.op in ("Intersection", "Endpoint"):
            obj = rep.add_object(key, "PointSet", term=key, source=source)
            obj.attrs["member_type"] = "Point"
            obj.attrs["role"] = (term.op, tuple(args))
            return key
        obj = rep.add_object(key, otype, term=key, source=source)
        obj.attrs["role"] = (term.op, tuple(args))
        if term.op in SET_MEMBER_OF and base is not None:
            group = self.object_of(App(SET_MEMBER_OF[term.op], (term.args[0],)), source)
            if rep.get(group).type.endswith("Set"):
                self.add_member(group, key)
        if term.op in ("LineSegmentOf", "LineOf") and len(args) == 2:
            for a in args:
                rep.add_relation("on", (a, key), source)
        if term.op == "TangentOfPoint" and len(args) == 2:
            # "the tangent at P" or "a tangent through P": P is only a candidate tangent
            # point until resolve_tangents() / the patterns settle it (D4 of P2-D)
            rep.add_relation("on", (args[0], key), source)
            rel = rep.add_relation("tangent", (key, args[1]), source)
            rel.data.setdefault("via", args[0])
            if "point" not in rel.data:
                rel.data.update(point=args[0], point_status="unverified")
        if term.op == "TangentPoint" and len(args) == 2:
            line, curve = args
            rep.add_relation("on", (key, line), source)
            rep.add_relation("on", (key, curve), source)
            rel = rep.add_relation("tangent", (line, curve), source)
            rel.data.update(point=key, point_status="stated")
        return key

    def intersection_pair(self, line_term, curve_term, source):
        """Intersection(line, curve) as a set with (at least) two member points."""
        group = self.object_of(App("Intersection", (line_term, curve_term)), source)
        gobj = self.rep.get(group)
        while len(gobj.members) < 2:
            mid = self.rep.fresh(f"Member({group})")
            self.rep.add_object(mid, "Point", term=f"OneOf({group})", source=source)
            self.add_member(group, mid)
        return group

    def intercept_chord(self, term, source):
        """InterceptChord(l, G): the segment joining the two intersection points."""
        group = self.intersection_pair(term.args[0], term.args[1], source)
        p, q = (self.rep.find(m) for m in self.rep.get(group).members[:2])
        seg = self.object_of(App("LineSegmentOf", (Sym(p), Sym(q))), source)
        self.rep.get(seg).attrs["chord_of"] = group
        return seg

    def unify_two_point_lines(self):
        """LineOf(P, Q) is the line l when P and Q are known distinct points on l.

        Distinct means: two members of one intersection set, or a stated
        ``distinct`` relation.  This is the meaning of LineOf in the language,
        not a derivation; it lets a chord's line and the named line share facts.
        """
        rep = self.rep
        distinct = set()
        for obj in list(rep.objects.values()):
            if obj.type.endswith("Set") and len(obj.members) >= 2:
                ms = [rep.find(m) for m in obj.members]
                distinct |= {frozenset((a, c)) for a in ms for c in ms if a != c}
        for r in rep.relations_of("distinct"):
            distinct.add(frozenset(rep.find(a) for a in r.args))
        for obj in list(rep.objects.values()):
            role = obj.attrs.get("role")
            if obj.id not in rep.objects or obj.type != "Line" or not role or role[0] != "LineOf":
                continue
            p, q = (rep.find(a) for a in role[1])
            if frozenset((p, q)) not in distinct:
                continue
            on_p = {rep.find(r.args[1]) for r in rep.relations_of("on", p)}
            on_q = {rep.find(r.args[1]) for r in rep.relations_of("on", q)}
            for other in sorted(on_p & on_q):
                o = rep.get(other)
                if other != rep.find(obj.id) and o is not None and o.type == "Line":
                    self.merge(other, obj.id, "def:LineOf")
                    break

    def midpoints_on_lines(self):
        """The midpoint of PQ lies on segment PQ and on every line through P and Q."""
        rep = self.rep
        for obj in list(rep.objects.values()):
            role = obj.attrs.get("role")
            if obj.type != "Point" or not role or role[0] != "MidPoint":
                continue
            seg = rep.get(role[1][0])
            srole = seg.attrs.get("role") if seg else None
            if not srole or srole[0] != "LineSegmentOf":
                continue
            p, q = (rep.find(a) for a in srole[1])
            if p == q:
                continue
            rep.add_relation("on", (obj.id, seg.id), "def:MidPoint")
            on_p = {rep.find(r.args[1]) for r in rep.relations_of("on", p)}
            on_q = {rep.find(r.args[1]) for r in rep.relations_of("on", q)}
            for line in sorted(on_p & on_q):
                lo = rep.get(line)
                if lo is not None and lo.type == "Line":
                    rep.add_relation("on", (obj.id, line), "def:MidPoint")

    def chord_endpoints(self, seg, source):
        """A declared segment used as a chord but given without endpoints: name them.

        The segment is merged with LineSegmentOf(P, Q) for two anonymous points, and
        an existing OverlappingLine(seg) becomes LineOf(P, Q)."""
        rep = self.rep
        p, q = (rep.fresh(f"End({seg})") for _ in range(2))
        for m in (p, q):
            rep.add_object(m, "Point", term=f"Endpoint({seg})", source=source)
        keyed = self.object_of(App("LineSegmentOf", (Sym(p), Sym(q))), source)
        seg = self.merge(seg, keyed, source)
        rep.get(seg).attrs["role"] = ("LineSegmentOf", tuple(sorted((p, q))))
        overlap = rep.find(f"OverlappingLine({seg})")
        if overlap in rep.objects:
            self.merge(self.object_of(App("LineOf", (Sym(p), Sym(q))), source), overlap, source)
        return rep.get(seg).attrs["role"]

    def add_member(self, group, member):
        rep = self.rep
        gobj = rep.get(group)
        member = rep.find(member)
        if member not in [rep.find(m) for m in gobj.members]:
            gobj.members.append(member)
        role = gobj.attrs.get("role")
        if role and role[0] == "Intersection":
            for curve in role[1]:
                rep.add_relation("on", (member, curve), "def:Intersection")

    def promote_set(self, oid):
        """Turn a single-object term into a set (e.g. two tangents from an outside point)."""
        obj = self.rep.get(oid)
        if not obj.type.endswith("Set"):
            obj.attrs["member_type"] = obj.type
            obj.type = obj.type + "Set"
        return obj

    def merge(self, a, b, source):
        rep = self.rep
        a, b = rep.find(a), rep.find(b)
        if a == b:
            return a
        oa, ob = rep.objects[a], rep.objects[b]
        # keep the declared (named) object as representative
        keep, drop = (b, a) if (oa.term and not ob.term) else (a, b)
        ok, od = rep.objects[keep], rep.objects[drop]
        if ok.type in ("Curve", "ConicSection", "Unknown", "Point") and od.type not in ("Curve", "ConicSection", "Unknown", "Point"):
            ok.type = od.type
        for m in od.members:
            if m not in ok.members:
                ok.members.append(m)
        for k, v in od.attrs.items():
            ok.attrs.setdefault(k, v)
        ok.sources.extend(od.sources + [source])
        rep.alias[drop] = keep
        del rep.objects[drop]
        # move quantities
        for (oid, attr), sym in list(rep.quantities.items()):
            if oid == drop:
                del rep.quantities[(oid, attr)]
                if (keep, attr) in rep.quantities:
                    rep.add_eq(sym - rep.quantities[(keep, attr)], source)
                    rep.quantities[(drop + "~", attr)] = sym
                else:
                    rep.quantities[(keep, attr)] = sym
                rep.qinfo[sym] = (keep, attr)
        return keep

    def assign_members(self, group, items, source):
        rep = self.rep
        gobj = rep.get(group)
        if not gobj.type.endswith("Set"):
            if len(items) == 1:
                return self.merge(group, items[0], source)
            self.promote_set(group)
        for item in items:
            self.add_member(group, item)
        gobj.attrs["complete"] = True
        if gobj.attrs.get("role", ("",))[0] in ("Focus", "Vertex", "Directrix", "Asymptote") and len(items) == 2:
            rep.add_relation("distinct", tuple(sorted(items)), source)

    # ------------------------------------------------------------- values
    def value(self, term, source):
        rep = self.rep
        if isinstance(term, Num):
            return term.sympy()
        if isinstance(term, Sym):
            name = term.name
            if name == "pi":
                return sp.pi
            if name == "x":
                return X
            if name == "y":
                return Y
            if name == "pm":
                return PM
            if name in ("True", "False"):
                return sp.true if name == "True" else sp.false
            if name in self.object_names or rep.find(name) in rep.objects:
                raise NotInterpretable(f"object {name} used as a value")
            return rep.param(name)
        if isinstance(term, App):
            op, args = term.op, term.args
            if op in ("+", "-", "*", "/", "^"):
                a, b = (self.value(t, source) for t in args)
                if op == "+":
                    return a + b
                if op == "-":
                    return a - b
                if op == "*":
                    return a * b
                if op == "/":
                    return a / b
                return a ** b
            if op == "neg":
                return -self.value(args[0], source)
            if op == "VectorOf":
                return VecLin({self.object_of(term, source): sp.Integer(1)})
            if op in ("LineSegmentOf", "InterceptChord"):
                return self.length(term, source)
            if op == "sqrt":
                return sp.sqrt(self.value(args[0], source))
            if op == "Abs":
                inner = args[0]
                if isinstance(inner, App) and inner.op in ("LineSegmentOf", "VectorOf", "InterceptChord"):
                    return self.length(inner, source)
                if isinstance(inner, Sym) and self.is_object_term(inner):
                    return self.length(inner, source)
                return sp.Abs(self.value(inner, source))
            if op in ("Sin", "Cos", "Tan", "ln", "lg"):
                v = self.value(args[0], source)
                return {"Sin": sp.sin, "Cos": sp.cos, "Tan": sp.tan, "ln": sp.log,
                        "lg": lambda t: sp.log(t, 10)}[op](v)
            if op == "ApplyUnit":
                v = self.value(args[0], source)
                unit = args[1].name if isinstance(args[1], Sym) else ""
                return v * sp.pi / 180 if unit == "degree" else v
            return self.attribute(term, source)
        raise NotInterpretable(f"not a value: {term}")

    def length(self, term, source):
        if isinstance(term, App) and term.op == "VectorOf":
            a, b = (self.object_of(t, source) for t in term.args)
            term = App("LineSegmentOf", term.args)
        if isinstance(term, App) and term.op in AXIS_SEGMENTS:
            curve = self.object_of(term.args[0], source)
            attr, factor = AXIS_SEGMENTS[term.op]
            return factor * self.rep.quantity(curve, attr)
        seg = self.object_of(term, source)
        return self.rep.quantity(seg, "len")

    def attribute(self, term, source):
        rep = self.rep
        op, args = term.op, term.args
        if op == "Eccentricity":
            return rep.quantity(self.object_of(args[0], source), "e")
        if op in DEFINITIONAL:
            attr, factor = DEFINITIONAL[op]
            return factor * rep.quantity(self.object_of(args[0], source), attr)
        if op == "Radius":
            return rep.quantity(self.object_of(args[0], source), "r")
        if op == "Length":
            return self.length(args[0], source)
        if op == "Distance":
            a, b = (self.object_of(t, source) for t in args)
            ta, tb = rep.get(a).type, rep.get(b).type
            if ta == "Point" and tb == "Point":
                return self.length(App("LineSegmentOf", args), source)
            key = f"Distance({a},{b})"
            rep.add_object(key, "Measure", term=key, source=source).attrs["role"] = ("Distance", (a, b))
            return rep.quantity(key, "dist")
        if op in ("XCoordinate", "YCoordinate"):
            return rep.quantity(self.object_of(args[0], source), "x" if op == "XCoordinate" else "y")
        if op == "Slope":
            target = args[0]
            if isinstance(target, App) and target.op in ("LineSegmentOf", "VectorOf"):
                target = App("LineOf", target.args)
            return rep.quantity(self.object_of(target, source), "slope")
        if op == "Inclination":
            return rep.quantity(self.object_of(args[0], source), "inclination")
        if op == "Intercept":
            line = self.object_of(args[0], source)
            axis = args[1].name if len(args) > 1 and isinstance(args[1], Sym) else "yAxis"
            return rep.quantity(line, "intercept_x" if axis == "xAxis" else "intercept_y")
        if op in ("Area", "Perimeter"):
            tri = self.object_of(args[0], source)
            q = rep.quantity(tri, op.lower())
            role = rep.get(tri).attrs.get("role")
            if op == "Perimeter" and role and role[0] == "TriangleOf" and len(role[1]) == 3:
                a, b, c = role[1]          # by definition: the sum of the three sides
                sides = [self.length(App("LineSegmentOf", (Sym(u), Sym(v))), source) for u, v in ((a, b), (b, c), (c, a))]
                rep.add_eq(q - sum(sides), "def:Perimeter")
            return q
        if op == "AngleOf":
            ids = [self.object_of(t, source) for t in args]
            if len(ids) == 3:
                key = f"Angle({','.join(sorted([ids[0], ids[2]])[:1] + [ids[1]] + sorted([ids[0], ids[2]])[1:])})"
            else:
                key = f"Angle({','.join(sorted(ids))})"
            rep.add_object(key, "Angle", term=key, source=source).attrs["role"] = ("AngleOf", tuple(ids))
            return rep.quantity(key, "angle")
        if op == "DotProduct":
            u, v = (self.value(t, source) for t in args)
            if not (isinstance(u, VecLin) and isinstance(v, VecLin)):
                raise NotInterpretable("dot product of non-vectors")
            total = sp.Integer(0)
            for ku, cu in u.terms.items():
                for kv, cv in v.terms.items():
                    ids = sorted((ku, kv))
                    key = f"Dot({','.join(ids)})"
                    rep.add_object(key, "Measure", term=key, source=source).attrs["role"] = ("DotProduct", tuple(ids))
                    total += cu * cv * rep.quantity(key, "dot")
            return total
        if op == "NumIntersection":
            ids = sorted(self.object_of(t, source) for t in args)
            key = f"Count({','.join(ids)})"
            rep.add_object(key, "Measure", term=key, source=source).attrs["role"] = ("NumIntersection", tuple(ids))
            return rep.quantity(key, "count")
        if op in OBJECT_OPS and OBJECT_OPS[op] == "Vector":
            raise NotInterpretable("vector used as scalar")
        if op in AXIS_SEGMENTS:              # a bare axis segment used as a value means its length
            return self.length(term, source)
        raise NotInterpretable(f"unsupported value operator {op}")

    def equation(self, term, source):
        """Equation term -> (list of expr==0 alternatives, domain relations)."""
        domain = []
        if isinstance(term, App) and term.op == "And":
            term = AndT(term.args)
        if isinstance(term, AndT):
            eqs = [t for t in term.items if isinstance(t, Rel) and t.op == "="]
            rest = [t for t in term.items if t not in eqs]
            if len(eqs) != 1:
                raise NotInterpretable("equation with several '=' parts")
            for r in rest:
                domain.append(self.relation_value(r, source))
            term = eqs[0]
        if not (isinstance(term, Rel) and term.op == "="):
            raise NotInterpretable(f"not an equation: {term}")
        expr = sp.expand(self.value(term.lhs, source) - self.value(term.rhs, source))
        if expr.has(PM):
            return [sp.expand(expr.subs(PM, 1)), sp.expand(expr.subs(PM, -1))], domain
        return [expr], domain

    def relation_value(self, term, source):
        if isinstance(term, Rel):
            a, b = self.value(term.lhs, source), self.value(term.rhs, source)
            return {"=": sp.Eq, "!=": sp.Ne, "<": sp.Lt, ">": sp.Gt, "<=": sp.Le, ">=": sp.Ge}[term.op](a, b)
        raise NotInterpretable(f"not a relation: {term}")

    # -------------------------------------------------------------- facts
    def fact(self, term, source):
        rep = self.rep
        if isinstance(term, AndT):
            for item in term.items:
                self.fact(item, source)
            return
        if isinstance(term, Rel):
            if term.op == "=":
                return self.equality(term.lhs, term.rhs, source)
            rel = self.relation_value(term, source)
            rep.add_rel(rel, source, "ne" if term.op == "!=" else "ineq")
            return
        if isinstance(term, App) and (term.op in RELATION_OPS or (term.op == "OverlappingLine" and len(term.args) == 2)):
            return self.predicate(term, source)
        raise NotInterpretable(f"unsupported fact form {term.op if isinstance(term, App) else type(term).__name__}")

    def equality(self, lhs, rhs, source):
        rep = self.rep
        if isinstance(lhs, App) and lhs.op == "Expression":
            target = lhs.args[0]
            eqs, domain = self.equation(rhs, source)
            obj = self.object_of(target, source)
            gobj = rep.get(obj)
            if gobj.type.endswith("Set"):
                for e in eqs:
                    mid = rep.fresh(f"Member({obj})")
                    rep.add_object(mid, gobj.attrs.get("member_type", "Line"), term=f"OneOf({obj})", source=source)
                    rep.get(mid).attrs["equation"] = e
                    self.add_member(obj, mid)
                if len(eqs) == 2:
                    gobj.attrs["complete"] = True
                return
            if len(eqs) != 1:
                self.promote_set(obj)
                return self.equality(lhs, rhs, source)
            if "equation" in gobj.attrs and sp.simplify(gobj.attrs["equation"] - eqs[0]) != 0:
                gobj.attrs.setdefault("extra_equations", []).append(eqs[0])
            else:
                gobj.attrs["equation"] = eqs[0]
                gobj.attrs["equation_source"] = source
            if domain:
                gobj.attrs.setdefault("domain", []).extend(domain)
            return
        if isinstance(lhs, App) and lhs.op == "Coordinate" and isinstance(rhs, TupT) and len(rhs.items) == 2:
            obj = self.object_of(lhs.args[0], source)
            if rep.get(obj).type.endswith("Set"):
                mid = rep.fresh(f"Member({obj})")
                rep.add_object(mid, "Point", term=f"OneOf({obj})", source=source)
                self.add_member(obj, mid)
                obj = mid
            for attr, item in zip(("x", "y"), rhs.items):
                rep.add_eq(rep.quantity(obj, attr) - self.value(item, source), source)
            return
        if isinstance(lhs, App) and lhs.op == "Quadrant":
            obj = self.object_of(lhs.args[0], source)
            q = int(self.value(rhs, source))
            sx, sy = {1: (1, 1), 2: (-1, 1), 3: (-1, -1), 4: (1, -1)}[q]
            rep.add_rel(sp.Gt(sx * rep.quantity(obj, "x"), 0), source)
            rep.add_rel(sp.Gt(sy * rep.quantity(obj, "y"), 0), source)
            return
        if isinstance(lhs, App) and lhs.op in RELATION_OPS:
            if isinstance(rhs, Sym) and rhs.name == "True":
                return self.predicate(lhs, source)
            raise NotInterpretable("relation compared with non-True")
        if self.is_object_term(lhs) and (self.is_object_term(rhs) or isinstance(rhs, SetT)):
            left = self.object_of(lhs, source)
            if isinstance(rhs, SetT):
                items = [self.object_of(t, source) for t in rhs.items]
                return self.assign_members(left, items, source)
            right = self.object_of(rhs, source)
            lo, ro = rep.get(left), rep.get(right)
            if lo.type.endswith("Set") and not ro.type.endswith("Set"):
                self.add_member(left, right)
                return
            if ro.type.endswith("Set") and not lo.type.endswith("Set"):
                self.add_member(right, left)
                return
            if lo.type.endswith("Set") and ro.type.endswith("Set"):
                rep.add_relation("same_set", tuple(sorted((left, right))), source)
            self.merge(left, right, source)
            return
        if isinstance(lhs, App) and lhs.op in ("Max", "Min", "Range", "WhenMax", "WhenMin"):
            raise NotInterpretable("batch2: optimisation/range condition")
        if isinstance(rhs, (TupT, ListT)) or isinstance(lhs, (TupT, ListT)):
            raise NotInterpretable("tuple/interval equality")
        diff = self.value(lhs, source) - self.value(rhs, source)
        if isinstance(diff, VecLin):
            for comp in diff.components(rep):
                rep.add_eq(sp.expand(comp), source)
            return
        rep.add_eq(sp.expand(diff), source)

    def predicate(self, term, source):
        rep = self.rep
        op, args = term.op, term.args
        if op == "Negation":
            inner = args[0]
            if isinstance(inner, Rel) and inner.op == "=":
                if self.is_object_term(inner.lhs) and self.is_object_term(inner.rhs):
                    a, b = self.object_of(inner.lhs, source), self.object_of(inner.rhs, source)
                    rep.add_relation("distinct", tuple(sorted((a, b))), source)
                    return
                rep.add_rel(sp.Ne(self.value(inner.lhs, source), self.value(inner.rhs, source)), source, "ne")
                return
            if isinstance(inner, Rel):
                rel = self.relation_value(inner, source)
                rep.add_rel(sp.Not(rel).simplify() if hasattr(sp.Not(rel), "simplify") else sp.Not(rel), source)
                return
            if isinstance(inner, App) and inner.op in RELATION_OPS | {"OverlappingLine"}:
                kinds_before = len(rep.relations)
                self.predicate(inner, source)
                for rel in rep.relations[kinds_before:]:
                    rel.kind = "not_" + rel.kind
                return
            raise NotInterpretable("negated predicate")
        if op == "InterReciprocal":
            a, b = (self.value(t, source) for t in args)
            rep.add_eq(a * b - 1, source)
            return
        if op == "In" and self.is_object_term(args[0]):
            a, b = self.object_of(args[0], source), self.object_of(args[1], source)
            if rep.get(b).type.endswith("Set"):
                self.add_member(b, a)
            else:
                rep.add_relation("on", (a, b), source)
            return
        if op == "OverlappingLine":
            a, b = (self.object_of(t, source) for t in args)
            rep.add_relation("overlap", (a, b), source)
            return
        if op == "In":
            v = self.value(args[0], source)
            iv = args[1]
            if isinstance(iv, (TupT, ListT)) and len(iv.items) == 2:
                lo, hi = (self.value(t, source) for t in iv.items)
                closed = isinstance(iv, ListT)
                lo_c = hi_c = closed
            elif isinstance(iv, App) and iv.op in ("IntervalOC", "IntervalCO"):
                lo, hi = (self.value(t, source) for t in iv.args)
                lo_c, hi_c = iv.op == "IntervalCO", iv.op == "IntervalOC"
            else:
                raise NotInterpretable("In() with non-interval")
            if lo not in (-sp.oo,):
                rep.add_rel((sp.Ge if lo_c else sp.Gt)(v, lo), source)
            if hi not in (sp.oo,):
                rep.add_rel((sp.Le if hi_c else sp.Lt)(v, hi), source)
            return
        objs = tuple(self.object_of(t, source) for t in args)
        if op == "IsChordOf" and len(objs) == 2:
            role = rep.get(objs[0]).attrs.get("role")
            if role is None and rep.get(objs[0]).type == "LineSegment":
                role = self.chord_endpoints(objs[0], source)
            if role and role[0] == "LineSegmentOf":
                a, b = role[1]
                line = self.object_of(App("LineOf", (Sym(a), Sym(b))), source)
                group = self.object_of(App("Intersection", (Sym(line), args[1])), source)
                for m in (a, b):
                    self.add_member(group, m)
        kind = {"PointOnCurve": "on", "IsPerpendicular": "perpendicular", "IsParallel": "parallel",
                "IsTangent": "tangent", "IsChordOf": "chord", "IsDiameter": "diameter",
                "IsIntersect": "intersect", "IsOutTangent": "out_tangent", "IsInTangent": "in_tangent",
                "IsInscribedCircle": "inscribed", "IsCircumCircle": "circumscribed",
                "Between": "between"}[op]
        rep.add_relation(kind, objs, source)
        if op == "IsDiameter" and len(objs) == 2:
            self.diameter(objs[0], objs[1], source)

    # ------------------------------------------------- feet of perpendiculars
    def _asymptote_set(self, oid):
        obj = self.rep.get(oid)
        role = obj.attrs.get("role") if obj else None
        return obj is not None and obj.type == "LineSet" and bool(role) and role[0] == "Asymptote"

    def _anonymous_members(self, group):
        rep = self.rep
        return [rep.find(m) for m in rep.get(group).members if (rep.get(m).term or "").startswith("OneOf(")]

    def _perpendicular(self, a, b):
        return bool(self.rep.relations_of("perpendicular", a, b) or self.rep.relations_of("perpendicular", b, a))

    def _asymptote_member(self, group, line, source):
        """The asymptote of ``group`` perpendicular to ``line`` (R2 of P2-E).

        Used only when the set names no member: an anonymous member already
        perpendicular to ``line`` is that asymptote, otherwise one is created.  The
        two asymptotes of a hyperbola are not parallel, so one line is perpendicular
        to at most one of them.  Returns None when the set has named members (which
        one is meant is then a choice, left open).
        """
        rep = self.rep
        gobj = rep.get(group)
        if any(not (rep.get(m).term or "").startswith("OneOf(") for m in gobj.members):
            return None
        for m in self._anonymous_members(group):
            if self._perpendicular(line, m):
                return m
        if len(gobj.members) >= 2:
            return None
        mid = rep.fresh(f"OneOf({group})")
        rep.add_object(mid, "Line", term=f"OneOf({group})", source=source)
        self.add_member(group, mid)
        return mid

    def resolve_feet(self):
        """Feet of perpendiculars and the asymptote they lie on (R1, R2 of P2-E).

        R1 (definition of the foot): ``FootPoint(l, m) = M`` means M lies on l and
        on m, and l is perpendicular to m.
        R2 (the two asymptotes of a hyperbola are not parallel): anonymous members
        ``OneOf(Asymptote(G))`` perpendicular to the same line are one asymptote and
        are merged; a relation with the asymptote set itself (``IsPerpendicular(L,
        Asymptote(G))``, ``FootPoint(L, Asymptote(G))``) is read with that member.
        """
        rep = self.rep
        # R2 for relations stated with the set: perpendicular(L, Asymptote(G))
        for rel in list(rep.relations_of("perpendicular")):
            a, b = (rep.find(t) for t in rel.args[:2])
            for line, group in ((a, b), (b, a)):
                if self._asymptote_set(group) and not rep.get(line).type.endswith("Set"):
                    m = self._asymptote_member(group, line, rel.source)
                    if m is not None:
                        rep.add_relation("perpendicular", (line, m), rel.source)
        for obj in sorted(rep.objects.values(), key=lambda o: o.id):
            role = obj.attrs.get("role")
            if obj.type != "Point" or not role or role[0] != "FootPoint" or len(role[1]) != 2:
                continue
            src = (obj.sources or ["def:FootPoint"])[0]
            l, m = (rep.find(t) for t in role[1])
            if self._asymptote_set(m) and not self._asymptote_set(l):
                m = self._asymptote_member(m, l, src) or m
            elif self._asymptote_set(l) and not self._asymptote_set(m):
                l = self._asymptote_member(l, m, src) or l
            for line in (l, m):
                if not rep.get(line).type.endswith("Set"):
                    rep.add_relation("on", (obj.id, line), "def:FootPoint")
            if not (rep.get(l).type.endswith("Set") or rep.get(m).type.endswith("Set")) and not self._perpendicular(l, m):
                rep.add_relation("perpendicular", (l, m), "def:FootPoint")
        # R2: anonymous asymptotes perpendicular to one line are the same asymptote
        for group in sorted(o.id for o in rep.objects.values() if self._asymptote_set(o.id)):
            anon = self._anonymous_members(group)
            for rel in list(rep.relations_of("perpendicular")):
                a, b = (rep.find(t) for t in rel.args[:2])
                line = b if a in anon else a if b in anon else None
                if line is None or line in anon:
                    continue
                same = [x for x in self._anonymous_members(group) if self._perpendicular(line, x)]
                if len(same) >= 2:
                    keep = same[0]
                    for drop in same[1:]:
                        keep = self.merge(keep, drop, "def:Asymptote")
                    gobj = rep.get(group)
                    gobj.members = list(dict.fromkeys(rep.find(x) for x in gobj.members))

    def resolve_tangents(self):
        """Settle the tangent point of ``TangentOfPoint(P, G)`` where R_0 decides it (D4 of P2-D).

        Two tangents from P (a set of lines): P lies outside G; each member line is
        tangent to G and passes through P, with its own named tangent point if any.
        One tangent with P stated on G: P is the tangent point.  Otherwise the point
        stays a candidate, checked against coordinates when a pattern uses it
        (``common.tangent_point``).
        """
        rep = self.rep
        for rel in list(rep.relations_of("tangent")):
            via = rel.data.get("via")
            if via is None:
                continue
            line, curve = (rep.find(a) for a in rel.args[:2])
            lobj = rep.get(line)
            if lobj is None:
                continue
            if lobj.type.endswith("Set"):
                if rel.data.get("point_status") == "unverified":
                    rel.data.pop("point", None)
                    rel.data.pop("point_status", None)
                for m in lobj.members:
                    m = rep.find(m)
                    rep.add_relation("on", (via, m), rel.source)
                    rep.add_relation("tangent", (m, curve), rel.source).data.setdefault("via", via)
            elif rel.data.get("point_status") == "unverified" and rep.relations_of("on", rel.data["point"], curve):
                rel.data["point_status"] = "stated"

    def diameter(self, seg, circle, source):
        """PQ is a diameter of H: by definition its midpoint is the centre and |PQ| = 2r."""
        rep = self.rep
        role = rep.get(seg).attrs.get("role")
        if not role or role[0] != "LineSegmentOf" or rep.get(circle).type != "Circle":
            return
        centre = self.object_of(App("Center", (Sym(circle),)), source)
        mid = self.object_of(App("MidPoint", (Sym(seg),)), source)
        kept = self.merge(centre, mid, source)
        rep.get(kept).attrs["role"] = ("MidPoint", (seg,))   # "Center(H)" stays reachable as an alias
        rep.add_eq(2 * rep.quantity(circle, "r") - rep.quantity(seg, "len"), "def:Diameter")


def build(fact_expressions: str, query_expressions: str):
    """Build R_0 and the goal; returns (Representation, ParsedProblem)."""
    from .goal import parse_goal

    parsed = parse_problem(fact_expressions, query_expressions)
    rep = Representation()
    b = Builder(rep)
    for name, otype in parsed.declarations:
        b.declare(name, otype, f"type:{name}")
    for index, text, term in parsed.facts:
        source = f"given:{index}"
        snapshot = (len(rep.constraints), len(rep.relations))
        try:
            b.fact(term, source)
        except (NotInterpretable, TypeError, ValueError, KeyError, AttributeError, ZeroDivisionError) as exc:
            rep.opaque.append((source, text, f"{type(exc).__name__}: {exc}"))
            del rep.constraints[snapshot[0]:]
            del rep.relations[snapshot[1]:]
    for _, text, msg in parsed.errors:
        rep.opaque.append(("parse", text, msg))
    rep.goal = parse_goal(b, parsed.queries)
    b.resolve_feet()
    b.unify_two_point_lines()
    b.midpoints_on_lines()
    b.resolve_tangents()
    return rep, parsed
