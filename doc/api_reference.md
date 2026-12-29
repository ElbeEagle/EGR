# 接口参考（Conic-Solver 新核心 `src/conic_solver/`）

更新：2026-12-29（P2-G）。本文列出已开发的重要模块、入口函数、数据结构和约定，供开发新 TP 或修改核心时快速查找；不列内部辅助函数全集。模块职责与接入状态见 [project_structure.md](project_structure.md)；旧流程接口见 [api_reference_EGR.md](api_reference_EGR.md)。

## 1. 端到端流程

```text
parse_problem ──► build ──► initial(close) ──► apply_pattern × T ──► extract ──► matches
 (lang)          (R_0, Goal)  (engine)         (TP + 闭包，每步提交)    (只读)      (eval)
```

| 入口（导入路径） | 输入 → 输出 |
| --- | --- |
| `replay(facts, query, tps)`（`engine.replay`） | 形式化事实与查询字符串、TP ID 序列 → `Trace`。按顺序应用，每个 TP 取第一个可应用实例；答案就绪即停；最后用 `final=True` 读出。用于测试与诊断 |
| `search(facts, query, tps=None, max_depth=6, max_nodes=200, prior=None, time_budget=None, minimize_result=True)`（同上） | → `Trace`。有界搜索：`prior`（弱标注）只调整顺序，先标注贪心，再饱和，再 BFS；`max_nodes` 计新状态数；`time_budget` 为秒。任一途径找到的解都按实例最小化（单独预算为搜索预算的一半，至少 5 s）。**离线**轨迹构建与诊断用，不是正式求解器 |
| `initial(facts, query)`（同上） | → `(rep, conflict)`：构建 R₀ 并运行一次闭包 |
| `replay_steps(facts, query, steps, allow_params=False)`（同上） | 按记录的实例（TP＋模式＋绑定）精确重放；任一步未应用则 `status = failed`、`failed_at` 为其下标。`steps` 可以是 `Attempt` 或 `{tp, mode, binding}`。绑定枚举与状态不随 `PYTHONHASHSEED` 变化。搜索中的 `bind` 不修改状态，所以搜索看到的 R_t 与回放一致。求解时限按 CPU 时间计算，但在速度不同的核上结果仍可能不同（见 07 第 8.4 节） |
| `minimize(facts, query, trace, deadline=None)`（同上） | 按实例最小化：逐个删去实例，精确重放仍得到等价答案且无遗漏情形才保留；完成后 `trace.minimized = True`（删去任一步都到不了答案） |
| `python3 -m src.conic_solver.engine.replay --id N [--split train] [--tps ...]` | CLI：单题回放（给 `--tps`）或无先验搜索，打印步骤与比对结果 |

`Trace`：`status`（`solved` / `unresolved` / `unsupported_goal` / `conflict` / `failed`）、`minimized`、`failed_at`、`answer`（规范答案，见第 6 节）、`steps`（已应用的 `Attempt` 列表）、`rejections`（`(tp, [Attempt])`）、`rep`（终态 RM）。

## 2. 解析（`lang`）

| 接口 | 说明 |
| --- | --- |
| `parse_problem(facts, query)`（`lang.parser`） | → `ParsedProblem`：`declarations`（`(name, type)`）、`facts`（`(句号, 原文, Term)`）、`queries`、`errors`。解析失败不抛错，记入 `errors` |
| `parse_term(text)` | 单句 → `Term`；规范化 `^`→`**`、`=`→`==`、关键字参数名加 `_kw`、半开区间改写为 `IntervalOC`／`IntervalCO` |
| `lang.terms` | `Sym`、`Num`、`App(op, args)`、`Rel(op, lhs, rhs)`、`SetT`、`TupT`、`ListT`、`AndT`；`walk`、`operators` |
| `lang.vocabulary` | 算子分类表（对象构造／属性／关系／目标／函数／伪算子）与拼写别名（如 `TangentOnPoint` → `TangentOfPoint`） |

## 3. 问题表示（`representation`）

| 接口 | 说明 |
| --- | --- |
| `build(facts, query)`（`representation.builder`） | → `(Representation, ParsedProblem)`：Procedure 1。逐句解释为对象、关系、约束；不能解释的句子记入 `rep.opaque`（含原因），不抛错 |
| `parse_goal(builder, queries)`（`representation.goal`） | → `Goal(kind, raw, expr, target, reason, parts)`；`kind` ∈ value / equation / equation_set / coordinate / coordinate_set / multi / batch2 / unsupported；`first_batch` 为首版范围 |

