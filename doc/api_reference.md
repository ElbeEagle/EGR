# 接口参考（Conic-Solver 新核心 `src/conic_solver/`）

更新：2026-12-25。本文列出已开发的重要模块、入口函数、数据结构和约定，供开发新 TP 或修改核心时快速查找；不列内部辅助函数全集。模块职责与接入状态见 [project_structure.md](project_structure.md)；旧流程接口见 [api_reference_EGR.md](api_reference_EGR.md)。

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
| `replay_steps(facts, query, steps, allow_params=False)`（同上） | 按记录的实例（TP＋模式＋绑定）精确重放；任一步未应用则 `status = failed`、`failed_at` 为其下标。`steps` 可以是 `Attempt` 或 `{tp, mode, binding}` |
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
| `relations` | `Relation(kind, args, source, data)`；当前 kind：`on`、`tangent`、`parallel`、`perpendicular`、`intersect`、`distinct`、`overlap`、`same_set`、`chord`、`diameter`、`not_*` 等 |
| `values` / `candidates` | 已确定值；多个可行根（不选根） |
| `assumptions` | `(text, source)`；含 `MISSED_CASE` 的条目表示已证明遗漏了一个解 |
| `goal` / `goal_value` | 目标；闭包目标求值的结果 |
| `applied` | 已执行实例键与闭包内部标记（去重用） |
| `opaque` | 未能解释的事实 `(source, text, reason)` |

常用方法：`find`／`get`（别名解析）、`quantity(obj, attr)`（取或建量符号；`a b c p r e len dist area perimeter` 带正号假设，`len`、`dist` 非负）、`has_quantity`、`param`、`evaluate(expr)`（代入已知值）、`is_determined`、`unknown_symbols`、`add_eq`／`add_rel`／`add_or`、`add_relation`／`relations_of(kind, *args)`、`equation_of`、`equations()`／`inequalities()`、`copy()`、`summary()`。

**表示语义（R₀ 中直接成立，不计为 TP）**：向量等式按分量展开；直径的中点是圆心、长度为 2r；周长是三边长之和；单独出现的轴线段（如 `MinorAxis(G)`）作为数值时表示其长度；`IsChordOf(LineSegmentOf(A,B), G)` 建 `LineOf(A,B)` 与交点集合；无端点的已声明线段作弦时补匿名端点；`LineOf(P,Q)` 与过两已知不同点的直线合并；中点在弦所在直线上；`Intersection` 成员在两条曲线上。

## 4. 变换模式（`patterns`）

| 接口 | 说明 |
| --- | --- |
| `Pattern(id, name, modes)`（`patterns.base`） | 一个 TP；`name` 必须与 `model/conic_model_ids.json` 一致（注册时核对） |
| `Mode(name, direction, bind, apply)` | `direction` ∈ G2G／G2A／A2A／A2G；`bind(rep)` → 绑定 dict 列表；`apply(rep, binding)` → `Update`，不能执行时抛 `Rejection` |
| `Update` | `equations`（expr = 0）、`inequalities`、`objects`（`NewObject(id, type, attrs, member_of)`）、`attrs`、`relations`、`definitions`（量 → 定义式）、`disjunctions`、`assumptions`、`note` |
| `Rejection(status, reason)`；`inapplicable(reason)`、`undetermined(reason)` | `status` ∈ inapplicable／undetermined／conflict／failed |
| `MISSED_CASE` | 假设文本中的标记：该步已证明遗漏了一个解；抽取据此拒绝读出 |
| `registry.get(pid)`、`registry.implemented()`、`registry.PATTERNS` | 已注册 TP；当前 52 个：0–13、17、21、29–35、40–47、49–59、61、62、65–68、72、75、76、78 |

