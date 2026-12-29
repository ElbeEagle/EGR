# Conic-Solver 论文术语与核心主线固定表

> 适用版本：`paper/kbs/paper_draft_v12.tex` 及后续修改  
> 用途：固定当前论文的英文核心术语、主线 Claims 与已淘汰表述，防止后续迭代修改中出现术语回潮或前后不一致。  
> 2026-12-19 更新：问题表示模型只保留符号表示；抽象描述子归入模式预测器；新增方向条件、软融合与执行模式。正文同步情况见第五节（`paper_draft_v13.tex`）。
> 2026-12-28 更新（与导师讨论后确定）：transformation 统一改为 transition；geometry--algebra correspondence 改为 geometry--algebra binding；应用器原有的 object/role binding 改为 object mapping / object matching；有限性依据由截圆锥改为二次约束加教育范围（Observation 1、Proposition 1）。前三项术语已在 `paper_draft_v14.tex` 与 `figure_v5/` 全文同步；有限性依据随 §3 修订稿写入，摘要、引言与结论待后续统一。
> 2026-12-29 更新：求解原理改为 `representation--transition loop`（§3.4、摘要、引言、贡献、结论已同步）；图改用 `figure_v6/`（新符号、去掉轨道阴影条、Fig. 1 重画为循环），`figure_v5/` 保留为备份。

---

## 一、论文基础定位与范围

| 项目 | 固定内容 |
| --- | --- |
| 暂定题目 | `Solving Conic-Section Problems via Predefined Bidirectional Geometry--Algebra Transition Patterns` |
| 目标期刊与风格 | `Knowledge-Based Systems (KBS)`；偏算法与知识系统研究，语言平实清晰、逻辑连贯 |
| 研究对象 | `conic-section problem`（$x=(F,g)$），聚焦高中数学教育场景中的四类曲线：`ellipse`、`hyperbola`、`parabola`、`circle` |
| 算法/框架名称 | `Conic-Solver` |

---

## 二、核心视角与主线 Claims

| 主题 | 固定英文术语 / 符号 | 核心表述口径（简要） |
| --- | --- | --- |
| 二次约束特性 | `quadratic curves` / `quadratic constraint` | 教育场景中的圆锥曲线由二次方程定义：几何性质丰富（焦点、准线、渐近线、切线、弦），同时方程最高为二次，代数表达式与计算保持简洁。 |
| 有限性依据 | `quadratic constraint` + 教育范围（`standard position`；Observation 1 / Proposition 1） | 高中课程中的圆锥曲线：由二次方程定义；通常处于标准位置，形状由一到两个参数确定；各几何角色可直接由这些参数算出（不用 `closed-form`），求解主要只需一次、二次方程与不等式。由此推出反复出现的几何–代数转换有限，可预先定义（Proposition 1，无理论证明，以模式池覆盖率实证检验）。截圆锥只用一句话说明四类曲线属于同一族（`one family of curves`），不再作为有限性依据。 |
| 表示缺口 | `unified representation form` | 现有研究缺乏统一的问题表示形式来同时覆盖不同圆锥曲线并直接关联其代数形式与几何结构。 |
| 核心推理视角 | `geometry--algebra dual-track reasoning`（简称 `dual-track reasoning`） | 解题沿两条互补且相互依赖的推理轨展开：`geometric reasoning track`（简称 `geometric track`）与 `algebraic reasoning track`（简称 `algebraic track`）。 |
| 认知理论背书 | `semiotic registers`（Duval, 2006；引用键 `duval2006cognitive`） | 区分轨内处理（`intra-register treatment`，对应 G2G、A2A）与跨轨转换（`cross-register conversion`，对应 G2A、A2G），作为双轨视角的认知学理支撑。 |
| 四类几何–代数转换 | `geometry--algebra transitions`（轨内 `intra-track transition`，跨轨 `cross-track transition`） | `G2G`（`geometric reasoning`，Geometry $\rightarrow$ Geometry，轨内）；`G2A`（`algebraization`，Geometry $\rightarrow$ Algebra，跨轨）；`A2A`（`algebraic computation`，Algebra $\rightarrow$ Algebra，轨内）；`A2G`（`geometric interpretation`，Algebra $\rightarrow$ Geometry，跨轨）。写入内容：G2G 为几何条件；A2A 为代数条件；G2A 为已有几何对象的代数关系；A2G 为新的几何角色及其对应的代数值。 |
| 求解原理 | `dual-track solving principle` / `representation--transition loop` | 求解是问题表示与转换模式之间的循环：每一轮依据两条轨上已建立的条件和求解目标，从固定的模式池中选择一个 TP 并应用到表示上，记录的新条件决定下一次选择；表示达到 answer-ready 时退出（式 `eq:solving_loop`：$P_t=\mathrm{Choose}(R_t,g,\Lambda)$，$R_{t+1}=\mathrm{Apply}(R_t,P_t)$）。各轮依次应用的模式及其记录的条件构成推导 $\tau$，是循环的输出，不是求解模型本身。不写“本原理是 Yu 2023 state–action 范式的实例”。 |