**`Representation`（`representation.model`）主要字段**

| 字段 | 含义 |
| --- | --- |
| `objects` | id → `Obj(id, type, term, members, attrs, sources)`。`attrs` 常用键：`equation`（x、y 的多项式，`= 0`）、`frame`（标准式框架 dict）、`role`（构造方式，如 `("LineOf", (P, Q))`、`("MidPoint", (seg,))`、`("Elimination", (line, curve))`） |
| `quantities` / `qinfo` | `(obj, attr)` ↔ SymPy 符号 `attr[obj]`，如 `x[A]`、`a[G]`、`slope[l]`、`len[LineSegmentOf(A,B)]` |
| `params` | 题目参数名 → 符号（`m`、`a`、`p` 等）；与对象属性量严格区分，联系只经由等式 |
| `constraints` | `Constraint(kind, expr, source)`；`kind` ∈ `eq`（expr = 0）、`ineq`、`ne`、`or`（析取，分支列表） |
| `relations` | `Relation(kind, args, source, data)`；当前 kind：`on`、`tangent`、`parallel`、`perpendicular`、`intersect`、`distinct`、`overlap`、`same_set`、`chord`、`diameter`、`not_*` 等。`tangent` 的 `data`：`point`（切点或候选切点）、`point_status`（`stated`：`TangentPoint` 给出或已知在曲线上；`unverified`：`TangentOfPoint(P, G)` 的 P，使用时由 `common.tangent_point` 判定）、`via`（`TangentOfPoint` 中直线所过的点） |
| `values` / `candidates` | 已确定值；多个可行根（不选根） |
| `assumptions` | `(text, source)`；含 `MISSED_CASE` 的条目表示已证明遗漏了一个解 |
| `goal` / `goal_value` / `goal_readout` | 目标；闭包目标求值的结果；几组解在目标上无法区分时，按目标各部分记录的读数（值或方程，未知量不赋值） |
| `applied` | 已执行实例键与闭包内部标记（去重用） |
| `opaque` | 未能解释的事实 `(source, text, reason)` |

常用方法：`find`／`get`（别名解析）、`quantity(obj, attr)`（取或建量符号；`a b c p r e len dist area perimeter` 带正号假设，`len`、`dist` 非负；`lam`（TP 23 的共渐近线参数 λ）不带符号假设）、`has_quantity`、`param`、`evaluate(expr)`（代入已知值）、`is_determined`、`unknown_symbols`、`add_eq`／`add_rel`／`add_or`、`add_relation`／`relations_of(kind, *args)`、`equation_of`、`equations()`／`inequalities()`、`copy()`、`summary()`。

**表示语义（R₀ 中直接成立，不计为 TP；都是只定义量或对象含义的表示恒等式，见 06 闭包边界审计）**：向量等式按分量展开；直径的中点是圆心、长度为 2r；周长是三边长之和；单独出现的轴线段（如 `MinorAxis(G)`）作为数值时表示其长度；`IsChordOf(LineSegmentOf(A,B), G)` 建 `LineOf(A,B)` 与交点集合；无端点的已声明线段作弦时补匿名端点；`LineOf(P,Q)` 与过两已知不同点的直线合并；中点在弦所在直线上；`Intersection` 成员在两条曲线上。切线（`resolve_tangents`，P2-D D4）：`TangentPoint(l, G) = E` 给出切点；`TangentOfPoint(P, G)` 只记 P 为候选切点，P 已知在 G 上时认定为切点；值为两条直线的集合时 P 是外点，每条成员线记 `on(P, l_i)` 与 `tangent(l_i, G)`；单条的 `OneOf(TangentOfPoint(..))` 就是该直线。其中“判别不了时自由点按切点处理”是表示约定，会记录假设，不完全满足“永不出错”。

**垂足与渐近线成员（`resolve_feet`，P2-E 的 R1、R2；R₀ 构建规则，不进闭包）**：
- R1（垂足的定义）：`FootPoint(l, m) = M` 记 `on(M, l)`、`on(M, m)`、`perpendicular(l, m)`（来源 `def:FootPoint`），两个参数对称。参数是直线集合时不对集合记 `on`。
- R2（双曲线两条渐近线不平行，所以一条直线至多垂直于其中一条）：与同一条直线垂直的多个匿名成员 `OneOf(Asymptote(G))` 合并为一个（来源 `def:Asymptote`）。`IsPerpendicular(L, Asymptote(G))`、`FootPoint(L, Asymptote(G))` 这类以集合为参数的写法，读作与 L 垂直的那个匿名成员（没有就建一个，集合已有两个成员时不建）。渐近线集合有命名成员时不做这一步：指哪一条是选择，保留不定。只合并对象，不写方程。

