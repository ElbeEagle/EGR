# 当前实现地图（Conic-Solver 新核心）

更新：2026-12-29。开发前先读本文、[AGENTS.md](../AGENTS.md) 和 [API 参考](api_reference.md)。本文只记录模块职责与接入状态；接口细节见 API 参考，每批经过见 `docs/核心开发/` 与 [dev_record.md](../dev_record.md)。旧流程的导航见 [project_structure_EGR.md](project_structure_EGR.md)。

## 目标与当前阶段

Conic-Solver：$R_0 \xrightarrow{P_0} \cdots R_T \xrightarrow{\mathrm{Extract}} \hat a$。问题表示模型（RM）＋ 80 个变换模式（TP）＋ 模式预测器 ＋ 模式应用器（含符号闭包）。最新思路见 `paper/kbs/paper_draft_v13.tex` 与 `paper/kbs/paper_terminology_and_claims.md`。

| 阶段 | 状态 | 记录 |
| --- | --- | --- |
| P1 新核心 | 已实现并测试：解析器、RM 构建、目标与答案比较、应用器与符号闭包、19 个试点 TP、回放与有界搜索 | [00_P1核心计划](../docs/核心开发/00_P1核心计划.md) |
| P2-A 直线–曲线交点族 | 已实现并测试：17 个 TP（78、72、41–43、65–67、50、51、33–35、54、55、59、61） | [01_P2交点族计划](../docs/核心开发/01_P2交点族计划.md) |
| P2-B 共线与点差族 | 已实现并测试：5 个 TP（62、44、45、46、40），TP 3／5 增加 `classify` 模式 | [02_P2共线与点差族计划](../docs/核心开发/02_P2共线与点差族计划.md) |
| P2-C 三角形度量、面积与圆族 | 已实现并测试：11 个 TP（47、49、56、57、58、30、31、32、68、75、76） | [03_P2面积与圆族计划](../docs/核心开发/03_P2面积与圆族计划.md) |
| 轨迹数据集 | 已实现并测试：按实例回放与最小化、导出／汇总／版本比较（`eval/trajectories.py`），产出 `data/trajectories/v3_<提交号>.jsonl` | [04_轨迹数据集计划](../docs/核心开发/04_轨迹数据集计划.md) |
| P2-D 切线与齐次化族 | 已实现并测试：4 个 TP（77、38、39、37）；切点认定、由形状量确定的坐标、连通小方程组、截距、绝对值分情况、解表完整性检查；已导出比较 | [05_P2切线与齐次化计划](../docs/核心开发/05_P2切线与齐次化计划.md) |
| 闭包边界审计 | 已实现并测试：闭包规则分为纯代数与表示恒等式两类，没有规则移出；无法区分的解组只写目标读数、不选根；解表完整性检查扩展到绝对值和多个根号；已导出比较 | [06_闭包边界审计](../docs/核心开发/06_闭包边界审计.md) |
| 回放可复现性 | 已实现并测试：回放与搜索不随哈希种子变化（TP 62 长度比按字符串序定向）；`bind` 只读，由应用器检查（`BindMutation`）；求解时限按 CPU 时间计时；`v3_54522f6-dirty` 的 1717 条轨迹全部可以精确回放；已导出比较 | [07_回放可复现性](../docs/核心开发/07_回放可复现性.md) |
| P2-E 渐近线与通径族 | 已实现并测试：6 个 TP（18、19、20、22、23、24）；R₀ 增加垂足定义（R1）与“一条直线至多垂直于一条渐近线”（R2）；闭包不变；已导出比较 | [08_P2渐近线与通径族计划](../docs/核心开发/08_P2渐近线与通径族计划.md) |
| P2-F 写出标准式 | 已实现并测试：TP 3–10 各加一个写出模式（G2A）：类型与焦点轴（开口）确定后用 a、b（或 p）写出标准式并建立 frame；焦点轴、开口与中心判定移入 `common.py`（TP 23 共用）；TP 77 在 c 已是数值时不绑定；闭包不变；已导出比较 | [09_P2写出标准式计划](../docs/核心开发/09_P2写出标准式计划.md) |
| P2-G 读参判型与绑定修补 | 已实现并测试：TP 3–10 读参与写出共用焦点轴／开口判定（`read_focal_axis`、`focal_axis`、`parabola_opening`），分母按方程含义非零只作判定依据，证据矛盾或判定不了为 undetermined；Curve／ConicSection 按方程判型；`classify` 只在轴判定不了时适用；TP 54 认出并入已有角色的点的中点；闭包与 R₀ 不变；已导出比较 | [11_P2读参判型与绑定修补计划](../docs/核心开发/11_P2读参判型与绑定修补计划.md) |
| 全标注未解题诊断 | 已实现并测试：离线诊断工具 `eval/diagnose.py`（读答案与标注，只供诊断）；1798 道全标注未解题的分层抽样 307 题逐题归因，按修正方式量化并给出批次排序；求解代码未改，未导出 | [10_全标注未解题诊断](../docs/核心开发/10_全标注未解题诊断.md) |
| P2 后续族 | 计划：闭包批（解族中唯一确定的未知量，09 的 C1）；其余 18 个 TP（14–16、25–28、36、48、60、63、64、69–71、73、74、79） | — |
| P3 模式预测器 | 计划：35 个抽象描述子、方向估计器、模式排序器、软融合 | — |
| P4 自主求解与评测 | 计划：自主求解循环、dev／test 评测 | — |