---

## 三、Conic-Solver 核心模块术语

| 中文名称 | 固定英文术语 | 符号 | 简要说明 |
| --- | --- | --- | --- |
| 问题表示模型 | `problem representation model (RM)` | $R_t=(\mathcal{O}_t,\mathcal{R}_t,\mathcal{C}_t)$ | 只保留精确的符号表示：按对象组织几何角色与代数表达，记录二者之间的绑定（binding），并记录关系、约束和来源。不包含求解目标 $g$。几何内容构成几何轨，代数内容构成代数轨。全文唯一的二元结构是双轨。 |
| 几何–代数绑定 | `geometry--algebra binding` | 图中为双线双箭头 | 代数表达附着到它所描述的几何对象或角色上，如 $a=2$ 绑定到双曲线 $G$ 的半实轴。RM 记录、保持绑定（`binds` / `maintains bindings`）；初始化建立第一批绑定，每次 transition 创建新的绑定（`create`）：A2G 新建几何角色并把算出的值绑定上去，G2A 把新的代数关系绑定到已有几何对象。 |
| 几何条件 / 代数条件 | `geometric condition` / `algebraic condition` | 图中为带焦点的小椭圆 / 带“=”的方程标签（`figure_v6` 起；黑色实心为本步或本轮新增条件） | 四张图的统一图例用语。几何条件包括对象、角色、属性与关系；代数条件包括方程、参数值、坐标与约束。图中不再用灰色阴影条表示两条轨，改为灰色细引线（末端圆点）指向表示内部的上、下两部分。 |
| 抽象描述子 | `abstract descriptors` | $\mathbf{b}_t=\phi(R_t,g)$ / $\mathcal{D}$ | 模式预测器的第一步，不属于问题表示。由 RM 与求解目标确定性计算出 35 个二值描述子，覆盖几何轨、代数轨与目标缺口。 |
| 方向估计器 | `direction estimator` | $\rho(\delta\mid\mathbf{b}_t)$，$\delta\in\{$G2G, G2A, A2A, A2G$\}$ | 模式预测器的组件之一：判断需要哪类转换，输出四个方向的权重 `direction weights`，不选定单一方向。内部依据是四条方向条件；权重由回放训练步中相同条件组合下各方向的出现次数加平滑估计。 |
| 方向条件 | `direction conditions` | $c_\delta(\mathbf{b}_t)$ | 方向估计器内部的四条判断式，由领域知识写定，不作模块名使用。说明哪些条件已建立、哪些仍缺失。 |
| 模式排序器 | `pattern ranker` | $p_\omega(P_i\mid\mathbf{b}_t)$ | 模式预测器的组件之二：给 80 个 TP 打分，判断哪个具体模式适合当前条件组合。由多层感知机实现，从执行验证过的训练步中学习。名称前不加 `neural`。 |
| 软融合 | `soft fusion` | $s_t(P_i)=\log p_\omega(P_i\mid\mathbf{b}_t)+\lambda\log\rho(\delta_i\mid\mathbf{b}_t)$ | 方向估计器以权重参与排序，不做硬过滤，也不做方向优先重排；$\delta_i$ 为 $P_i$ 当前执行模式的方向，$\lambda$ 由验证集确定。**计划功能，尚未实现。** |
| 执行模式 | `execution mode` | — | 同一 TP 可正向或反向使用，方向按执行模式标注。例：TP 21 由 $a,b$ 构造渐近线为 A2G，由已知渐近线列斜率方程为 G2A；TP 27–29 同理。 |
| 答案就绪表示 / 答案抽取 | `answer-ready representation` / `answer extraction` | $R_T$ / $\hat{a}=\mathrm{Extract}(R_T,g)$ | 目标量已在问题表示中显式确定的终态，可直接抽取答案而无需进一步推导（`without further derivation`）。 |
| 转换模式 / 转换模式池 | 首次全称 `geometry--algebra transition pattern (TP)`；后文简称 `transition pattern` / `TP`；模式池 `transition pattern pool` | $P_i=\langle I_i,G_i,A_i,U_i\rangle$ / $\Lambda$（$K=80$，编号 `TP 0`–`TP 79`） | 预定义的 80 条可复用条件转换规则，涵盖跨轨转换（G2A、A2G）与轨内操作（G2G、A2A）；由前提、共享符号原语操作与更新规则（`update rule`，$U_i$）组成，来源为高中解析几何原理与题目标准参考推导（`standard reference derivations of conic-section problems`）。 |
| 共享符号原语 | `shared symbolic primitives` | — | 基于 SymPy 封装的底层通用符号运算单元，供各 TP 复用。 |
| 模式预测器 | `pattern predictor` | $p_\omega(P_i \mid \mathbf{b}_t)$ | 由方向估计器和模式排序器组成，二者共用抽象描述子；软融合合并两者输出，得到 Top-$k$ 候选。 |
| 模式应用器 / 模式实例 | `pattern applicator` / `pattern instance` | $(P_i,\theta)$，$\theta$ 为 `object mapping`；候选列表 $\mathcal{Q}_t$ | 在问题表示上将候选 TP 映射到具体对象（阶段名 `object matching`）、校验几何与代数前提、执行符号运算并把结果记录到问题表示的符号验证执行模块；描述子在下一步由预测器重新计算。 |