## 4. 变换模式（`patterns`）

| 接口 | 说明 |
| --- | --- |
| `Pattern(id, name, modes)`（`patterns.base`） | 一个 TP；`name` 必须与 `model/conic_model_ids.json` 一致（注册时核对） |
| `Mode(name, direction, bind, apply)` | `direction` ∈ G2G／G2A／A2A／A2G；`bind(rep)` → 绑定 dict 列表，只能读取状态（不创建量符号、对象或约束；`rep.quantity` 会创建符号，`bind` 中先用 `has_quantity` 判断）；`apply(rep, binding)` → `Update`，不能执行时抛 `Rejection` |
| `Update` | `equations`（expr = 0）、`inequalities`、`objects`（`NewObject(id, type, attrs, member_of)`）、`attrs`、`relations`、`definitions`（量 → 定义式）、`disjunctions`、`assumptions`、`note` |
| `Rejection(status, reason)`；`inapplicable(reason)`、`undetermined(reason)` | `status` ∈ inapplicable／undetermined／conflict／failed |
| `MISSED_CASE` | 假设文本中的标记：该步已证明遗漏了一个解；抽取据此拒绝读出 |
| `registry.get(pid)`、`registry.implemented()`、`registry.PATTERNS` | 已注册 TP；当前 62 个：0–13、17–24、29–35、37–47、49–59、61、62、65–68、72、75–78；P2-F 起 TP 3–10 各多一个写出模式；P2-G 起读参模式也绑定 Curve／ConicSection |

**公共原语（`patterns.common`）**：`holds(rel, rep, nonzero=())` / `sign_of(expr, rep, nonzero=())`（True／False／None；用已知不等式、题给 ≠、因式符号、已知正量的非负组合；`nonzero` 中因子的偶次幂为正，只在读参时传入方程的分母，P2-G）、`curves(rep, *types)` 与 `conic_kind(rep, G)`（声明类型；`Curve`／`ConicSection` 读参后按 frame 中的 kind 计，`GENERIC_CURVES`）、`curve_equation`、`centered_conic`、`parabola_form`、`frame`、`line_coefficients`、`coords`、`find_by_role`、`segment`、`single`、`points_on`、`through_points`、`two_point_role`、`eliminate(line_eq, curve_eq)`、`real_root_count`（无实根返回 0，不能判定返回 None）、`intersection_sets`、`line_curve_links`、`elimination`、`goal_presupposes_slope`、`direction`（直线／线段／向量的方向向量）、`line_members`（与直线集合的关系展开到成员）、`foci`、`segment_or_new`（取线段，必要时在 `Update.objects` 中创建）、`tangencies`（直线与曲线的切线关系，集合展开到成员）、`tangent_point(rep, rel)` → `(切点, 假设)`：`stated` 直接返回；候选点的坐标满足曲线方程则为切点，坐标已定且不满足则为外点（返回 `(None, None)`）；判定不了时，带构造角色的点（焦点、顶点、交点等）返回 `PENDING`（等坐标确定），自由点按切点处理并返回假设文本。TP 66、76、38、39 都经由它读取切点。`focal_axis`、`parabola_opening`、`standard_centre`、`common_asymptote_source`、`STANDARD_POSITION`／`PARABOLA_STANDARD_POSITION` 见下文 P2-F 的约定。

**切线与齐次化（P2-D）的约定**：
- 77（`tp_parameters.py`）：`homogeneous_system(rep, g)` 收集关于曲线形状量（a、b、c 的取值符号）及未定坐标、长度、距离的齐次方程。`eccentricity` 以 a = 1 消元，记录只含 e 的方程和 e 的范围（椭圆 e < 1，双曲线 e > 1），消元会抹掉符号（b 一次出现时与 b² = c² − a² 一起平方），所以每个根都回到原方程组检验：a = 1 时须存在 b、c 及长度、距离都为正的实解，不满足的根排除并写入 note（267 中 e = √10/3 对应 b = −a/3），无法判定的根保留；其余多根留给闭包作为候选。方程组含 b 时要求 11／12 已记录；c 已是数值时不绑定（P2-F D8）。`ratio` 记录定义式 b = β·a、c = γ·a，只在（经同样检验后）正根唯一时给出。
- 38／39（`tp_tangent.py`）：`at_point` 的切点取自 `tangent_point`；切点未知时创建匿名点 `TangentPoint(l,G)`（角色同名，在 l 与 G 上）。同时记录切点在曲线上的方程。直线已有方程时，改为记录系数成比例。`contact_chord` 对过 M 的两条切线、两个不同切点 P、Q，记录 `LineOf(P,Q)` 的方程（M 处的切线公式），必要时创建该直线和它与曲线的交点集合。
- 37：`parametrize` 记录定义式 x_P = a·cos t、y_P = b·sin t，t 为量 `eccentric_angle[P]`；只用于两个坐标都未定、且不是交点对成员的点。

