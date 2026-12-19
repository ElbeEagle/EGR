# Conic-Solver 论文术语与核心主线固定表

> 适用版本：`paper/kbs/paper_draft_v12.tex` 及后续修改  
> 用途：固定当前论文的英文核心术语、主线 Claims 与已淘汰表述，防止后续迭代修改中出现术语回潮或前后不一致。  
> 2026-12-19 更新：问题表示模型只保留符号表示；抽象描述子归入模式预测器；新增方向条件、软融合与执行模式。`paper_draft_v12.tex` 正文尚未同步，待改位置见第五节。

---

## 一、论文基础定位与范围

| 项目 | 固定内容 |
| --- | --- |
| 暂定题目 | `Solving Conic-Section Problems via Predefined Bidirectional Geometry--Algebra Transformation Patterns` |
| 目标期刊与风格 | `Knowledge-Based Systems (KBS)`；偏算法与知识系统研究，语言平实清晰、逻辑连贯 |
| 研究对象 | `conic-section problem`（$x=(F,g)$），聚焦高中数学教育场景中的四类曲线：`ellipse`、`hyperbola`、`parabola`、`circle` |
| 算法/框架名称 | `Conic-Solver` |

---

## 二、核心视角与主线 Claims

| 主题 | 固定英文术语 / 符号 | 核心表述口径（简要） |
| --- | --- | --- |
| 二次约束特性 | `quadratic curves` / `quadratic constraint` | 教育场景中的圆锥曲线由二次方程定义：几何性质丰富（焦点、准线、渐近线、切线、弦），同时方程最高为二次，代数表达式与计算保持简洁。 |
| 有限性与一致性依据 | `single geometric constraint`（intersecting a double circular cone with a plane） | 所有圆锥曲线受平面截双圆锥这一单一几何约束限定，因而只包含有限的代数形式与几何结构；由此推出双轨内的四类几何–代数变换亦有限，可在统一框架内预先定义。 |
| 表示缺口 | `unified representation form` | 现有研究缺乏统一的问题表示形式来同时覆盖不同圆锥曲线并直接关联其代数形式与几何结构。 |
| 核心推理视角 | `geometry--algebra dual-track reasoning`（简称 `dual-track reasoning`） | 解题沿两条互补且相互依赖的推理轨展开：`geometric reasoning track`（简称 `geometric track`）与 `algebraic reasoning track`（简称 `algebraic track`）。 |
| 认知理论背书 | `semiotic registers`（Duval, 2006；引用键 `duval2006cognitive`） | 区分轨内处理（`intra-register treatment`，对应 G2G、A2A）与跨轨转换（`cross-register conversion`，对应 G2A、A2G），作为双轨视角的认知学理支撑。 |
| 四类几何–代数变换 | `geometry--algebra transformations` | `G2G`（`geometric reasoning`，Geometry $\rightarrow$ Geometry，轨内）；`G2A`（`algebraization`，Geometry $\rightarrow$ Algebra，跨轨）；`A2A`（`algebraic computation`，Algebra $\rightarrow$ Algebra，轨内）；`A2G`（`geometric interpretation`，Algebra $\rightarrow$ Geometry，跨轨）。 |
| 求解形式化 | `problem representation evolution` / `dual-track solving principle` | 将圆锥曲线求解建模为由预定义几何–代数变换模式驱动的问题表示逐步演化过程（$R_0 \xrightarrow{P_0} R_1 \xrightarrow{P_1} \cdots \xrightarrow{P_{T-1}} R_T \xrightarrow{\mathrm{Extract}} \hat{a}$）。 |

---

## 三、Conic-Solver 核心模块术语

| 中文名称 | 固定英文术语 | 符号 | 简要说明 |
| --- | --- | --- | --- |
| 问题表示模型 | `problem representation model (RM)` | $R_t=(\mathcal{O}_t,\mathcal{R}_t,\mathcal{C}_t)$ | 只保留精确的符号表示：按对象绑定几何身份与代数表达，并记录关系、约束和来源。几何内容构成几何轨，代数内容构成代数轨。全文唯一的二元结构是双轨。 |
| 抽象描述子 | `abstract descriptors` | $\mathbf{b}_t=\phi(R_t,g)$ / $\mathcal{D}$ | 模式预测器的第一步，不属于问题表示。由 RM 与求解目标确定性计算出 35 个二值描述子，覆盖几何轨、代数轨与目标缺口。 |
| 方向条件 | `direction conditions` | $\rho(d\mid\mathbf{b}_t)$，$d\in\{$G2G, G2A, A2A, A2G$\}$ | 4 条，每个转换方向一条，说明何时需要该方向。统一原理：把条件从已知的轨带到缺少它的轨。每条列 1–2 个典型触发情形。 |
| 软融合 | `soft fusion` | $s_t(P_i)=\log p_\omega(P_i\mid\mathbf{b}_t)+\lambda\log\rho(d_i\mid\mathbf{b}_t)$ | 方向条件以权重参与排序，不做硬过滤，也不做方向优先重排；$d_i$ 为 $P_i$ 当前执行模式的方向，$\lambda$ 由验证集确定。**计划功能，尚未实现。** |
| 执行模式 | `execution mode` | — | 同一 TP 可正向或反向使用，方向按执行模式标注。例：TP 21 由 $a,b$ 构造渐近线为 A2G，由已知渐近线列斜率方程为 G2A；TP 27–29 同理。 |
| 答案就绪表示 / 答案抽取 | `answer-ready representation` / `answer extraction` | $R_T$ / $\hat{a}=\mathrm{Extract}(R_T,g)$ | 目标量已在问题表示中显式确定的终态，可直接抽取答案而无需进一步推导（`without further derivation`）。 |
| 变换模式 / 变换模式池 | 首次全称 `geometry--algebra transformation pattern (TP)`；后文简称 `transformation pattern` / `TP`；模式池 `transformation-pattern pool` | $P_i=\langle I_i,G_i,A_i,W_i\rangle$ / $\Lambda$（$K=80$，编号 `TP 0`–`TP 79`） | 预定义的 80 条可复用条件转换规则，涵盖跨轨转换（G2A、A2G）与轨内操作（G2G、A2A）；由前提、共享符号原语操作与写回规则组成，来源为高中解析几何原理与题目标准参考推导（`standard reference derivations of conic-section problems`）。 |
| 共享符号原语 | `shared symbolic primitives` | — | 基于 SymPy 封装的底层通用符号运算单元，供各 TP 复用。 |
| 模式预测器 | `pattern predictor` | $p_\omega(P_i \mid \mathbf{b}_t)$ | 由抽象描述子、方向条件和神经排序组成：先计算描述子，再融合方向权重与神经网络打分，输出 Top-$k$ 候选。 |
| 模式应用器 / 模式实例 | `pattern applicator` / `pattern instance` | $(P_i,\theta)$ | 在问题表示上将候选 TP 绑定到具体对象、校验几何与代数前提、执行符号运算写回结果并刷新描述子的符号验证执行模块。 |