**公共原语（`patterns.common`）**：`holds(rel, rep)` / `sign_of(expr, rep)`（True／False／None；用已知不等式、题给 ≠、因式符号、已知正量的非负组合）、`curve_equation`、`centered_conic`、`parabola_form`、`frame`、`line_coefficients`、`coords`、`find_by_role`、`segment`、`single`、`points_on`、`through_points`、`two_point_role`、`eliminate(line_eq, curve_eq)`、`real_root_count`（无实根返回 0，不能判定返回 None）、`intersection_sets`、`line_curve_links`、`elimination`、`goal_presupposes_slope`、`direction`（直线／线段／向量的方向向量）、`line_members`（与直线集合的关系展开到成员）、`foci`、`segment_or_new`（取线段，必要时在 `Update.objects` 中创建）。

**新增 TP 的做法**：在对应族的 `tp_*.py` 中写 `bind`／`apply`，只返回 `Update`，不直接写 RM；加入模块的 `PATTERNS`；新模块加入 `registry._MODULES`；在 `tests/conic_solver/` 中为每个 TP 配 2–3 道真实题回放和必要的边界测试。

## 5. 应用器与闭包（`engine`）

| 接口 | 说明 |
| --- | --- |
| `apply_pattern(rep, pattern, step, mode_filter=None, binding=None)`（`engine.applicator`） | `binding` 为 `binding_signature(b)` 形式时只试该实例，不存在则记为 inapplicable（`recorded binding not available`）。枚举绑定 → 副本上 `apply` → `record` → `close` → 提交；返回 `StepResult(status, rep, applied, attempts)`，`status` 为 applied／rejected；每个尝试为 `Attempt(pattern, mode, direction, binding, status, reason, note)` |
| `record(rep, update, source)` | 写入更新；来源格式 `step:<t>:TP<id>:<mode>`；定义式在量已有值时转为方程 |
| `binding_key(pattern_id, mode, binding)` | 实例键；重复实例为 no_op |
| `close(rep, max_rounds=10)`（`engine.closure`） | 闭包到不动点，返回 None 或冲突原因 |

闭包各步（都是粘合操作，不使用参数关系或定理）：`link_line_quantities`（k·t = 1）、`link_focal_distance`（有心曲线两焦点间 |F₁F₂| = 2c）、`bind_parameters`（参数定义回代）、`substitute_points`（点代入：直线总是代入；曲线要求有已知坐标，或该点同在两条非直线曲线上；`not_on` 直线时记录 ≠ 条件）、`reduce_equations` / `reduce_symmetric`（经已记录的韦达关系做对称约化）、`solve_store`（单变量、≤4 未知量的小方程组；多根保留为候选；根对坐标不单独求解）、`solve_disjunctions`（单未知量析取）、`evaluate_goal`（目标经单个方程，或只差一个自由度的小方程组求值；要求所有可行解给出同一值，排除复数解、违反不等式和使不同点重合的解）。每次求解与对称约化都有时间上限（`time_limit`）。候选根检查包括符号假设、已知不等式（经线性别名）以及角量 (0, π]、倾斜角 [0, π) 的范围；倾斜角与角的根先按周期归入范围（`_normalize`），不直接排除。约束库中同时出现 e = 0 与 e ≠ 0 时报冲突。小方程组的解中只要有一族含自由未知量，整组不赋值（孤立解不是全部解）。

## 6. 抽取与比较（`engine.extract`、`eval`）

| 接口 | 说明 |
| --- | --- |
| `extract(rep, goal=None, final=False, allow_params=None)` | 只读取和规范化（目标若是带符号假设的量或其别名，如面积、长度，非正的读数不接受；相同的候选方程合并为一个）：值、方程、坐标、集合、多目标。`final` 允许候选集合读出；含题目参数的答案只在 `allow_params`（默认同 `final`）时接受，`replay` 接受、`search` 一律不接受；有遗漏情形时返回 None |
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

训练使用 `status = solved` 的记录：用 `replay_steps` 重放其 `trajectory` 得到状态序列 R₀…R_T，每一步的（TP，方向）即监督目标。

## 8. 状态与原则对照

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