**渐近线与通径（P2-E）的约定**：
- `common.perpendicular_to_focal_axis(rep, G, l)`：l（直线或线段，线段连同其 `LineOf`）与焦点轴垂直的判定。依据只有已记录的关系和方程：与 `RealAxis`／`MajorAxis`（及与之重合的 `OverlappingLine`）垂直，或与 `ImageinaryAxis`／`MinorAxis` 平行；有 frame 时，还包括与焦点所在坐标轴垂直、方程为 x = 常数（焦点轴为 x）或 y = 常数，以及倾斜角为 π/2（或 0）。
- 18／19／20（`tp_latus.py`）：`chord` 绑定过焦点且垂直于焦点轴的直线上恰有两个在曲线上的非焦点 A、B，定义 |AB| = 2b²/a（抛物线为 2p）；`half` 绑定同一条直线上的一个曲线点 P 与一个具名焦点 F，定义 |PF| = b²/a（抛物线为 p）。只记长度，不给端点坐标（不选根）。椭圆、双曲线不要求 frame（a 是焦点轴上的半轴）；抛物线要求 frame（p 由 frame 定义）。
- 22（`tp_lines.py`）：`distance` 绑定度量 `Distance(P, l)`，P 是焦点或焦点集合，l 是渐近线集合或其成员，定义 dist = b；`foot` 绑定 `FootPoint(l, m)`，m 是渐近线、某个焦点 F 在 l 上，定义 |FM| = b。顶点到渐近线、焦点到未声明为渐近线的直线都不绑定。
- 23 `construct`：只用于还没有方程的双曲线 G。渐近线来源（`common.common_asymptote_source`）：与一条有方程的有心双曲线 H 渐近线集合相同（R₀ 中已合并），用 x²/A_H + y²/B_H；或渐近线集合的成员方程 Ax + By = 0（A、B 为非零数，过原点），用 A²x² − B²y²。写入 G 的方程 form − λ = 0。λ 是量 **`lam[G]`**，含义是共渐近线双曲线系中这条双曲线的参数；不带符号假设，总是记 **λ ≠ 0**（λ = 0 是两条渐近线本身）。**符号规则**：只在焦点轴可判定时（`common.focal_axis`，P2-F 起与写出模式共用）另记 λ 的符号，使焦点轴方向上的二次项系数为正（焦点轴为 x 时 sgn(λ) = sgn(x² 的系数)，为 y 时相反）；判定不了时不记，由代入已知点后 λ 的值决定，TP 5／6 读参时再定轴。只给一条渐近线（或同一条写了两次）时，记假设“G 在标准位置（中心为原点，轴为坐标轴）”；两条成员不是 y = ±kx 这一对时 inapplicable。
- 24：`perpendicular` 在双曲线的两条不同渐近线记为垂直时记 a = b、e = √2；`relate` 在 a = b 已成立（取值或约束库中 a − b 的非零倍）而 e 未定、或 e = √2 已成立而 a = b 未成立时记同样两条。