---

## 四、已淘汰 / 禁用术语与写作红线

### 1. 术语替换对照（防回潮）

| 已淘汰 / 禁用表述 | 应替换为（当前规范） | 说明 |
| --- | --- | --- |
| `reasoning pattern (RP)` / `reasoning-pattern pool` | `geometry--algebra transformation pattern (TP)` / `transformation pattern (TP)` / `transformation-pattern pool` | 全文统一为 TP，消除与标题及四类变换的命名割裂。 |
| `pattern selector` | `pattern predictor` | 统一预测模块命名。 |
| `dual-layer` / `symbolic layer` / `abstract layer` | `problem representation model` / `abstract descriptors` | 避免与 `dual-track` 并列成两组二元结构；抽象描述子由 RM 计算得到，不是独立的表示层。 |
| $R_t^{\mathrm{sym}}$ / $R_t^{\mathrm{abs}}$ | $R_t$ / $\mathbf{b}_t$ | 随表示模型简化统一符号。 |
| `direction rules` | `direction conditions` | 与图、表中的写法一致，避免理解为硬性规则。 |
| `state-transform` | `problem representation evolution` / `dual-track solving principle` / `representation-update loop` | 全文不再使用 `state-transform`。 |
| `prior ... patterns` | `predefined ... patterns` | 避免引发贝叶斯先验概率歧义。 |
| `originate from`（圆锥起源表述） | `governed by a single geometric constraint: intersecting a double circular cone with a plane` | 强调本质约束而非几何起源故事。 |
| `no single explicit expression`（一般二次方程/离心率通式讨论） | `lack a unified representation form` | 统一落在问题表示层面，避免与纯数学通式混淆。 |
| `without hidden theorem deductions` | `without further derivation` | 准确表达“不再需要进一步推导”。 |
| `reference derivations`（单用） | `standard reference derivations of conic-section problems` | 明确指代题目的标准参考推导过程。 |

### 2. 禁用风格与生硬词汇红线

- **避免偏数学理论、偏工程或生硬直译/压缩词**：禁止出现 `parameter degrees of freedom`、`first-order and second-order algebraic closure`、`decision criteria`、`explicit criteria`、`algorithmic value`、`turn ... into an executable mechanism`、`plane--cone`、`predefinable`、`low-order`、`low-complexity`、`high-cost`、`hard-coded`、`human knowledge`。
- **句式与格式规范**：
  - 一句话一个核心主张，避免单句塞入过多并列元素或多重命题；
  - 正文不随意使用大写、加粗、斜体（`\emph`）或随意分点；
  - 避免反复使用“名词 + 符号同位语”及在英文介词短语中直接夹杂符号（如 `in $R_t$`、`for $g$`）；
  - 避免反复使用 `Because ...` 与 `rather than ...` 句式。

---

## 五、待同步与待验证事项（2026-12-19）

**正文待同步**

1. 摘要、引言、贡献 2–3：删去 `dual-layer`，改为“RM 按对象绑定几何与代数”；描述子、方向条件和神经排序共同回答 when，TP 与应用器回答 how。
2. §4.2 只保留符号表示；描述子的定义和两张表移入 §4.4，并在 §4.4 增加方向条件与软融合。§4.5、Procedure 1–2、Algorithm 1 和实验小节同步换符号。
3. Fig. 4 按新的表示结构重画，去掉上下两层。
4. TP 21 在示例表中为 G2A、在分类表中为 A2G，需按执行模式统一。
5. A2G 定义为“把方程或结果读成几何身份或对象”；从四类变换表的 G2A 一行删去 `Identify parameter roles`。
6. 摘要中的 `no single explicit expression` 改为 `lack a unified representation form`。

**待验证，完成前不写成结论**

1. 在执行验证过的轨迹上统计 4 条方向条件的覆盖率与精确率。
2. 消融实验：只用神经排序、加软融合、按方向优先重排。论文只主张方向条件使决策可解释；是否提升准确率以实验为准。
3. 80 个 TP 的四方向分类按执行模式重新核对，45/15/10/10 及语料占比随之更新。