**接入状态**：62 个 TP 已接入**离线**回放与有界搜索（标注引导、轨迹构建与诊断）。尚无自主求解循环，正式求解（不读答案与标注）未接入。

**当前指标**（v3，标注引导搜索，深度 7、≤300 个新状态、单题预算 20 s）：P2-G 的轨迹导出 `v3_c279c91-dirty`（2026-12-29）答对 2256 题，首版范围 4170 题覆盖 54.10%，精确率 99.51%（11 道错题，其中 2134、6556 的参考答案有误，已补勘误；2305 为记号约定的例外）；最小化后平均 3.46 步；带假设的答对轨迹 143 条。相对 `v3_d22ca3e-dirty`（2103 题）新增 155 题（151 题用到本批的读参判型或 TP 54，1769、3765、4198 为时间波动，5235 为勘误生效），丢失 2 题（1384、6785，都是时间波动），新错 3 题（2134、6556 勘误，2305 例外）。各族：P2-F 求方程而未给方程的 392 题答对 236（基线 83）；P2-E 渐近线与通径族 306 题答对 138（P2-E 导出）；P2-D 切线与齐次化族 307 题答对 70（P2-D 导出）；交点族 532 题答对 239、共线与点差族 567 题答对 214、三角形度量面积与圆族 946 题答对 298（各族的 P2-A–C 探针）。

## 代码导航（src/conic_solver）

