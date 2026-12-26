# EGR / Conic-Solver 开发约定

更新：2026-12-25。当前目标：尽快构建可运行、可测试的 Conic-Solver 求解系统，支撑 KBS 投稿。

## 研究与设计依据

- 最新思路以 `paper/kbs/paper_draft_v13.tex`（或更新版本）和 `paper/kbs/paper_terminology_and_claims.md` 为准；`paper/doc/`、`doc/创新点+论文思路.md` 中与之冲突的旧表述不再遵循。
- 求解建模：$R_0 \xrightarrow{P_0} \cdots \xrightarrow{P_{T-1}} R_T \xrightarrow{\mathrm{Extract}} \hat a$。核心组件为问题表示模型（RM）、80 个变换模式（TP）、模式预测器（35 个抽象描述子 + 方向估计器 + 模式排序器 + 软融合）、模式应用器。
- 80 个 TP 的 ID 与数学定义见 `model/conic_model_ids.json`、`model/conic_model_descriptions.md`；表达语言词汇见 `model/object.json`、`model/operators.json`。`docs/开发规格/` 保存前期整理的 TP 数学边界与真实案例，可作参考，不再按其逐题契约方式推进。

## 已确认的开发决策

1. **新核心**：在新包 `src/conic_solver/` 中重写，开发分支 `conic-solver-core`。复用 `src/solver/*_operations.py` 等已验证的数学计算，作为公共符号原语。旧流程（`StateConstructor`/28 维特征/`TheoremLibrary`/`ReasoningEngine`/`bound_slice` 固定链/`src/entropy/`）只作历史参考，不再扩展。
2. **通用表示**：通用解析器覆盖 Conic10K 形式语言的全部算子；属性允许含符号参数；查询即目标项；不为单题新增专用事实类型或快照结构。
3. **符号闭包**：点代入、解方程组、已知值回代、目标表达式求值等粘合操作归入应用器每步提交后的符号闭包，不计为选择步；TP 池保持 80 个。
4. **训练轨迹**：以弱标注为先验、在符号执行中搜索、到达参考答案才接受的轨迹作为训练数据。原始 `models` 标注不修改；经验证的轨迹另存为派生数据集 `data/trajectories/`，每题保留一条规范轨迹（搜索顺序、按实例最小化），多轨迹推理不在本期范围。
5. **数据划分**：训练轨迹来自 `data/train_with_models_v3.json`（`id` = 官方 train 下标 + 1），无标注的 train 题可做无先验搜索；调参只用 Conic10K 官方 dev，test 只做最终评测。
6. **范围**：第一版覆盖数值、离心率、方程、坐标、长度类查询；Range/Min/Max、轨迹方程、分情况分支放第二批。H(S)/熵与 LLM 实验为后续工作。

## 不可违反的原则

- 正式求解不得读取参考答案、`process` 或 `models`；标注引导搜索与回放只用于离线构建训练数据和诊断。
- 状态变化统一经应用器提交并记录来源（初始条件或 TP 实例＋绑定＋方向）。
- 多解、条件不足、冲突、无新增信息必须返回明确状态（applied / no_op / inapplicable / undetermined / conflict / failed），不得静默选根或覆盖已有事实。
- 答案抽取只读取和规范化已确定的结果，不隐藏新的定理推导。
- 区分“已实现并测试”“已接入求解循环”“计划功能”，不把子链或事实投影说成原题求解。

## 开发方式

- 开始前：读本文件、`doc/project_structure.md`、`doc/api_reference.md` 和 `git status`；用 3–6 条说明本次修改的文件与计划。
- 按 TP 族批量实现，而不是按单题；每个 TP 配 2–3 道真实题测试，并补必要的边界测试。
- 用指标衡量进度：解析覆盖率、搜索覆盖率（有界搜索能到达正确答案的比例）、轨迹数量、dev 准确率。每批报告受影响的指标。
- 先搜索再引用 API 或路径；保持现有风格和明确错误处理；不覆盖未提交的修改，不泄露凭据，不添加未请求的网络调用。
- 先跑最快的相关测试；只有风险扩大时才扩大验证范围。
- 每批结束时运行轨迹导出 `python3 -m src.conic_solver.eval.trajectories export`（v3 全体，冻结代码快照，约 1–1.5 小时），再用 `... trajectories compare 旧版.jsonl 新版.jsonl` 逐题比较新增、丢失和新错题，在批次记录中报告覆盖率、精确率与变化。轨迹集只由导出命令生成，不手工修改；`data/trajectories/` 默认不进 git，只在里程碑（如 P3 开始前、投稿前）用 `git add -f` 提交固定版本。

## 记录与提交

- 每个 TP 族（或一个核心模块）在 `docs/核心开发/` 留一份简短记录：范围、关键设计、指标变化、剩余限制。
- `dev_record.md` 每批追加一条简短条目，第一项链接对应记录文件。
- `doc/project_structure.md` 只记录新核心的模块职责、阶段与接入状态，每批只更新受影响的行。
- `doc/api_reference.md` 记录 `src/conic_solver/` 的重要模块、入口函数、数据结构与约定（RM 字段、`Update`、闭包规则、状态值、抽取规则）。新增或修改这些接口时同批更新，不列内部辅助函数。`doc/api_reference_EGR.md`、`doc/project_structure_EGR.md` 是旧流程的历史参考，不再更新。
- 勘误表 `data/answer_errata.json` 由 Claude 维护：发现参考答案错误或形式化与原题不一致时，经手算和回放核对后直接补入（写明依据与核对方式），并在批次记录中列出。原始数据文件不改；勘误只在轨迹构建与诊断时启用，dev/test 评测用官方答案。
- 回复默认中文。代码任务给出英文 commit summary（单行 ≤72 字符）和中文 description，包含：What changed（按文件简述）、Effect（新增能力与验证结果）、Next step。只有用户要求时才执行 commit。