---

## 四、已淘汰 / 禁用术语与写作红线

### 1. 术语替换对照（防回潮）

| 已淘汰 / 禁用表述 | 应替换为（当前规范） | 说明 |
| --- | --- | --- |
| `reasoning pattern (RP)` / `reasoning-pattern pool` | `geometry--algebra transition pattern (TP)` / `transition pattern (TP)` / `transition pattern pool` | 全文统一为 TP，消除与标题及四类变换的命名割裂。 |
| `pattern selector` | `pattern predictor` | 统一预测模块命名。 |
| `write-back rule` / `write back` / $W_i$ | `update rule` / `record ... in the representation` / $U_i$ | 避免工程化用语；Procedure 3 的阶段名为 `Representation Update`。 |
| `formalize`（用于转换或模式） | `characterize` / `summarize` / `encode` / `construct` | `formalize` 只用于形式化求解原理（solving principle / solving as representation evolution）。 |
| `geometric identity` / `curve identity` / `parameter identity` | `geometric role` / `curve type` / `parameter assignment` 或 `parameter relation` | 几何身份统一称角色；参数对应用 assignment，恒等式类关系用 relation。 |
| `known / missing`（方向条件语境） | `established / missing` | 与 RM 条目“已建立”的用词一致；`known` 仅保留在普通数学叙述中（如 known midpoint）。 |
| `commit` / `committed`（步骤或模式） | `apply` / `applied`（必要时 `record`） | 避免工程化用语。 |
| `dual-layer` / `symbolic layer` / `abstract layer` | `problem representation model` / `abstract descriptors` | 避免与 `dual-track` 并列成两组二元结构；抽象描述子由 RM 计算得到，不是独立的表示层。 |
| $R_t^{\mathrm{sym}}$ / $R_t^{\mathrm{abs}}$ | $R_t$ / $\mathbf{b}_t$ | 随表示模型简化统一符号。 |
| `transformation`（转换、模式、方向、类型） | `transition` / `transition pattern` / `transition direction` / `transition type` | 2026-12-28 确定。`transition` 为专用术语，不再随意用于泛指“过渡、步骤衔接”。Duval 的跨表征转换仍称 `conversion`。 |
| `geometry--algebra correspondence` / RM `maintains the correspondence ...` | `geometry--algebra binding` / RM `binds ... to ...` / `maintains bindings` | 2026-12-28 确定，强调绑定由 transition 动态创建。 |
| 应用器 `role binding` / `object binding` / `bound objects` | `object matching`（阶段）/ `object mapping`（$\theta$）/ `matched objects` | `bind` 只用于几何–代数绑定，避免两义。 |
| `closed-form`（几何角色表达） | `can be computed directly from these parameters` / `a fixed formula or a standard solving procedure` | 避免抽象用词。 |
| `direction rules` | `direction conditions` | 与图、表中的写法一致，避免理解为硬性规则。 |
| `neural ranking` / `neural pattern ranker` / `direction conditions`（作模块名） | `pattern ranker` / `direction estimator` | 两个组件统一使用对称的模块名。 |
| `state-transform` / `problem representation evolution` / `evolution process` / `a sequence of choices`（指求解原理） | `dual-track solving principle` / `representation--transition loop` | 2026-12-29 确定：求解原理写成循环，不写成序列。 |
| `prior ... patterns` | `predefined ... patterns` | 避免引发贝叶斯先验概率歧义。 |
| `originate from` / `governed by a single geometric constraint`（作为有限性依据） | `are all obtained by intersecting a double circular cone with a plane, so they belong to one family of curves`（仅一句） | 有限性依据改为二次约束加教育范围。 |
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

## 五、同步与待验证事项（2026-12-20）

**已在 `paper_draft_v13.tex` 中同步**：摘要、引言、贡献、§3.2–3.3、§4、§5、实验与结论中的旧双层用语；TP 21 的方向矛盾；A2G 与 G2A 的定义；Fig. 1–4。

**待验证，完成前不写成结论**

1. 实现方向估计器与软融合，并在执行验证过的轨迹上统计 4 条条件的覆盖率与精确率。
2. 消融实验：$\lambda=0$（只用模式排序器）、按方向硬过滤、完整软融合。论文只主张方向估计器使决策可解释；是否提升准确率以实验为准。
3. 80 个 TP 的四方向分类按执行模式重新核对，45/15/10/10 及语料占比随之更新。
4. 算法流程图（§5.1）仍为占位。
