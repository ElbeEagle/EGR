# Conic-Solver Paper Figures (v2 — Monochrome Academic Style)

> 目标期刊：*Knowledge-Based Systems (KBS)*  
> 视觉规范：纯黑白 + 极浅中性灰底，Times / Serif 学术排版风格，严格对齐 `paper_terminology_and_claims.md` 术语规范。  
> 当前版本为 Nano Banana 精绘视觉定稿（1344×756 px, PNG, 300 DPI 元数据）；待确认画面细节后，可进一步生成**全元素原生可编辑 PowerPoint (`.pptx`)** 与 **纯矢量 600 DPI 出版级 `.pdf`**。

---

## 1. Fig. 1 — Dual-Track Problem Representation Evolution Principle
- **文件**：`fig1_solving_principle_v2.png`
- **对应章节**：Section 3.3 (`\subsection{Solving principle}`)，直接具象化 Eq. (3)
- **LaTeX 标签建议**：`\label{fig:solving_principle}`
- **推荐英文 Caption**：
  > Dual-track problem representation evolution principle for conic-section problem solving. Governed by the single double-cone intersection constraint, solving advances step by step ($R_0 \xrightarrow{P_0} R_1 \xrightarrow{P_1} \cdots \xrightarrow{P_{T-1}} R_T$) along coupled geometric and algebraic tracks via predefined bidirectional transformation patterns covering G2G, G2A, A2A, and A2G until an answer-ready representation $R_T$ is reached. Dotted callouts highlight the three core requirements addressed by Conic-Solver in Section 4.

---

## 2. Fig. 2 — Overall Architecture of Conic-Solver
- **文件**：`fig2_conic_solver_overview_v2.png`
- **对应章节**：Section 4.1 (`\section{Conic-Solver}` $\rightarrow$ `\subsection{Overview}`)
- **LaTeX 标签建议**：`\label{fig:overview}`
- **核心呈现要素**：
  1. 双轨推理（Symbolic Layer 内显式呈现 `Geometric Track` $\updownarrow$ `Algebraic Track` 精确绑定，及底部 `Verified Dual-Track Update`）；
  2. 四类几何–代数变换（Transformation-Pattern Pool 内的 2×2 `G2G / G2A / A2G / A2A` 结构）；
  3. 双层问题表示模型（上层 `Abstract Layer` 服务于模式选择，下层 `Symbolic Layer` 服务于模式执行，由 $\phi$ 确定性刷新）；
  4. 80-TP 模式池定位（向上提供候选空间，向下提供模式定义）；
  5. `Pattern Predictor` 与 `Pattern Applicator` 解耦闭环。
- **推荐英文 Caption**：
  > Overall architecture of Conic-Solver. The framework decouples abstract-layer pattern selection (upper plane) from symbolic-layer verification and execution (lower plane) across three stages. In the dual-layer problem representation model ($R_t$), the symbolic layer anchors algebraic expressions to geometric objects across the geometric and algebraic tracks, while the abstract layer summarizes geometric cues, algebraic progress, and goal deficits for selection. Drawing from the predefined pool of 80 transformation patterns spanning G2G, G2A, A2A, and A2G, the pattern predictor ranks top-$k$ candidates and the pattern applicator binds, verifies, and executes a valid update before refreshing the abstract layer until $R_t$ becomes answer-ready.

---

## 3. Fig. 3 — Transformation Decision and Verified Symbolic Execution Workflow
- **文件**：`fig3_decision_execution_v2.png`
- **对应章节**：Section 4.4 (`\subsection{Pattern predictor}`) 与 Section 4.5 (`\subsection{Pattern applicator}`)
- **LaTeX 标签建议**：`\label{fig:decision_execution}`
- **核心呈现要素**：
  - **Step 1**：双轨条件感知（Symbolic Layer $\xrightarrow{\phi}$ 35 维 Abstract Layer，分 Geometric-Track 19 / Algebraic-Track 6 / Goal-Deficit 10 三大观测维度）；
  - **Step 2**：转换判断机制（`Learned Neural Pattern Predictor` $p_\omega$ 经 Execution-Verified Replay 训练，捕获 80 条预定义 TP 在 A2G / G2G / G2A / A2A 四类适用条件下的非线性路由规律）；
  - **Step 3**：符号验证执行（双层嵌套循环遍历候选 $P_i \in \mathcal{C}_t$ 与角色绑定 $\theta \in \Theta_i$，经前置校验与一致性/唯一性双菱形关卡后写回并记录溯源）。
- **推荐英文 Caption**：
  > Workflow of geometry--algebra transformation decision and verified symbolic execution in Conic-Solver. Step 1 extracts 35 binary descriptors across geometric-track, algebraic-track, and goal-deficit observations from the current symbolic layer. Step 2 employs a neural pattern predictor trained via execution-verified replay to rank top-$k$ candidate patterns from the 80 predefined TPs, capturing the dual-track applicable regimes across A2G, G2G, G2A, and A2A (dashed box; detailed in Section 4.3). Step 3 verifies each ranked candidate on the symbolic layer through role binding, precondition checking, constrained symbolic execution, and provenance-tracked write-back, safely rejecting inapplicable, conflicting, or undetermined instances.

---

## 4. 配套结构同步清单（待定稿后执行）
- 移除 Section 5.1 中冗余的 `fig:algorithm_flowchart` 占位框（由 `Algorithm 1` + Fig. 2 + Fig. 3 共同承担）；
- 如需升级 Section 5.2 例题轨迹图（Fig. 4），可统一迁移至纯黑白灰矢量风格并将术语同步为 `R_0/R_1/R_2` 与 `TP 9 / TP 17`；
- 确认 Fig. 1–Fig. 3 内容与排版无误后，再生成全元素原生可编辑 `.pptx` 源文件与 600 DPI 纯矢量 `.pdf`。
