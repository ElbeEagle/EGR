# Conic-Solver 核心图设计分析（Fig. 1–3）与方法结构调整建议

> 依据：[paper_draft_v12.tex](file:///Users/ebeleagel/Documents/GitHub/EGR/paper/kbs/paper_draft_v12.tex)、[paper_terminology_and_claims.md](file:///Users/ebeleagel/Documents/GitHub/EGR/paper/kbs/paper_terminology_and_claims.md)、[Geometry-Algebra perspective.md](file:///Users/ebeleagel/Documents/GitHub/EGR/paper/doc/Geometry-Algebra%20perspective.md)、[figure_v2](file:///Users/ebeleagel/Documents/GitHub/EGR/paper/kbs/figure_v2/README_figures_v2.md)，以及对 [train_with_models.json](file:///Users/ebeleagel/Documents/GitHub/EGR/data/train_with_models.json)（5,322 道带模型序列的题）的统计。
> 注意：数据集中的 `models` 是弱标注，下文统计只作为“设计依据的线索”，正式写入论文前需要在执行验证过的回放轨迹上重算。

---

## 0. 一句话结论

1. **你的两个设想都对，而且应该一起做。** 它们合起来解决了论文当前最大的结构问题：论文声称现有工作没有研究“**何时（when）**、**如何（how）**进行几何–代数转换”，但方法只用一个黑盒神经网络回答了“when”。
2. 调整后的主线变成一一对应的结构：

| 核心需求（Fig. 1 中的 Req.） | 回答的问题 | 模块 |
| --- | --- | --- |
| Req. 1 几何–代数精确对应 | 状态是什么 | **问题表示模型 RM**（只保留符号表示，按对象绑定几何与代数） |
| Req. 2 预定义双向转换 | 有哪些转换可用 / **how** | **变换模式池**（80 TPs）+ **模式应用器** |
| Req. 3 选择合适的转换 | **when** 转、往哪个方向转、用哪个模式 | **抽象描述子 → 方向规则 → 神经模式预测器** |

3. 三张图形成“逐级放大”的关系，彼此不重复：Fig. 1 看整个求解过程（时间轴），Fig. 2 看一次迭代（模块闭环），Fig. 3 看一次决策（when/how 的内部机制），Fig. 4 看一道具体题。

---

## 1. 设想一分析：双轨推理 vs 双层表示是否冲突

### 1.1 冲突确实存在

现在论文里有两组“二元结构”，而且都挂在“表示”上：

| | 二元结构 | 区分的依据 | 当前位置 |
| --- | --- | --- | --- |
| dual-track | 几何轨 / 代数轨 | 知识的**内容**（几何角色 vs 代数表达） | 视角 + 符号层内部 |
| dual-layer | 符号层 / 抽象层 | 信息的**粒度**（精确 vs 摘要）和**用途**（执行 vs 选择） | 表示模型 |

读者会遇到三个困惑：

- **名字撞车**：“dual-track”和“dual-layer”都叫 dual，审稿人很难记住哪个是核心贡献。
- **图上嵌套成 2×2**：v2 Fig. 2 里，符号层里面又分几何轨和代数轨，抽象层里面又分 geo-track cues 和 alg-track progress。轨道在两层里各出现一次，读者需要自己理清两条正交轴。
- **抽象层本质上不是状态**：$R_t^{\mathrm{abs}}=\phi(R_t^{\mathrm{sym}},g)$ 是从符号层确定性计算出来的，不含任何独立信息。把它定义成表示的一层，在概念上不够准确；它更像决策模块的输入特征。

### 1.2 建议：RM 只保留符号表示，抽象描述子归入决策部分

**调整后的定义**

- **RM = 双轨表示本身。** $R_t=(\mathcal{O}_t,\mathcal{R}_t,\mathcal{C}_t)$ 按对象组织。每个对象条目同时记录几何部分（类型、朝向、角色、关系）和代数部分（方程、参数、约束），并保存来源记录。
  - 只读所有条目的几何部分，得到**几何轨状态**；只读代数部分，得到**代数轨状态**；同一条目连接两部分，就是**几何–代数绑定**。
  - 这样，RM 在结构上直接对应双轨视角，四类转换也可以直接定义为 RM 上的信息流动：G2G 在几何部分内部，A2A 在代数部分内部，G2A 从几何部分到代数部分，A2G 反向。
- **抽象描述子 = 决策用的“共同语言”。** $\mathbf{b}_t=\phi(R_t,g)\in\{0,1\}^{35}$ 不再叫 layer，而是 Transformation decision 的第一步。它的定位比“神经网络输入”更高：
  1. 描述**当前状态**：几何轨已建立了什么、代数轨已建立了什么、目标还缺什么；
  2. 是**方向规则的书写语言**：规则用描述子的组合来表达（见 §2）；
  3. 是**神经预测器的输入**。

  也就是说，描述子的三组设计（geo 19 / alg 6 / goal 10）正好对应判断“往哪个方向转”所需的三个问题：条件在哪条轨上已建立、哪条轨需要它、目标缺什么。这让 35 个描述子的设计有了依据，而不只是经验特征。

**这样调整的好处**

- 全文只剩一组二元结构（几何轨 / 代数轨），它是论文的视角，贯穿表示、转换和决策。
- “在抽象上决策、在精确表示上执行”这一点仍然保留，只是从“表示的两层”改成“**决策与执行分离**”。这属于系统流程，不再和表示中的双轨混在一起。
- 符号更简单：$R_t^{\mathrm{sym}}$ 和 $R_t^{\mathrm{abs}}$ 统一为 $R_t$ 和 $\mathbf{b}_t$。

**代价与对策**

| 代价 | 对策 |
| --- | --- |
| 贡献 2 少了“dual-layer”这个卖点 | 把表示的创新点落在“按对象绑定几何角色与代数表达，并记录来源”，直接回应 gap “lack a unified representation form”。抽象描述子并入贡献 3（决策机制），反而更有分量。 |
| 需要较多改写（摘要、引言、§4.2、§4.4、实验 §6.4、术语表） | 见 §5 的改写清单。实验中的描述子分组消融仍然有效，只需改名。 |

**命名建议**：RM 保留 `problem representation model (RM)`，不要再造 “dual-track RM” 之类的新名词，在定义中说明它由几何部分和代数部分按对象绑定。描述子保留 `abstract descriptors`，向量记作 $\mathbf{b}_t$。§4.4 改名为 `Transformation decision`，内含 descriptors → direction rules → pattern predictor。

---

## 2. 设想二分析：规则判断转换方向 + 神经网络预测模式

### 2.1 为什么必须补规则

- 论文的 gap 写的是 “have not systematically investigated **when and how** to perform geometry--algebra transformations”。目前“how”有 TP 和应用器回答，“when”只有 MLP。审稿人一定会追问：**判断依据是什么？**
- 现有 Table 5（`tab:transformation_rules`）已经用文字写了四类转换的适用条件，但它只是说明，没有在算法中使用。把它变成可执行的规则，“when”才真正成为方法贡献。
- 这也符合 KBS 的偏好：知识规则（可解释、可检查）和学习模型（覆盖长尾、处理组合多样性）分工明确。

### 2.2 数据给出的两条证据（弱标注统计）

**证据 A：方向层面有稳定的规律，适合写成规则。**

- 94.9% 的首步是 A2G（5,048/5,322）：先把方程读成几何身份，再使用它。
- 72% 的题同时包含 G2A 和 A2G，85% 的题使用两类及以上转换。这说明跨轨转换频繁，值得作为核心问题来研究。
- 问准线的题中，85% 使用 TP 27–29；问渐近线的题中，90% 使用 TP 21；问离心率的题中，78% 以 TP 13/77 结束。

**证据 B：模式层面差异大，不适合手写规则。**

- 有交点或弦时，只有 43% 使用韦达、判别式或 TP 78；有中点时，47% 使用点差或中点公式；有切线时，30% 使用切线类 TP；问范围的题中，50% 使用不等式或判别式类 TP。
- 同样的题目特征之后，具体模式选择很分散。手写“特征 → 模式”会变成逐题处理（case-by-case），这正是你担心的。

→ 结论：**规则只负责判断方向（4 类），神经网络负责在方向内选择具体模式（80 个）。** 这种由粗到细的分工有数据依据，不是随意设计。

### 2.3 新发现：同一个 TP 可能对应不同方向，规则需要按执行模式判断

- TP 21 共出现 955 次，其中 601 次题目已给出渐近线（用已知渐近线反求 $b/a$，实际是 **G2A**），只有 197 次是由 $a,b$ 构造渐近线（**A2G**）。
- TP 27–29 共出现 917 次，其中 294 次题目已给出准线（反向使用）。
- 代码中 RM21 已经区分正向和反向模式（见 [09_参数关系与渐近线正向实现记录.md](file:///Users/ebeleagel/Documents/GitHub/EGR/docs/%E5%BC%80%E5%8F%91%E8%A7%84%E6%A0%BC/09_%E5%8F%82%E6%95%B0%E5%85%B3%E7%B3%BB%E4%B8%8E%E6%B8%90%E8%BF%91%E7%BA%BF%E6%AD%A3%E5%90%91%E5%AE%9E%E7%8E%B0%E8%AE%B0%E5%BD%95.md)）。
- **论文当前不一致**：Table 6（`tab:transformation_examples`）第 2 行把渐近线斜率匹配标成 G2A，而 Table 7 把 TP 21 归为 A2G。

**建议**：TP 分类表仍按主导方向统计（45/15/10/10）。决策时给少数双向模式的每个执行模式各标一个方向，例如 TP 21：正向 A2G、反向 G2A。这还能补强论点：**转换方向由当前状态决定，即已知信息在哪条轨上**，不是模式本身固定的。这正是需要规则来判断的原因。

### 2.4 规则的统一原理与初稿

**统一原理（建议作为 Fig. 3 和 §4.4 的核心句）**

> A transformation carries a condition from the track where it is established to the track where it is needed. The goal-deficit descriptors indicate what is needed; the geometric-track and algebraic-track descriptors indicate where it is already established.

这个原理把四类转换写成“来源轨 × 目标轨”的 2×2 结构：

| 条件已建立在 \ 需要在 | 几何轨 | 代数轨 |
| --- | --- | --- |
| **几何轨** | G2G（换一种更简单的几何关系） | G2A（把几何关系写成方程） |
| **代数轨** | A2G（把方程或结果解读为几何对象） | A2A（继续计算） |

**规则初稿（8 条，按方向分组；最终数量应由数据挖掘确定，预计 6–9 条）**

| # | 规则 | 描述子条件（G=几何轨，A=代数轨，D=目标缺口） | 方向 | 典型 TP（模式） |
| --- | --- | --- | --- | --- |
| R1 | 先识别身份再使用 | G：曲线已声明，但朝向或参数身份未确定；A：曲线方程已有 | A2G | 3–10, 75 |
| R2 | 实例化所需角色 | D 或某个待用关系需要焦点、准线、渐近线或交点情况，但 G 中没有；A：决定它的参数已建立 | A2G | 21正, 27–29正, 66–67 |
| R3 | 把已知几何关系代数化 | G：已有关系（点在曲线上、已知渐近线或准线、切线、垂直、给定离心率或焦距）；A：还没有对应方程；参数身份已确定 | G2A | 21反, 29反, 38–39, 61, 76 |
| R4 | 联立直线与曲线 | G：直线与曲线相交（弦、交点、中点）；A：还没有联立方程或点差关系 | G2A | 78, 40, 44–46, 72–74 |
| R5 | 写出目标表达式 | D：目标量是几何量（$e$、焦半径、弦长、距离）；A：所需参数已建立 | G2A | 13, 16–17, 50–53 |
| R6 | 用定义或定理简化 | G：定义构型完整（点＋焦点＋准线，点＋两焦点，焦点三角形）；D：目标是该构型上的度量 | G2G | 2, 47–49, 56–57, 68–71 |
| R7 | 补全参数关系 | A：同一曲线的 $\{a,b,c,e\}$ 中已知两个；D 或待用模式需要第三个 | A2A | 11, 12, 77 |
| R8 | 求根、求值、求范围 | A：已有联立后的二次方程或目标表达式；D：值、长度或范围仍未解决 | A2A | 41–43, 65, 63–64, 79 |

**规则的构造方法（写进论文，用来回应“规则是手工拍脑袋”的质疑）**

1. 在训练集上用应用器回放，得到执行验证过的 $(\mathbf{b}_t,\ \text{执行模式的方向})$ 样本对；
2. 对每个方向分别挖掘高频描述子组合，例如深度不超过 3 的决策树或关联规则；
3. 按解析几何原理把挖掘结果合并成少量规则，每条规则写清数学理由；
4. 报告每条规则的覆盖率和精确率，作为论文中的一张表。

### 2.5 规则与神经预测器如何结合

推荐做**软约束加回退**，不做硬过滤：

1. 规则根据 $\mathbf{b}_t$ 给出允许的方向集合 $\mathcal{A}(\mathbf{b}_t)$，可以同时包含多个方向；
2. 神经预测器 $p_\omega(P_i\mid\mathbf{b}_t)$ 训练方式不变；
3. 候选排序：方向属于 $\mathcal{A}(\mathbf{b}_t)$ 的模式排在前面，组内按 $p_\omega$ 排序；其余模式按 $p_\omega$ 排在后面，作为回退；
4. 应用器逐个验证候选；轨迹记录 $(\text{rule}, \text{direction}, P_i, \theta)$。这样每一步都能解释“为什么在这里跨轨”，对教学场景很有价值。

这形成一个三级由粗到细的筛选：**80 个 TP →（规则）一个或几个方向 →（神经网络）top-$k$ →（应用器）1 个验证通过的实例**。

**需要补充的实验**：(i) 规则覆盖率和精确率表；(ii) 消融：只用 NN / 规则＋方向内穷举 / 规则＋NN；(iii) 效率：每步尝试的候选数和拒绝率；(iv) 案例：规则给出的解释。

> [!IMPORTANT]
> 实现状态：按 [project_structure.md](file:///Users/ebeleagel/Documents/GitHub/EGR/doc/project_structure.md)，新绑定链尚未接入 35 维描述子和选择器（旧流程是 28 维）。方向规则和按模式标注方向都属于**计划功能**，正式写入论文前需要实现并完成实验。推理时规则只读取 $\mathbf{b}_t$，不能使用参考答案或 gold 序列。

---

## 3. 三张图的分工（逐级放大）

| 图 | 位置 | 对应尺度 | 回答的问题 | 视觉主体 | 不应出现的内容 |
| --- | --- | --- | --- | --- | --- |
| Fig. 1 | §3.3 | 整个求解过程（时间轴） | 圆锥曲线题如何求解、求解器需要满足什么 | $R_0\to R_T$ 双轨演化 + 3 个需求 | 具体模块 |
| Fig. 2 | §4.1 | 一次迭代 | 哪些模块、各自做什么、如何形成闭环 | RM（双轨＋绑定）居中，决策与执行环绕 | 规则细节、公式 |
| Fig. 3 | §4.4–4.5 | 一次决策 | when：往哪个方向转；how：怎样执行并验证 | 方向规则（菱形判断）+ 由粗到细的筛选 | 完整规则表（放 Table） |
| Fig. 4 | §5.2 | 一道题 | 端到端轨迹 | 抛物线例题 | 与 Fig. 3 使用同一例题 |

**统一的图形符号**（三张图都用，读者只需学一次）：○ = 几何条件，□ = 代数表达，↕ = 对象绑定，◇ = 规则或验证判断。四类转换用图标表示：○→○ G2G，○→□ G2A，□→□ A2A，□→○ A2G。

---

## 4. 各图具体设计

### 4.1 Fig. 1（保留，只做小改）

当前 v2 已经很好。三处可选的小改：

1. **把需求标注挂到对应的图形元素上**，不要随意放在 $R_0$、$R_2$、$R_4$ 下面：Req. 1 指向 ↕ bind 箭头，Req. 2 指向转换箭头 $P_t$，Req. 3 指向一个“选择点”。
2. **让“选择”可见**：在某个 $R_t$（如 $R_3$）画 2–3 条浅色虚线候选箭头（G2G / G2A / A2A），其中一条实线表示被选中，并标一个小问号。Req. 3 就有了直观含义。
3. Req. 3 文字改成 `Decide when and how to transform`，与新主线一致。

### 4.2 Fig. 2：Conic-Solver 总体结构

**v2 的问题**：两层表示内部又嵌两条轨（概念嵌套）；四类转换只是池子里的四个标签，看不到它们在两条轨之间移动信息；Stage 1/2/3 的编排让图看起来像普通流水线；箭头类型太多。

**新设计思路**：RM（双轨＋绑定）放在中央。上方横带是**决策（when）**，在抽象描述子上进行；下方横带是**执行（how）**，在精确表示上进行；变换模式池作为知识库放在右侧，同时连接两条横带。

```
 ┌──────────────── DECISION: which transformation, in which direction (abstract) ────────────────┐   ┌───────────────────┐
 │ [Abstract descriptors b_t]  →  [Direction rules]        →  [Neural pattern predictor]  ─top-k─┼──▶│ Transformation-   │
 │  Geo │ Alg │ Goal (35 bits)    ○→□  □→○  ○→○  □→□ admitted   p_ω over 80 TPs                 │   │ pattern pool Λ    │
 └──────▲──────────────────────────────────────────────────────────────────────────┬──────────────┘   │                   │
        │ φ (abstract)                                                             │ candidates       │ ○→○ G2G   10      │
 ┌──────┼───────────── EXECUTION: bind, verify, execute, write back (exact) ───────▼──────────────┐   │ ○→□ G2A   45      │
 │ x=(F,g) → [Init] → ┌──── Problem representation model R_t ────┐ ◀─commit─ [Pattern applicator]◀┼───│ □→□ A2A   10      │
 │                    │ Geometric track   ○ G   ○ l   ○ A          │          bind→verify→         │   │ □→○ A2G   15      │
 │                    │                   ↕     ↕     ↕   (bind)   │ ──read─▶ execute→write back   │   │ ⟨G_i, A_i, W_i⟩   │
 │                    │ Algebraic track   □     □     □            │                               │   └───────────────────┘
 │                    └───────────────┬───────────────────────────┘                               │
 │                                    ▼ answer-ready? ── yes ──▶ Extract ──▶ (â, τ)                │
 └──────────────────────────────────────────────────────────────────────────────────────────────┘
```

要点：

- **RM 画成两条水平轨道**，与 Fig. 1 一致。几何轨上画对象（hyperbola G、line l、point A），代数轨上画对应表达，用 ↕ 连接。可以只标对象名，不写公式。这样“绑定”和“双轨”一眼就能看出来，而且和 Fig. 1 的区别清楚：Fig. 1 是抽象的 G/A 符号随时间演化，Fig. 2 是某一时刻按对象绑定的表示。
- **四类转换出现两次，各有作用**：在模式池中，四个图标加数量表示“知识按方向组织”；在 commit 箭头上标 `verified G2G / G2A / A2A / A2G update`，表示“执行结果写回双轨”。
- **决策带用浅灰底，执行带用白底**。“在抽象上决策、在精确表示上执行”通过版面直接表达，不需要再称为两层表示。
- 每个模块右上角标小号 ①②③，对应 Fig. 1 的 Req. 1/2/3：RM 对应 ①，模式池对应 ②，决策带对应 ③。两张图之间就有了直接呼应。
- 线型只用三种：粗实线表示主循环（φ → 决策 → 候选 → 执行 → 写回），细实线表示读取，虚线表示知识访问。

**Caption 草稿**

> Overall architecture of Conic-Solver. The problem representation model (center) binds the geometric description and the algebraic description of each object, so its two parts form the geometric track and the algebraic track. At each step, the decision part (shaded) abstracts the representation into dual-track descriptors, admits transformation directions by rules, and ranks candidate patterns with a neural predictor. The execution part binds, verifies, and executes the candidates on the exact representation and writes the verified update back to the two tracks. The transformation-pattern pool supplies both parts with 80 predefined patterns organized by the four transformation types. The loop stops when the representation becomes answer-ready.

### 4.3 Fig. 3：转换的判断（when）与执行（how）

**v2 的问题**：中间列写的是 “Learned neural pattern predictor”，四个菱形放在虚线框里，表示的却是神经网络学到的规律。读者看不出系统究竟凭什么判断 G→A 还是 A→G。主体仍是 MLP 的结构（35→64→128→64→80），这不是本文的亮点。

**新设计**：参考 UDfSolver Fig. 2 的三列加虚线分隔布局，以论文的贯穿例题（双曲线渐近线求 $m$）为线索，用两个状态对照说明**同一道题在不同状态下转换方向不同**。

```
  Current representation          ┊  WHEN — direction rules + pattern ranking            ┊  HOW — verified execution
                                  ┊                                                      ┊
  R_0  Geo: hyperbola G, line l   ┊  "Carry a condition from the track where it is       ┊  ┌ For each candidate (P_i, mode) ┐
       (asymptote of G)           ┊   established to the track where it is needed"       ┊  │ Bind roles θ                    │
       Alg: x²/4 − y²/m² = 1,     ┊                                                      ┊  │ ◇ precondition G_i holds?  ✗→ next
            5x − 2y = 0, m > 0    ┊  ◇ R1 expression given, identity missing?  ✓(R_0) → □→○ A2G
       Goal: m                    ┊  ◇ R2 needed role absent, params known?         → □→○ A2G │ Execute A_i (shared primitives) │
         │ φ                      ┊  ◇ R3/R4 relation not yet algebraized?   ✓(R_1) → ○→□ G2A │ ◇ unique & consistent?    ✗→ next
  b_0 [Geo ■■□ | Alg □□ | Goal ■] ┊  ◇ R5 goal expressible, params ready?            → ○→□ G2A │ Write back W_i + provenance     │
                                  ┊  ◇ R6 definition simplifies target?             → ○→○ G2G │   (rule, direction, P_i, θ)     │
  R_1  Alg adds: a = 2, b = m     ┊  ◇ R7/R8 equations solvable, goal open?         → □→□ A2A └─────────────────────────────────┘
  b_1 [Geo ■■□ | Alg ■□ | Goal ■] ┊             │ admitted directions                          ┊          ▼
                                  ┊  Neural predictor p_ω(P_i | b_t), reordered by directions  ┊   R_{t+1} (R_1 ; then m = 5)
                                  ┊   R_0: TP 5 (A2G) …    R_1: TP 21-reverse (G2A) …     ┊
  ───────────────────── coarse-to-fine:  80 TPs → admitted directions → top-k → 1 verified instance ─────────────────────
```

要点：

- **视觉中心是规则列**，菱形用 ✓ 标出在哪个状态下触发，例如 R1 在 $R_0$ 触发，R3 在 $R_1$ 触发。读者直接看到：**同一条渐近线，$a,b$ 未提取时先 A2G，提取后转为 G2A**。这正是 §4.2 原文中已有的论证，现在被画了出来。
- 顶部放统一原理的一句话；描述子条只画三段（Geo / Alg / Goal）和少数几个激活位，不展开 35 个。
- 神经预测器只画成一个小框，强调它在规则允许的方向内排序，不画网络层数。
- 应用器列沿用 v2 的双循环和双菱形，但写回时记录 `(rule, direction, P_i, θ)`，突出可解释的轨迹。
- 底部一条细长的由粗到细的筛选带：80 → 方向子集（如 G2A 的 45 个）→ top-$k$ → 1。
- **例题分工**：Fig. 3 用双曲线题（论文 Eq. 3 的贯穿例题），Fig. 4 用抛物线题，避免重复。这需要先解决 §2.3 中 TP 21 的方向标注问题。

**Caption 草稿**

> How Conic-Solver decides and executes a geometry--algebra transformation, illustrated with the hyperbola problem in Equation (3). The current representation is abstracted into geometric-track, algebraic-track, and goal-deficit descriptors. Direction rules admit the transformation directions that carry a needed condition from the track where it is established: at $R_0$ the hyperbola equation is given but its semi-axes are not identified, so an A2G step is admitted; at $R_1$ the semi-axes are known and the given asymptote has no algebraic counterpart, so a G2A step is admitted. Within the admitted directions, the neural predictor ranks candidate patterns, and the pattern applicator binds, verifies, and executes them on the exact representation, recording the rule, direction, pattern, and binding of each committed step.

---

## 5. 正文需要同步的改动（确认方案后再执行）

| 位置 | 改动 |
| --- | --- |
| 摘要、引言第 6 段、贡献 2–3 | “dual-layer RM” 改为 “RM 按对象绑定几何与代数”；补充 “abstract descriptors + direction rules + neural predictor” 回答 when，“TP + applicator” 回答 how |
| §3.2 | 在四类转换之后加入统一原理（来源轨 → 目标轨）；可以在 `tab:projections` 中加一列 “Triggered when” |
| §4.2 | 删去抽象层小节；$R_t=(\mathcal{O}_t,\mathcal{R}_t,\mathcal{C}_t)$；说明几何部分 / 代数部分 / 绑定 / 来源记录 |
| §4.3 | 说明少数模式双向执行，按执行模式标注方向；修正 TP 21 的标注不一致 |
| §4.4 改名 Transformation decision | 4.4.1 抽象描述子（原 Table 3、4 移到这里）；4.4.2 方向规则（由 `tab:transformation_rules` 改写成规则表，加覆盖率和精确率）；4.4.3 神经预测器与结合方式 |
| §4.5 | 轨迹记录增加规则和方向 |
| §6 | 新增规则分析和三组消融；`Pattern selection from the abstract layer` 改名 |
| 术语表 | 删除 `dual-layer`、$R_t^{\mathrm{sym}}/R_t^{\mathrm{abs}}$；新增 `direction rules`、`execution mode` |

---

## 6. 出图方式建议

- **定稿不要用图像生成模型直接出图。** v2 是 1344×756 的 PNG：按 KBS 通栏宽度（约 190 mm）计算只有约 180 dpi，文字也不能编辑。建议用 TikZ 或 draw.io/PowerPoint 绘制矢量图，导出 PDF。图像生成只用于构图探索。
- 统一规范：单色；决策区用一档浅灰；无衬线或与正文一致的衬线字体，印刷后字号不小于 7 pt；三种线型；全文使用同一套 ○/□/↕/◇ 图标。

---

## 7. 需要你确认的决策

1. 是否采用“RM 只保留符号表示，抽象描述子归入决策部分”的结构？
2. 规则与神经网络用**软约束加回退**（推荐），还是硬过滤？
3. 是否接受**按执行模式标注方向**（解决 TP 21、27–29 的双向使用）？
4. Fig. 3 用双曲线贯穿例题、Fig. 4 用抛物线例题的分工是否可以？
5. 规则数量先按 8 条初稿推进，还是先在回放轨迹上挖掘、统计后再定？