**写出标准式（P2-F）的约定**：
- 3–10 各有一个写出模式：3／5 `write_x`、4／6 `write_y`、7 `write_right`、8 `write_left`、9 `write_up`、10 `write_down`，方向都是 **G2A**（已建立的是曲线类型与焦点轴，得到的是表达它的方程；TP 3–10 按正向的 `read_*` 仍归为 A2G）。只绑定没有方程、也没有 frame 的曲线，且 `focal_axis`（抛物线为 `parabola_opening`）等于本模式的轴（方向），`standard_centre` 不为 False；候选曲线按 id 排序，`bind` 只读。
- 写入：方程直接用曲线的量（椭圆 x²/a² + y²/b² − 1、双曲线 x²/a² − y²/b² − 1，轴为 y 时交换 x、y；抛物线 y² ∓ 2px、x² ∓ 2py），不建新量；frame 与 `read_*` 相同（`{kind, axis, center}`，抛物线 `{kind, axis, dir, vertex}`）；焦点、顶点、轴端点、中心坐标与 `read_*` 共用 `_attach_pair` 等；椭圆另写不等式 a > b（类型定义；a、b、p 的正号是量符号本身的假设）。`standard_centre` 为 None 时记假设 `STANDARD_POSITION`（抛物线 `PARABOLA_STANDARD_POSITION`）。写出后读参模式不再绑定，要求 frame 的 TP 照常可用；a、b 未定时方程目标不读出（`extract` 的 `_ready`）。
- `focal_axis(rep, G)` → 'x'／'y'／None（椭圆、双曲线）。依据：命名焦点；焦点或焦点集合在坐标轴上；焦点坐标 y = 0 已记录（x = 0 同理；P2-G 起不再要求另一个坐标的数值，如公共焦点 (±c, 0)；两坐标都为 0 或都确定非零时视为不在坐标轴上，`_coordinate_axis`）；`MajorAxis`／`RealAxis` 与坐标轴重合（`MinorAxis`／`ImageinaryAxis` 为另一条轴）；准线 x = k／y = k（k ≠ 0）；双曲线另用命名顶点和顶点坐标。椭圆的顶点不用（可能是短轴端点）。提示相互矛盾、焦点坐标不在坐标轴上、或没有提示时返回 None，不选择。
- `parabola_opening(rep, G, axis=None)` → `(axis, dir)`／None。依据：焦点坐标；准线 x = k 给 dir = −sgn k（y 同理）；轴已知时（`axis` 由读参时方程的形式给出，或焦点在坐标轴上、`SymmetryAxis(G) = xAxis`），准线上沿轴坐标已定且非零的点给 dir = −sgn（P2-G），没有其他提示时曲线上这样的点给开口。
- `standard_centre(rep, G)` → True（中心或顶点确定在原点：`Center(G)`／`Vertex(G)` 的坐标为 (0, 0)、`SymmetryAxis(G) = axis`、两焦点已记录的坐标关于原点对称（P2-G 起坐标可含形状量，如共焦点时的 (±c[H], 0)）、双曲线的渐近线是 y = ±kx 这一对或与有心双曲线共渐近线）／False（坐标已定且不在原点、两焦点的数值坐标不关于原点对称）／None（未记录）。
- TP 77 `eccentricity`：c 已是数值时不绑定（尺度已固定，E·a − c 不齐次，原来会得出 e = c；09 D8）。

**读参判型（P2-G）的约定**：读参与写出用同一套轴（开口）判定（11 的 D3）。
- 3–6 `read_x`／`read_y`（A2G）：`read_focal_axis(rep, G, kind, A, B, nonzero)` 合并方程给出的轴（椭圆：A > B 或 B > A；双曲线：A > 0 或 B < 0 为 x，B > 0 或 A < 0 为 y）与 `focal_axis`。`nonzero = equation_nonzero(rep, G)`：方程中含参数的分母因子，按方程含义非零，只作判定依据，不单独写出（D2 做法 A）。两者矛盾、或都判定不了 → **undetermined**；方程不是该类型（椭圆分母确定非正或 A = B，双曲线两分母同号）→ inapplicable。写入标准式在该轴上的条件中约束库尚未确定的那些（椭圆 x 轴：A > B、B > 0；双曲线 x 轴：A > 0、B < 0），它们蕴含分母非零。
- `Curve`／`ConicSection`：只按方程判型（`read_kind`：A、B > 0 且 A ≠ B 为椭圆，A·B < 0 为双曲线；抛物线按 v² = ku 的形式），焦点提示不参与判型；判不了型为 undetermined。读参后 frame 的 kind 即其类型，`curves` 据此把它交给要求该类型的 TP；声明类型不改。闭包中的 `shape_symbols`、`link_focal_distance` 仍按声明类型判断（11 的 D6，未改）。
- 3、5 `classify`（A2A）：只用于声明的类型，`read_focal_axis` 能判定轴时 inapplicable（与读参同一判定）。
- 7–10 `read_*`（A2G）：sgn(k)（含分母非零）与 `parabola_opening(rep, G, axis)` 合并，矛盾、提示指向另一条轴或都没有时 undetermined；开口不是由 k 的符号直接确定时另写 sgn·k > 0。
- 分母是题目参数的平方（如 x²/a²）而符号未给出时，按方程读出 a[G]² = a²，参数本身不取正（11 的 D9 做法 A：数据中这一记号约定并不统一）。