| 文件 | 职责 |
| --- | --- |
| `lang/terms.py` | 项树节点（符号、数、算子应用、比较、集合、元组、区间、合取） |
| `lang/vocabulary.py` | 全部算子分类表：对象构造／属性／关系／目标／函数／伪算子，及拼写别名 |
| `lang/parser.py` | 形式语言 → 项树：声明、规范化（`^`、`=`、关键字、半开区间）、AST 转换 |
| `representation/model.py` | RM：对象表（几何部分＋属性）、量符号（如 `x[A]`、`a[G]`）、约束库、关系、已求值、候选根、假设、来源与历史 |
| `representation/builder.py` | Procedure 1：按算子类别解释每条事实，建立对象／别名合并／集合成员、量方程、关系；向量等式按分量展开；直径与周长按定义记录；无端点的弦补匿名端点，`LineOf(P,Q)` 与过两已知不同点的直线合并，中点在弦所在直线上；`TangentOfPoint` 只记候选切点，切线集合展开到成员；垂足在两条直线上且两线垂直、与同一直线垂直的匿名渐近线合并（`resolve_feet`）；不能解释的语句保存为不透明条目 |
| `representation/goal.py` | 查询 → 目标类型（value / equation / equation_set / coordinate / coordinate_set / multi / batch2） |
| `patterns/base.py` | TP 框架：Pattern、Mode（方向、绑定、应用）、Update、Rejection、`MISSED_CASE` 标记 |
| `patterns/common.py` | 公共符号原语：符号判定（`holds`／`sign_of`，可带方程分母的非零因子）、按类型取曲线（`curves`／`conic_kind`，Curve／ConicSection 读参后按 frame 的 kind）、标准式识别、直线系数、按角色查找对象、直线–曲线消元与实根计数、交点集合与链接、目标预设的斜率存在、切点认定（`tangent_point`）、垂直于焦点轴的判定（`perpendicular_to_focal_axis`）、焦点轴／开口／中心判定（`focal_axis`、`parabola_opening`、`standard_centre`）、读参判型（`read_focal_axis`、`read_kind`、`equation_nonzero`，P2-G）、共渐近线来源（`common_asymptote_source`）、标准位置假设文本 |
| `patterns/tp_standard.py` | TP 3–10：标准式读参（`read_*`，A2G；方程与焦点轴／开口提示合并判定，含 Curve／ConicSection，P2-G；含 3／5 的 `classify`；读参时给焦点、顶点与轴端点坐标）与写出（`write_*`，G2A，P2-F） |
| `patterns/tp_parameters.py` | TP 11–13：参数关系与离心率；TP 77：齐次化（`eccentricity` 得 e 的方程，`ratio` 得 b/a、c/a） |
| `patterns/tp_lines.py` | TP 21（渐近线）、22（焦点到渐近线距离 `distance`、垂足 `foot`）、23（共渐近线双曲线系，量 `lam[G]`）、24（等轴双曲线）、29（准线） |
| `patterns/tp_latus.py` | TP 18／19／20：椭圆、双曲线、抛物线通径（`chord` 全长、`half` 焦点到端点） |
| `patterns/tp_focal.py` | TP 0–2（定义）、17（焦半径） |
| `patterns/tp_metric.py` | TP 52（点到直线距离）、53（两点距离） |
| `patterns/tp_intersection.py` | TP 78（代入／参数化）、72、41–43、65–67；方向覆盖与遗漏情形 |
| `patterns/tp_chord.py` | TP 50／51、33–35、54（含并入已有角色的点的中点，P2-G）、55、59、61 |
| `patterns/tp_point_difference.py` | TP 44、45、46、40；竖直弦覆盖与中点弦存在性检查 |
| `patterns/tp_collinear.py` | TP 62：三点共线、长度比、平行 |
| `patterns/tp_triangle.py` | TP 47、49、56、57、58、30、31、32、68：勾股、余弦定理、三种面积公式、焦点三角形公式、中位线（含曲线中心为两焦点中点） |
| `patterns/tp_circle.py` | TP 75（`read` 配方读出圆心半径、`construct` 写方程）、76（直线相切、切点、两圆相切） |
| `patterns/tp_tangent.py` | TP 37（椭圆参数化）、38／39（椭圆、抛物线在切点处的切线与切点弦；切点未知时建匿名切点） |
| `patterns/registry.py` | 注册表：按 `model/conic_model_ids.json` 核对 ID 与名称 |
| `engine/applicator.py` | Procedure 3：枚举绑定（只读，状态被修改时抛 `BindMutation`）→副本上执行→记录更新→闭包→提交，返回各实例状态 |
| `engine/closure.py` | 符号闭包（不计为选择步；规则只含纯代数粘合与表示恒等式，见 06）：点代入（含曲线–曲线交点、由形状量确定的坐标、`not_on` 的 ≠ 条件）、参数定义回代、坐标的形状量回代、直线 k·t = 1 与截距、焦距 |F₁F₂| = 2c、对称约化、约束求解（单变量、小方程组与连通小方程组、析取；含 |u| 时分情况；解表不完整时不赋值，含绝对值与多个根号也检查；无法区分的解组只写目标读数；恒等式不报冲突；求解结果进程内记忆）、候选根核对（含整组解的不等式检查）、目标表达式求值 |
| `engine/extract.py` | 答案就绪检查与抽取（只读取和规范化）；遗漏情形、含参数答案与候选集合的读出规则 |
| `engine/replay.py` | 指定序列回放、按实例精确回放（`replay_steps`）；有界搜索（标注贪心→饱和→BFS）与按实例最小化；CLI |
| `eval/data.py` | 数据加载（v3 与官方划分）、勘误表 |
| `eval/answers.py` | 参考答案解析与等价比较 |
| `eval/coverage.py` | 解析与语义解释覆盖率 CLI |
| `eval/trajectories.py` | 经验证轨迹数据集：并行导出（冻结代码快照）、记录构建与弱标注差异、汇总、版本比较 CLI |
| `eval/diagnose.py` | 未解题的离线诊断（读参考答案、弱标注与 `process`，正式求解路径不得导入）：R₀ 信号、标注饱和与全池饱和、约束库的代数检验、分层抽样与外推、大预算复跑 CLI |

测试：`python3 -m pytest tests/conic_solver -q`（`test_core_pilot.py` P1、`test_intersection_family.py` P2-A、`test_collinear_point_difference.py` P2-B、`test_area_circle.py` P2-C、`test_tangent_homogenize.py` P2-D、`test_asymptote_latus.py` P2-E、`test_standard_form.py` P2-F、`test_standard_reading.py` P2-G、`test_closure_boundary.py` 闭包边界、`test_trajectories.py` 轨迹数据集、`test_replay_determinism.py` 回放与搜索不随哈希种子变化、`test_diagnose.py` 诊断工具）。覆盖率：`python3 -m src.conic_solver.eval.coverage`。单题回放：`python3 -m src.conic_solver.engine.replay --id <id> [--tps ...]`（官方划分）。

## 数据与设计依据

- `model/conic_model_ids.json`、`conic_model_descriptions.md`：80 个 TP 的 ID、名称与数学定义；`object.json`、`operators.json` 是表达语言词汇。
- `data/train_with_models_v3.json`：5357 条训练记录（`id` = 官方 train 下标 + 1），`models` 为弱标注，只用于离线搜索的先验。原始数据不修改。
- `data/trajectories/`：经验证的轨迹数据集（派生、可重新生成，默认不进 git），每批由导出命令重新生成。
- `data/answer_errata.json`：参考答案勘误表，由 Claude 维护；只在轨迹构建与诊断时启用，dev／test 评测用官方答案。
- `Conic10K/conic10k/`：官方 train／dev／test；调参只用 dev，test 只做最终评测。
- `docs/开发规格/`：前期整理的 TP 数学边界与真实案例，可作参考。

## 维护

每批只更新受影响的模块行、阶段表和指标；接口变化同步 [api_reference.md](api_reference.md)，经过写入 `docs/核心开发/` 与 `dev_record.md`。