**TP 54 的绑定（P2-G）**：除角色为 `MidPoint` 的点外，`MidPoint(seg)` 并入保留其他角色的点（焦点、顶点、切点等，只剩别名）时也绑定（`_aliased_midpoints`，按别名排序；该点是 seg 的端点时不绑定）。写入不变。

**新增 TP 的做法**：在对应族的 `tp_*.py` 中写 `bind`／`apply`，只返回 `Update`，不直接写 RM；加入模块的 `PATTERNS`；新模块加入 `registry._MODULES`；在 `tests/conic_solver/` 中为每个 TP 配 2–3 道真实题回放和必要的边界测试。

## 5. 应用器与闭包（`engine`）

| 接口 | 说明 |
| --- | --- |
| `apply_pattern(rep, pattern, step, mode_filter=None, binding=None)`（`engine.applicator`） | `binding` 为 `binding_signature(b)` 形式时只试该实例，不存在则记为 inapplicable（`recorded binding not available`）。枚举绑定 → 副本上 `apply` → `record` → `close` → 提交；返回 `StepResult(status, rep, applied, attempts)`，`status` 为 applied／rejected；每个尝试为 `Attempt(pattern, mode, direction, binding, status, reason, note)` |
| `record(rep, update, source)` | 写入更新；来源格式 `step:<t>:TP<id>:<mode>`；定义式在量已有值时转为方程 |
| `BindMutation` | 某个模式的 `bind` 修改了状态（按规模签名 `_footprint` 判定）时，`apply_pattern` 抛出此错误；属于实现错误，导出中记为 crash |
| `binding_key(pattern_id, mode, binding)` | 实例键；重复实例为 no_op |
| `close(rep, max_rounds=10)`（`engine.closure`） | 闭包到不动点，返回 None 或冲突原因 |

闭包规则按 06 闭包边界审计的判据（与圆锥曲线知识无关、无分支、无选择、永不出错）分两类，用定理联系不同量的关系（c² = a² − b²、e = c/a、焦半径公式等）一律由 TP 给出，不进闭包。

- **表示恒等式**（只定义某个量符号的含义）：`link_line_quantities`（k·t = 1）、`link_intercepts`（有方程的直线的截距：x = 0（y = 0）处的 y（x），首项系数确定非零时）、`link_focal_distance`（有心曲线两焦点间 |F₁F₂| = 2c，与 R₀ 中 `FocalLength` 表示 2c 一致）。
- **纯代数粘合**：`bind_parameters`（参数定义回代）、`bind_shape_coordinates`（对某个坐标量是一次、其余符号都是题目参数或曲线形状量 a、b、c、p、r 的方程给出该坐标，如 x[F₁] = −c[G]）、`substitute_points`（点代入：直线总是代入；曲线要求有已知坐标、由形状量确定的坐标，或该点同在两条非直线曲线上；`not_on` 直线时记录 ≠ 条件）、`reduce_equations` / `reduce_symmetric`（经已记录的韦达关系做对称约化）、`solve_store`、`solve_disjunctions`（单未知量析取）、`evaluate_goal`（目标经单个方程，或只差一个自由度的小方程组求值；要求所有可行解给出同一值，排除复数解、违反不等式和使不同点重合的解）。

`solve_store` 求解单变量方程和 ≤4 未知量的小方程组：每个方程自身的未知量集合，以及共享未知量、合计 ≤4 个未知量的连通方程组；根对坐标不单独求解。约定如下：
- **不选根**：单变量多根保留为候选。小方程组有多组可行解时，只给各组一致的未知量赋值；目标在每组解下读数相同时（如 a = ±3 而目标只用到 a²），把读数记入 `goal_readout`，未知量本身不赋值。
- **可行性**：候选根检查符号假设、已知不等式（经线性别名）以及角量 (0, π]、倾斜角 [0, π) 的范围；倾斜角与角的根先按周期归入范围（`_normalize`），不直接排除。小方程组的解除逐个变量检查外，还要整体满足已知不等式、不使点集中的不同点重合（7131 中 a = −5、b = 4 逐个通过但违反 a > b）；点集成员先按 `find` 去重，别名不算另一个点。只要有一族解含自由未知量，整组不赋值（孤立解不是全部解）。
- **冲突**：单变量方程没有可行根时报冲突；SymPy 返回空解但方程在若干实数点上数值为 0 时（`_vanishes_identically`，如 θ 未定时的 |PF₁| + |PF₂| − 2a），视为不能化简的恒等式，不报冲突。约束库中同时出现 e = 0 与 e ≠ 0 时报冲突。
- **绝对值**：SymPy 对含 |u| 的方程组报错或返回空解时，按每个 |u| 取 ±u 分情况求解，只保留 u 的符号与所取情况一致的解（至多 3 个绝对值）；某一情况退化为恒等式或解族、或 u 的符号无法判定时放弃（不得只取另一情况的解）。
- **解表完整性**（`missed_real_solution`）：`sp.solve` 会丢掉不能用根式表示的根（717 中只返回 t = −8，七次因式的实根 ≈ 11.24 被丢掉），也会漏掉过焦点直线与椭圆的另一个交点（2256）。因此赋值前把方程组化为多项式组：含 |u| 时按 ±u 分情况（至多 3 个），去分母，至多 3 个不同的根号逐个平方掉（`_rationalized`）。然后在 lex Gröbner 基上逐变量回代求数值实解，并用原方程验证。发现可行而未列出的解时，该方程组不赋值。含三角函数、Gröbner 基不是零维、数值求根不收敛或超时时视为无法判定，照常赋值（06 中统计了触发频率）。
- **时限**：每次求解与对称约化都有时间上限（`time_limit`），按进程 CPU 时间计时（`ITIMER_PROF`，`SOLVE_SECONDS` = 2 s）；`_solve` 按（方程组, 未知量）在进程内记忆结果和超时，闭包每步重跑时不再为同一个超时方程重复付出时限（TP 37 引入 θ 后的三角方程）。

## 6. 抽取与比较（`engine.extract`、`eval`）

| 接口 | 说明 |
| --- | --- |
| `extract(rep, goal=None, final=False, allow_params=None)` | 只读取和规范化（目标若是带符号假设的量或其别名，如面积、长度，非正的读数不接受，SymPy 判定不了符号的闭式数值按数值定号；相同的候选方程合并为一个；值目标先约去公因子，如 c = k·a 时的 (a + c)/(a − c)；闭包记下的 `goal_readout` 按目标部分读取；方程目标先除去 x、y 系数中确定非零的公共因子，如 a·(√3x/3 − y)）：值、方程、坐标、集合、多目标。`final` 允许候选集合读出；含题目参数的答案只在 `allow_params`（默认同 `final`）时接受，`replay` 接受、`search` 一律不接受；有遗漏情形时返回 None |
| `free_parameters(rep)`、`missed_cases(rep)` | 可出现在答案中的自由参数；遗漏情形列表 |
| `parse_answer(text)`、`equivalent(pred, gold)`、`matches(pred, gold_text)`（`eval.answers`） | 规范答案：`("value", v)`、`("equation", expr)`、`("point", (x, y))`、`("set", (...))`、`("interval", Set)`、`("multi", (...))`。值经化简与数值检验，方程按系数成比例，集合无序，`pm` 展开为集合，`arccos15/17` 这类无括号写法按函数处理 |
| `load_split(split)`、`load_v3()`、`load_all()`（`eval.data`） | 官方划分（`id` 为 1 起下标）与 v3 记录（含弱标注 `models`） |
| `load_errata()`、`reference_answer(record, use_errata=False)` | 勘误表 `data/answer_errata.json`；`use_errata=True` 只用于轨迹构建与诊断，dev／test 评测用官方答案 |
| `python3 -m src.conic_solver.eval.coverage` | 解析与语义解释覆盖率 |

## 7. 轨迹数据集（`eval.trajectories`）

| 接口 | 说明 |
| --- | --- |
| `python3 -m src.conic_solver.eval.trajectories export [--out data/trajectories] [--subset all\|ids:FILE] [--workers 9] [--budget 20] [--min-budget 60] [--no-prior]` | 对 v3 每题：标注引导搜索 → 按参考答案验证（官方答案，其次勘误答案）→ 按实例最小化 → 写一条记录。工作进程从启动时复制的 `src/` 快照导入，单题 CPU 时间上限为 2×(budget + min-budget)。输出 `v3_<提交号>[-dirty].jsonl`（按 id 排序）与 `_summary.json` |
| `python3 -m src.conic_solver.eval.trajectories compare OLD.jsonl NEW.jsonl` | 逐题比较：新增、丢失（及其状态）、新错题、轨迹改变 |
| `build_record(rec, trace, seconds, params, version, errata)`、`label_diff(models, tps, implemented)`、`summarize(records)`、`compare(old, new)`、`load(path)`、`code_version()` | 记录构建、与弱标注的差异、汇总统计、版本比较 |

记录字段：`id`、`split`、`status`（solved / wrong / unresolved / unsupported_goal / conflict / timeout / crash / no_gold）、`weak_models`；solved 与 wrong 另有 `answer`、`reference`（official / errata，仅 solved）、`assumptions`、`trajectory`（每步 `t`、`tp`、`name`、`mode`、`direction`、`binding`、`note`）、`tps`、`minimized`、`steps_before_min`、`label_diff`（`added`、`unused_implemented`、`unused_unimplemented`、`order_changed`、`same_set`）；其余状态有 `missing_tps`（标注中未实现的 TP）；全部记录有 `search`（参数与耗时）、`code_version`（提交号与 `src/` 是否有未提交修改）。

训练使用 `status = solved` 的记录：用 `replay_steps` 重放其 `trajectory` 得到状态序列 R₀…R_T，每一步的（TP，方向）即监督目标。TP 62 `ratio` 的绑定按两段长度符号的字符串序定向：P 取自在前的线段。本规则晚于 `v3_5956f9c-dirty`，该版中 1776、5144、7319、7575、7710 的 TP 62 步采用另一定向，要重新导出后才能回放。

## 8. 未解题诊断（`eval.diagnose`，离线诊断）

读取参考答案（含勘误）、弱标注 `models` 与 `process`，只用于离线诊断与批次规划；正式求解路径（lang、representation、patterns、engine）不得导入（`test_diagnose.py` 检查）。不改求解规则；`locate_one` 只在诊断进程内包一层 `closure._solve_uncached` 统计求解超时。

| 接口 | 说明 |
| --- | --- |
| `python3 -m src.conic_solver.eval.diagnose locate --baseline FILE --out FILE [--ids FILE] [--workers 9]` | 对基线中 unresolved 且无 `missing_tps` 的题逐题定位（冻结代码快照、多进程），每题一条记录 |
| `... sample --locate FILE --n 300 --seed 10 --out FILE` | 按（耗时档, 问题类型）分层、按比例抽样，层内至少 2 题，`random.Random(seed)` |
| `... budget --ids FILE --out FILE [--budget 60] [--depth 9] [--nodes 600]` | 大预算复跑：标注先验搜索、不最小化，按官方与勘误答案验证 |
| `... show --id N [--locate FILE]`、`... extrapolate --sample FILE --labels FILE [--field primary]` | 单题人工归因用的输出；按层外推（估计与约 95% 区间） |
| `locate_one(rec)` | → 记录：`qtype`、`band`、`answer_kind`、`r0`（解析错误、不透明语句、`pm`、目标类型）、`sat`（标注饱和：步骤、停止原因、读出与比对、各 TP 的应用次数与拒绝原因、第一个未应用的标注 TP）、`pool`（全池单调饱和，不含 TP 37）、`final`、`check`、`closure_timeouts`、`auto`（机械初判，只作参考） |
| `label_saturate(facts, query, labels, max_steps, deadline, start)` | 按给定顺序反复应用 TP 直到一轮无新信息；`start` 从给定状态继续 |
| `algebraic_check(rep, reference, seconds)` | 约束库在纯代数上是否确定目标：连通的等式（含坐标符号已存在的点在曲线上的方程）加 ≠ 与正量非零条件，绝对值分情况、根号有理化，lex Gröbner 消元到目标；状态 determined／unique／finite／underdetermined／inconsistent／nonpoly／timeout／missing。在复数上进行，不等式只筛根：`unique` 可靠，`underdetermined` 偏保守 |
| `query_type(query)`、`time_band(seconds)`、`stratified_sample(records, n, seed, minimum)`、`extrapolate(sample, labels, field)` | 问题类型口径与抽样外推（规则见 10 号记录 3.2 节） |

## 9. 状态与原则对照

| 情形 | 返回 |
| --- | --- |
| 实例执行并有新信息 | `applied` |
| 重复实例或无新增 | `no_op` |
| 前提不满足、无绑定 | `inapplicable` |
| 条件不足（如方向、符号不能判定） | `undetermined` |
| 与已有事实矛盾（如 Δ < 0、中点弦不存在） | `conflict` |
| 实现异常（被应用器捕获） | `failed` |
| 多个可行根 | 保留为 `candidates`，不选根 |
| 参数化遗漏了一个解 | 记入 `assumptions`（含 `MISSED_CASE`），不给出答案 |
