

---

## 2026.01.10上午

工作1:将数据集train.json提取出process项
> 存储定位："data/train_process.txt"

工作2:从process项中，已初步总结出常见的定理、操作
> 存储定位："model/model.md"

**下一步**：需确定最终要选取的定理和操作，一起设定为模型库，建立模型库id的json文件
**后续还需的工作**：再建立模型库的json文件，构建好每个模型的id, input, output, constraints(匹配条件)

## 2026.01.10下午

确定最终的定理、操作，建立模型库id的json文件。
> 存储定位："model/conic_model_ids.json"

**已确定80个模型，覆盖90%的题目**
```
一、曲线定义模型（ID: 0-2）
二、标准方程模型（ID: 3-10）
三、参数关系与离心率（ID: 11-15）
四、焦半径与通径（ID: 16-20）
五、渐近线相关（ID: 21-24）
六、第二定义与准线（ID: 25-29）
七、焦点三角形（ID: 30-32）
八、抛物线焦点弦（ID: 33-36）
九、参数方程与切线（ID: 37-40）
十、韦达定理系列（ID: 41-43）
十一、点差法（ID: 44-46）
十二、三角形定理（ID: 47-49）
十三、弦长公式（ID: 50-51）
十四、距离与坐标（ID: 52-55）
十五、三角形面积（ID: 56-58）
十六、向量运算（ID: 59-62）
十七、不等式（ID: 63-64）
十八、判别式（ID: 65-67）
十九、三角形特殊定理（ID: 68-71）
二十、直线方程（ID: 72-74）
二十一、圆相关（ID: 75-76）
二十二、高级技巧（ID: 77-79）
```
**下一步**：将process转换为模型的序列组合。

## 2026.01.10晚上

工作1：将 train_process.txt 拆分为10份 (par1~part10)
> 存储定位："data/data_process/train_process_part_1.txt"，共10个文件。

工作2：调用LLM仔细分析每一个process的推理过程，将它们转换为模型序列。
> 存储定位："data/data_process/process_models_part_1.json"，共10个文件。

eg:
```json
"2": "双曲线\frac{x^{2}}{4}-\frac{y^{2}}{m2}=1(m>0)的渐近线方程为y=\pm\frac{m}{2}x直线5x-2y=0的方程可化为y=\frac{5}{2}x,所以,m=5."
```
转换为：
```json
"2": [5, 7, 9, 21],
```

**下一步**：
* 将10个转换后的 模型序列组合 文件，进行合并，并与原数据集进行整合。
* 同时还需检验 转换后的 模型序列组合 文件，是否正确。（待考虑）

---

## 2026.01.11下午

工作1: 修正 "process_models_part_1.json" 部分的潜在问题。

工作2: 将10个 "process_models_part_x" 合并到 "train.json" 中，形成 "train_with_models.json"。
> 存储定位："data/train_with_models.json"，共10个文件。




## 2026.01.11晚上

验证定理序列提取是否准确：

将相关文件 "conic_model_ids.json" "train_with_models.json" "train.json" 经由 "sample_problems.py" 抽样得到 "sampled_problems.md"。

再交由LLM分析得到"verification_report.md"。

> 存储定位："scripts/process_to_model/sample_problems.py"

> 存储定位："data/sampled_problems.md" "data/verification_report.md"

发现有~80%正确率，部分术语如各个双曲线、平行垂直有一点混淆，有时会漏抓取一点步骤。

---

## 2026.01.12晚上

通过关键字检索（圆锥曲线名称，关键信息），发现有680个样本有明显错误（双曲线认错、序列为空）

> 存储定位："scripts/process_to_model/analyze_alignment.py"
> 存储定位："data/verify_doc/analysis_report.md" "data/verify_doc/analysis_results.json"

此外抽样了500个样本由LLM进行细致分析，有些小问题

> 存储定位："data/verify_doc/sampled_problems.md"
> 存储定位："data/verify_doc/detailed_sequence_analysis.md"


## 2026.01.12晚上

工作1:将680个有明显错误的样本，提取出"text"和"process"，形成一个json文件，让LLM来重新分析process对应的models，避免之前的错误。
> 存储定位："data/data_process/train_process_error.json"

工作2:让LLM来重新分析process对应的models，针对之前出现的问题，这次特别注意了：
* 切线/判别式模型：正确添加了模型 76（圆切线条件）、65-67（判别式相关）
* 离心率模型：确保包含模型 13（离心率公式）和 77（齐次化求离心率）
* 曲线类型识别：准确区分双曲线（模型5、6、12、21等）、椭圆（模型3、4、11等）、抛物线（模型7-10、2等）
> 存储定位："data/data_process/process_models_error.json"


**下一步**：
* 再次检验这680个样本还是否有明显的错误（双曲线认错、序列为空），仍然可以仅通过关键字检索（圆锥曲线名称，关键信息）进行检验。
* 同时可能还需要再调用llm，抽样分析一下对这680个样本重新生成的models，是否会存在模型过度（冗余）的情况。

---

## 2026.01.13下午

工作1:将这680个样本替换回"train_with_models"，生成新的json文件。
> 存储定位："data/train_with_models_v2.json"

工作2:初步分析问题状态state的建模方案

---

## 2026.01.15上午

工作1:拟定了"定模型库构建"和"题目状态构建"的方案。
> 存储定位："doc/module0_model_library.md", "doc/module1_state_construct.md"

工作2:梳理了"项目整体流程框架"，及"思路+创新点"
> 存储定位："doc/project_workflow.md", "doc/创新点+论文思路.md"


## 2026.01.15下午

工作1:实现了状态模块的核心数据结构 ("SymbolicState", "AbstractState")。
> 存储定位："src/state/symbolic_state.py", "src/state/abstract_state.py"

工作2:实现了状态构造器StateConstructor，负责构建和更新双层状态表示
> 存储定位："src/state/state_constructor.py"

工作3:实现了"定理模型库"基类，实现了两个模型(Model 5-双曲线标准方程参数提取, Model 21-双曲线渐近线)
> 存储定位："src/theorems/base_model.py", "src/theorems/models/model_005.py", "src/theorems/models/model_021.py"

其他相关代码文件：
> 状态验证-"scripts/verify_state_construction.py", 
> 模型测试-"scripts/test_models.py"

**下一步**：
* 继续实现高频模型 
    * Model 3 - 椭圆标准方程
    * Model 11-13 - 参数关系+离心率
    * Model 7, 9 - 抛物线标准方程

---

## 2026.01.16

工作1: 实现了6个模型(Model 3,7,9,11,12,13)


---

## 2026.01.17下午
> 开发日志："dev_logs/stage2_models_batch6_report.md"

工作1: 到目前总共实现了30个模型: [0-13, 16, 17, 19, 21, 22, 24, 29, 41-43, 47, 53, 56, 62, 63, 75];
> 存储定位："src/theorems/models/model_xxx.py"

**下一步**：
* 增强方程解析（支持非标准形式）
* 优化前置条件（提高适用性）
* 修复已知问题（样本6, 16等）
* 目标：成功率突破60%

---

2026.01.18上午
> 开发日志："dev_logs/stage2.1_optimization_report.md"

工作1: 状态构造器增强，自动参数提取，自动应用标准方程模型 (3-10)。
> 存储定位："src/state/state_constructor.py" (_extract_equation_parameters)

工作2: 实现方程标准化（EquationNormalizer）
   - 支持 `y = x²/4` → `x² = 4y`
   - 支持 `x²/3 - y² = 1` → `x²/3 - y²/1 = 1`
   - 支持 `4x² + 9y² = 36` → `x²/9 + y²/4 = 1`
> 存储定位："src/state/equation_normalizer.py"


2026.01.18下午
> 开发日志："dev_logs/stage2.2_expansion_optimization.md"

工作1: 实现了10个高频模型: [54, 32, 57, 78, 14, 61, 46, 65, 79, 70]。到目前总共实现了40个模型。


工作2: 优化一些模型的前置条件，适应不同题目的形式，提高匹配成功率 (Model 13, 62, 63, 32, 24; Model 0, 3, 11, 9, 56, 61)

**下一步**：
* Module 3 - 训练数据构造器 / 神经网络训练

---

2026.01.19下午
> 开发日志："dev_logs/stage2.3_integration_report.md"

工作1: 核心功能实现-StateSequenceBuilder: 标准化状态序列构建器
> 存储定位："src/state/state_sequence_builder.py"

工作2: 系统化测试框架，测试了63个样本（数据集中有模型序列的全部样本），211个推理步骤全部执行，135个成功的状态转换。
> 存储定位："tests/integration_test.py", "outputs/integration_test_results.json"

**下一步**：
* 进入Module 3 - 训练数据构造器


---

2026.01.20
> 开发日志："dev_logs/module3_training_completion.md"

工作1: 核心功能实现 - 最大熵模型选择器（P(model|state) 分类器）
> 存储定位："src/selector/model_selector.py", "src/selector/trainer.py"

工作2: 构建了分类器的训练和测试的框架
> 存储定位："scripts/selector/train.py", "scripts/selector/test.py"

相关说明文档：
> "src/selector/README.md", "src/selector/USAGE.md"

**下一步**：
* 训练分类器并测试
* 准备Module 4 - 推理引擎


---

2026.02.10
> 开发日志："dev_logs/module4_stage1_completion.md"

工作1: 实现Module 4 阶段1 - 基础推理引擎
核心组件（~800行代码）:
✅ ReasoningResult - 推理结果数据结构
✅ ModelSelector - 模型选择器（Top-1 & Top-K策略）
✅ ReasoningEngine - 主推理引擎

> 存储定位：
```
src/reasoning/
├── __init__.py
├── reasoning_result.py
├── model_selector.py
└── reasoning_engine.py

scripts/reasoning/
└── test_reasoning_engine.py

dev_logs/
└── module4_stage1_completion.md (详细报告)
```

**下一步**：
* 修复初始完整度过高问题 - 某些问题初始就是1.0（StateConstructor自动应用了模型）
* 解答提取未实现 - 当前只是placeholder
* 模型应用失败 - 部分模型apply失败需要调试

---

2026.02.10
> 开发日志："dev_logs/module4_stage1_fixes.md"

工作1: 修复推理引擎3个关键问题
- ✅ 问题1: 初始完整度过高 → 提高阈值0.99 + 最小步数min_steps=1 + 基于applied_count判断
- ✅ 问题2: 解答提取未实现 → 实现QueryParser + AnswerExtractor（支持8种查询类型）
- ✅ 问题3: 模型apply失败 → 统一返回bool + 批量修复全部40个模型 + 排除已应用模型
> 新增文件："src/reasoning/query_parser.py", "src/reasoning/answer_extractor.py"

工作2: 修复推理引擎额外发现的问题
- ✅ 模型重复选择（死循环） → ModelSelector自动排除已应用模型
- ✅ completeness判断缺失LENGTH等类型 → 补全8种query_type的相关信息判断
- ✅ StateConstructor缺少update_abstract_state方法 → 新增便利方法
> 修改文件："src/reasoning/model_selector.py", "src/state/state_constructor.py"

工作3: 批量修复40个模型文件
- ✅ 全部40个模型的apply方法返回bool + try-except异常处理
> 工具脚本："scripts/utils/safe_fix_models.py"

测试结果：3/3 (100%)
- 双曲线渐近线 ✓ 答案: (y = pm*(1/sqrt(3))*x)
- 椭圆离心率 ✓ 答案: sqrt(2^2 - 1^2)/2
- 椭圆长轴长 ✓ 答案: 4

**下一步**：
* Module 4 阶段2：回溯机制、Conic10K批量测试、性能评估
* 在更多样本上验证成功率（目标40-60%）

---

2026.02.10（续）
> 开发日志："dev_logs/module4_stage2_batch_test.md"

工作1: 实现回溯机制
- ✅ apply失败时自动重试（最多3次/步），排除失败模型后选下一个候选
- ✅ 连续2步无法推进时提前终止
> 修改文件："src/reasoning/reasoning_engine.py"

工作2: 实现答案比较器
- ✅ 数值化eval（支持sqrt、分数、pm等），误差<1e-4视为正确
> 新增文件："src/reasoning/answer_comparator.py"

工作3: 批量测试 (200样本)
> 新增文件："scripts/reasoning/batch_test.py"
> 输出报告："outputs/reasoning/batch_test_report.json"

工作4: 尽力提取答案策略
- ✅ 即使completeness未达标，只要应用了模型就尝试提取答案
- ✅ 增强_evaluate_expression支持复合表达式（如 sqrt(2^2 - 1^2)）
- ✅ 改进completeness计算对LENGTH等查询类型的支持

**批量测试结果 (200样本)**:
```
推理成功率: 73.5% (147/200)
答案正确率: 2.5% (5/200)
平均推理步数: 8.2
速度: 965题/秒

按曲线类型:
  Ellipse:   69.0% 成功
  Hyperbola: 79.2% 成功
  Parabola:  82.1% 成功

答案错误分析 (142个成功但答案错):
  symbolic:          92 (参数含变量字母，无法数值化)
  numeric_mismatch:  35 (数值可算但推理路径错误)
  not_found:         15 (提取器无法定位答案)
```

**下一步**：
* 答案正确率提升：改进答案提取+符号计算
* 更多模型实现（当前40/80）→ 提升覆盖率
* 阶段3：三层熵架构

---

2026.02.10（续2）

工作1: 扩充模型库 40→52
- ✅ 实现12个高频缺失模型: [33,44,49,51,52,55,59,66,68,72,76,77]
- 涵盖: 直线方程、点到直线距离、勾股定理、弦长公式、点差法、斜率、向量点积、判别式、中线定理、圆相切、齐次化
> 新增文件: src/theorems/models/model_{033,044,049,051,052,055,059,066,068,072,076,077}.py

工作2: 三层熵架构实现
- ✅ EntropyEstimator: 启发式H(S)估计（基于completeness、参数、深度、特征覆盖度）
- ✅ InfoGain计算: H(S_current) - H(S_next)
- ✅ 综合评分策略: score = λ₁·P(Y|X) + λ₂·InfoGain - λ₃·H(Y|X)
- ✅ ModelSelector新增 'three_layer_entropy' 策略
> 新增文件: src/reasoning/entropy_estimator.py

工作3: 重新训练模型选择器 (v2)
- ✅ 全量训练数据生成: 5359样本 → 12460个训练样本（之前135个，增长92x）
- ✅ 训练完成: Top-1=57.1%, Top-3=78.8%, Top-5=86.0%
> 新增文件: data/train_state_model_v2.json, checkpoints/model_selector_v2.pth

**v2批量测试结果 (200样本)**:
```
推理成功率: 78.5% (157/200)  ← v1: 73.5%
答案正确率: 2.5% (5/200)
Equation成功率: 67.4%  ← v1: 55.8%
Value成功率: 93.0%  ← v1: 90.1%
```

**下一步**：
* 答案正确率提升（核心瓶颈：符号参数无法数值化）
* 三层熵策略性能优化（deepcopy开销大）
* 实现剩余28个模型

---


## 2026-09-23｜RM5→RM21 绑定执行小闭环

- **开发记录**：[docs/开发规格/07_RM5_RM21实现记录.md](docs/开发规格/07_RM5_RM21实现记录.md)
- **变更**：ID 2 固定执行 RM5→RM21，求得 m=5；加入对象／方程绑定、前提与实根筛选、事务提交、来源记录和受限回代。重复动作不新增状态，失败／多解不误提交。
- **新增文件**：`src/state/transition_state.py`、`src/solver/transition_primitives.py`、`src/theorems/bound_application.py`、`src/reasoning/bound_slice.py`、`tests/test_bound_transition_slice.py`。
- **更新文件**：`src/theorems/base_model.py`、`src/theorems/models/model_005.py`、`model_021.py`；同步开发规格，并保存诊断 trace。
- **验证**：当批记录为 79 passed（25 项新测试及 54 项相关回归）；命令、证据和范围见[开发记录](docs/开发规格/07_RM5_RM21实现记录.md)。不作为全系统准确率。
- **限制／下一步**：尚未接入旧求解器、轨迹构建器和选择器；RM21 新接口仅实现反向模式。建议下一批以 ID 9 检验多曲线关系，再分批扩展模型和轨迹。
- **释义补充（2026-10-03）**：`TransitionState` 保存题目与推理状态；`BoundAction` 指定模型及作用对象；`Proposal` 保存待提交变化；`BoundApplicator.apply` 校验并写入状态；`TransitionResult` 保存执行结果。`bound_slice.py` 组织固定动作回放，`transition_primitives.py` 提供解析／条件检查／实根筛选等计算。


## 2026-09-24｜整理开发导航与维护约定

- **开发记录**：无独立开发记录（文档维护）；
- **变更**：重写 [实现地图](doc/project_structure.md) 与 [关键接口](doc/api_reference.md)，区分前期原型、新绑定切片和后续计划；新增根目录 [AGENTS.md](AGENTS.md)，约定开发前回顾及开发后同步维护。旧开发记录原样保留，历史指标不作为当前结果。
- **范围**：仅上述三份文档及本日志，不修改运行时代码、数据或模型定义。
- **验证**：关键签名已对照代码；本地链接、API 最小示例、旧日志前缀保留检查及 `git diff --check` 通过。`python3 -m pytest -q tests/test_bound_transition_slice.py`：25 passed。
- **下一步**：按实现地图分批扩展；每批只更新受影响条目，避免重复维护完整功能清单。

## 2026-09-24｜ID 9 多曲线共焦点绑定执行

- **开发记录**：[docs/开发规格/08_ID9共焦点实现记录.md](docs/开发规格/08_ID9共焦点实现记录.md)
- **变更**：复用绑定／事务机制，新增共焦点关系与曲线框架、可追溯的类型条件；RM3→RM11→RM5→RM12 求得 t=9。关系实例化作为公共操作，由 RM12 显式调用。
- **文件**：更新 `src/state/transition_state.py`、`src/solver/transition_primitives.py`、`src/theorems/bound_application.py`、`models/model_003/005/011/012.py`（位于 `src/theorems/`）、`src/reasoning/bound_slice.py`；新增 `tests/test_bound_shared_focus.py`，调整旧绑定测试；同步 API、实现地图及规格，保存 v2 trace。
- **验证**：两条绑定链与相关旧接口回归合计 113 passed。命令、证据和范围见[ID 9 开发记录](docs/开发规格/08_ID9共焦点实现记录.md)。
- **限制／下一步**：仅原点中心、x 轴的标准椭圆—双曲线共焦点固定链，未接入旧求解器／选择器。下一批建议补 RM21 正向和 RM11/RM12 普通参数关系模式；再按案例扩展。
- **释义补充（2026-10-03）**：`FocusEquality` 记录两曲线共焦点关系，`CurveFrame` 记录所属方程的中心／轴向；`instantiate_shared_focus` 核验框架相容，将另一曲线已有 c² 用于目标曲线，并返回来源操作。关系记录自身不计算参数。


## 2026-09-24｜RM21 正向及 RM11/RM12 普通参数模式

- **开发记录**：[docs/开发规格/09_参数关系与渐近线正向实现记录.md](docs/开发规格/09_参数关系与渐近线正向实现记录.md)
- **变更**：RM11/RM12 共用参数提案，支持任意两个平方参数求第三个及三项表达式约束求标量；RM21 正向生成两条渐近线。应用器支持派生方程的原子提交与受限回代，查询读取完整方程对。
- **文件**：新增 `src/theorems/parameter_proposals.py`、`tests/test_bound_parameter_modes.py`；更新状态、应用器、RM11/12/21、固定链入口及接口／实现地图／开发规格，保存 ID 65 v3 trace。
- **验证**：本批 32 项测试；相关回归共 145 passed。真实题 ID 65、200、353 正向链通过，ID 2、ID 9 原链保持通过。命令及完整边界见[开发记录](docs/开发规格/09_参数关系与渐近线正向实现记录.md)。
- **限制／下一步**：参数模式消费已有平方参数事实，未扩展全部文本解析；渐近线正向仍限原点中心、x 轴。下一批建议补 y 轴 RM4/RM6；仍不接入选择器训练。
- **释义补充（2026-10-03）**：`parameter_proposals.py` 的 `parameter_proposal` 利用平方参数恒等式补全参数或求标量，返回更新提案；应用器负责提交。渐近线查询读取已生成的两条方程。


## 2026-09-24｜RM4/RM6 与 y 轴框架、渐近线

- **开发记录**：[docs/开发规格/10_Y轴标准模型实现记录.md](docs/开发规格/10_Y轴标准模型实现记录.md)
- **变更**：RM3–6 抽提共享标准参数提案；新增 RM4/RM6 绑定模式。框架、RM11/RM12 和 RM21 正反向支持 x/y 轴；固定链预检标准方向。修复动作枚举覆盖 `mode` 过滤参数的问题。
- **文件**：新增 `src/theorems/standard_proposals.py`、`tests/test_bound_y_axis.py`；更新公共运算、应用器、参数提案、RM3/4/5/6/21、固定链入口及文档；保存 ID 380 trace。
- **验证**：相关回归 173 passed，其中本批 28 项。ID 380/549 渐近线整链通过；ID 1516 仅参数子链通过，不计整题求解。详见[本批记录](docs/开发规格/10_Y轴标准模型实现记录.md)。
- **限制／下一步**：仍限原点中心、坐标轴对齐；未接入选择器。下一批建议明确 ID 5 抛物线及点归属参数恢复的执行模式后开发。
- **释义补充（2026-10-03）**：`standard_proposals.py` 的 `standard_proposal` 从绑定的椭圆／双曲线方程提取半轴平方、轴向和类型条件，供 RM3–6 共用；返回提案而非直接修改状态。


## 2026-09-27｜ID 5 抛物线参数恢复与焦半径

- **开发记录**：[docs/开发规格/11_ID5抛物线实现记录.md](docs/开发规格/11_ID5抛物线实现记录.md)
- **变更**：明确标准模型恢复参数／确认方向／输出焦点、RM17 计算焦半径、查询只读的边界。ID 5 固定 RM9→RM17 得到 5/4；四方向共用实现，不按方向假设过滤参数根。
- **文件**：新增 `src/solver/parabola_operations.py`、`src/theorems/parabola_proposals.py`、`tests/test_bound_parabola.py`；更新状态、绑定、RM7–10/17 和固定链入口；同步文档并保存 ID 5 v4 trace。
- **验证**：相关回归 204 passed，其中本批 31 项；覆盖真实题、四方向、条件不足、多解、冲突回滚及旧接口。测试辅助函数曾误用 pytest 的 setup 名称，重命名后消除启动错误。详见[开发记录](docs/开发规格/11_ID5抛物线实现记录.md)。
- **限制／下一步**：仅原点顶点、数值坐标点、一元系数恢复；未扩展准线或通用距离，也未接入选择器。下一批建议补 RM29 准线及点到直线距离，验证定义路径。
- **释义补充（2026-10-03）**：`parabola_operations.py` 提供标准系数提取、点代入残差及 p／焦点计算；`parabola_proposals.py` 的 `standard_parabola_proposal` 组织参数提取／点恢复，`focal_radius_proposal` 组织 RM17 焦半径计算。`PointCoordinates` 保存坐标，`PointOnCurve` 保存归属，`FocalDistanceQuery` 表示求点到焦点的距离。


## 2026-09-27｜ID 5 准线定义路径与公共距离操作

- **开发记录**：[docs/开发规格/12_ID5定义路径实现记录.md](docs/开发规格/12_ID5定义路径实现记录.md)
- **变更**：增加 RM29 准线、RM52 点到准线距离和 RM2 定义转换；复用并抽提抛物线标准属性校验，保留原 RM17 路径。ID 5 新固定链 RM9→RM29→RM52→RM2 得到 5/4。
- **文件**：新增 `src/solver/distance_operations.py`、`tests/test_bound_parabola_definition.py`；更新抛物线提案、绑定应用器、RM2/29/52、回放入口及 API／实现地图／规格，保存独立 v4 trace。
- **验证**：新增 23 项测试，相关回归 227 passed；真实 CLI 回放成功。详见[开发记录](docs/开发规格/12_ID5定义路径实现记录.md)。
- **限制／下一步**：公共距离支持一般数值直线，绑定入口暂限抛物线准线；下一批建议扩展真实一般直线案例和距离查询。未接入选择器／旧求解器。
- **释义补充（2026-10-03）**：`distance_operations.py` 的 `point_to_line_distance` 由数值点和直线方程计算精确距离；`directrix_proposal` 提出准线方程，`definition_proposal` 核验点及准线后，将既有准线距离作为焦半径提出。


## 2026-09-27｜RM52 独立直线绑定与距离查询

- **开发记录**：[docs/开发规格/13_一般直线距离实现记录.md](docs/开发规格/13_一般直线距离实现记录.md)
- **变更**：解析独立 Line 与点到直线查询；BoundAction 增加 line，RM52 复用通用距离提案，保留准线兼容；新增单步回放，trace 升为 v5。
- **文件**：新增 distance_proposals.py、test_bound_line_distance.py；更新 transition_state.py、bound_application.py、parabola_proposals.py、model_052.py、bound_slice.py 及接口／实现地图／规格和诊断轨迹。
- **验证**：新增 24 项，相关回归 251 passed；ID 5882/1253 显式事实投影距离为 4／10，仅诊断，不计原题求解。详见[开发记录](docs/开发规格/13_一般直线距离实现记录.md)。
- **限制／下一步**：仍限数值点到显式直线距离；建议下一批通过 ID 3723 衔接准线别名与 RM29 输出，继续暂缓选择器训练。
- **释义补充（2026-10-03）**：`distance_proposals.py` 的 `point_line_distance_proposal` 读取绑定点／线并调用公共距离计算，返回距离属性提案；`PointLineDistanceQuery` 记录要求哪个点到哪条直线的距离，不执行计算。


## 2026-09-29｜ID 3723 准线别名原题闭环

- **开发记录**：[docs/开发规格/14_ID3723准线别名实现记录.md](docs/开发规格/14_ID3723准线别名实现记录.md)
- **变更**：增加 DirectrixAlias 与共用身份解析；RM52 绑定并记录别名事实和 RM29 准线输出，查询只读。原题 RM9→RM29→RM52 得到 65/16，不改写输入或复制方程。
- **文件**：更新 transition_state.py、bound_application.py、distance_proposals.py、bound_slice.py；新增 test_bound_directrix_alias.py，同步 API／实现地图／规格及 ID 3723 v5 轨迹。
- **验证**：新增 16 项，相关回归 267 passed；原始 CLI 回放成功，见[开发记录](docs/开发规格/14_ID3723准线别名实现记录.md)。
- **限制／下一步**：多重别名和别名附加独立方程暂不合并；下一批建议明确焦点别名坐标实例化（ID 946／1793），继续复用距离链。
- **释义补充（2026-10-03）**：`DirectrixAlias` 保存“G 的准线就是 l”的身份关系；`line_bindings` 查找 l 对应的已有准线方程，供 RM52 使用，不重新计算准线。


## 2026-09-29｜ID 946／1793 焦点别名坐标实例化

- **开发记录**：[docs/开发规格/15_焦点别名坐标实现记录.md](docs/开发规格/15_焦点别名坐标实现记录.md)
- **变更**：FocusAlias 初态只记录身份；RM7–10 同步提出命名焦点坐标，应用器原子提交并记录来源。原准线固定链按提交后的坐标绑定 RM52，两道原题分别得到 1/8、1/4。
- **文件**：更新 transition_state.py、parabola_proposals.py、bound_application.py、bound_slice.py；新增 test_bound_focus_alias.py，维护接口／实现地图／规格，保存两份 v6 轨迹。
- **验证**：新增 15 项，相关回归 282 passed；已有坐标冲突整步回滚，来源与重复执行验证通过。详见[开发记录](docs/开发规格/15_焦点别名坐标实现记录.md)。
- **限制／下一步**：限抛物线有限实数焦点坐标，同一点多别名暂不合并；建议下一批先明确 ID 7260 的交点参数恢复职责。
- **释义补充（2026-10-03）**：`FocusAlias` 保存“G 的焦点就是 F”的身份关系；标准抛物线提案依据已计算的焦点位置提出 F 的 `PointCoordinates`，应用器检查一致性后提交。


## 2026-10-02｜ID 7260 交点事实与参数恢复职责设计

- **开发记录**：[docs/开发规格/16_ID7260交点与参数恢复设计.md](docs/开发规格/16_ID7260交点与参数恢复设计.md)
- **结论**：交点坐标是给定事实；抛物线恢复复用 RM7，直线恢复推荐 D5：RM72 点斜式一致性的受限反向模式，不将任意代入归为 RM78。D5 尚待确认。
- **文件**：新增 [ID 7260 设计](docs/开发规格/16_ID7260交点与参数恢复设计.md)，更新规格导航与实现地图；运行时代码／API 未改。
- **验证**：独立 SymPy 核验 a=2、p=2、焦点(1,0)、距离 2√5/5，两个恢复顺序均成立；不是执行器结果，本批未运行代码回归。
- **下一步**：确认 D5 后小批实现交点解析与参数恢复，再接通 Focus(G) 距离查询。


## 2026-10-02｜D5 确认及 ID 7260 参数子链

- **开发记录**：[docs/开发规格/17_ID7260参数子链实现记录.md](docs/开发规格/17_ID7260参数子链实现记录.md)
- **变更**：交点事实解析为同一内部点及两项归属；新增 RM72 recover_from_point，复用 RM7／公共计算／事务。无关未定约束保留，相关约束仍必须验证。用户修改的 models=[7,72,52] 已核对，数据文件未再编辑。
- **文件**：新增 line_proposals.py、test_bound_intersection_recovery.py；更新状态、应用器、model_072.py、接口／实现地图／D5 规格，保存两条参数轨迹。
- **验证**：新增 17 项，相关回归 299 passed；两个顺序均 a=2、p=2。详见[开发记录](docs/开发规格/17_ID7260参数子链实现记录.md)。
- **限制／下一步**：仅参数子链，原始 Focus(G) 距离查询未实现；下一批扩展该查询与 RM52 属性点绑定。
- **释义补充（2026-10-03）**：`line_proposals.py` 的 `recover_line_from_point` 利用已知点满足直线方程这一条件恢复一个参数，提出参数值、斜率和截距；已给交点坐标解析复用坐标／归属结构，不是求交点运算。


## 2026-10-02｜ID 7260 原始焦点距离查询闭环

- **开发记录**：[docs/开发规格/18_ID7260焦点距离闭环.md](docs/开发规格/18_ID7260焦点距离闭环.md)
- **变更**：新增 FocusLineDistanceQuery、RM52 point_role=focus 绑定，消费已提交焦点／框架／直线参数；原始固定链 RM7→RM72→RM52 得到 2√5/5，查询只读。
- **文件**：更新状态、应用器、距离提案、bound_slice.py；新增 test_bound_focus_line_distance.py、更新参数子链测试，维护接口／实现地图／规格，保存完整 v7 trace。
- **验证**：新增 15 项，相关回归 314 passed；原题 CLI 成功，反向参数恢复顺序亦验证。见[闭环记录](docs/开发规格/18_ID7260焦点距离闭环.md)。
- **限制／下一步**：固定回放而非自主模型选择；RM52 焦点模式限抛物线。下一批按职责表选择新的模型／真实案例扩展。
- **释义补充（2026-10-03）**：`FocusLineDistanceQuery` 指定要求哪条曲线的焦点到哪条直线的距离；`focus_line_distance_proposal` 读取既有焦点属性及直线参数，调用距离公式并返回 RM52 提案，不在查询读取中求参。


## 2026-10-02｜全 80 模型审计与下一组选型

- **开发记录**：[docs/开发规格/19_模型覆盖审计与下一组选型.md](docs/开发规格/19_模型覆盖审计与下一组选型.md)
- **变更**：新增 AST／数据审计工具，扫描80 ID、5357题；16 ID有绑定方法，其余64无绑定方法（不等于可执行覆盖）。比较离心率、切线、通径、消元／根关系及距离／中点候选，选定下一批 RM13 正向。
- **文件**：新增 scripts/audit/model_binding_inventory.py、[选型规格](docs/开发规格/19_模型覆盖审计与下一组选型.md)及两份 JSON 快照，更新职责索引、实现地图、规格导航；运行时 API 未改。
- **验证**：ID5988/7488/1586/4528 已执行标准模型→RM11/12 前置子链，独立数学 e 分别 √3/2、√2/2、√5/2、2；尚无 RM13 输出，不计原题已求解。审计结构与链接检查通过。
- **下一步**：按已写前提／输出契约实现 RM13 正向、查询读取和四题原始回放；范围与反向模式另批处理。


## 2026-10-03｜RM13 正向及四题离心率闭环

- **开发记录**：[docs/开发规格/20_RM13正向离心率实现记录.md](docs/开发规格/20_RM13正向离心率实现记录.md)
- **变更**：新增 derive_eccentricity 提案，严格消费既有平方参数；EccentricityQuery 只读；solve_eccentricity_slice 串联标准模型→RM11/12→RM13，四题原始输入闭环。
- **文件**：新增 eccentricity_proposals.py、test_bound_eccentricity.py；更新状态、应用器、model_013.py、bound_slice.py、API／实现地图／规格；保存四份 v7 trace 与新的结构审计快照。
- **验证**：新增20项，相关回归334 passed；四题结果 √3/2、√2/2、√5/2、2。见[记录](docs/开发规格/20_RM13正向离心率实现记录.md)。
- **下一步**：先明确 RM39／ID2106 切线契约，暂不扩展离心率范围和反向模式。
- **释义补充（2026-10-03）**：`eccentricity_proposals.py` 的 `derive_eccentricity` 核验已有平方参数并计算 e，返回离心率属性提案；`EccentricityQuery` 只记录要求哪条曲线的离心率。


## 2026-10-03｜RM39 切点验证与 ID 2106 切线闭环

- **开发记录**：[docs/开发规格/21_RM39抛物线切线实现记录.md](docs/开发规格/21_RM39抛物线切线实现记录.md)
- **变更**：明确四方向正确切线公式，新增 derive_tangent 与只读 TangentQuery；绑定实际点／曲线，执行时验证切点，原子提交派生切线及来源。固定 RM9→RM39 得到 y=−2x−1。
- **文件**：新增 tangent_proposals.py、model_039.py、test_bound_parabola_tangent.py；更新状态、应用器、定理库与 bound_slice.py，同步 API／实现地图／规格，保存 id2106_bound_trace.json。
- **验证**：新增 17 项、相关回归 351 passed；四方向与顶点使用独立梯度公式核验。见[开发记录](docs/开发规格/21_RM39抛物线切线实现记录.md)。
- **限制／下一步**：仅标准抛物线已知数值切点；旧无绑定接口不执行，派生切线尚未接入 RM52／交点链。下一批先明确消元／根关联契约再分步推进。
- **释义补充（2026-10-03）**：`tangent_proposals.py` 的实际函数名为 `derive_parabola_tangent`，负责验证点在抛物线上并生成切线方程提案（上文 derive_tangent 是动作模式名）；`TangentQuery` 记录指定曲线及切点，`model_039.py` 提供模型入口。


## 2026-10-03｜ID 6347 契约与 RM78 消元子步骤

- **开发记录**：[docs/开发规格/22_ID6347消元与根关联契约.md](docs/开发规格/22_ID6347消元与根关联契约.md)
- **变更**：明确消元、根对资格、韦达、弦长和只读查询的职责；实现 substitute_line_in_parabola、RM78 substitute_line 及 IntersectionReduction 原子提交。ID 6347 得到 x=y+1、y²−4y−4=0；不提前生成交点或弦长。
- **文件**：新增 intersection_operations.py、intersection_proposals.py、test_bound_intersection_reduction.py；更新状态、应用器、model_078.py 与维护文档，新增[契约](docs/开发规格/22_ID6347消元与根关联契约.md)和子步骤证据。用户修改的 RM39 原公式保留，修订旧文档说明。
- **验证**：新增 24 项、相关回归 375 passed；独立联立解核验根还原，覆盖退化／相切／无实交点与事务边界。
- **限制／下一步**：仅数值标准抛物线和独立直线；原始弦长查询未接入。下一批补 RM42/43 与实根对资格，再接 RM50；未知直线和命名根关联（ID56）后置。
- **释义补充（2026-10-03）**：`intersection_operations.py` 的 `substitute_line_in_parabola` 返回消元方程及坐标还原映射；`intersection_proposals.py` 的 `substitute_bound_line` 核验绑定并包装 RM78 提案。`LineSubstitution` 是公共计算返回值；`IntersectionReduction` 是附带对象及方程来源的消元结果记录，供后续根关系计算读取，本身不执行消元。


## 2026-10-03｜近期开发文档释义完善

- **开发记录**：无独立开发记录（文档维护）；
- **变更**：核对 09-24 至 10-03 的开发记录及 09-23 基础接口；实现地图分开解释计算与提案模块，API 补充核心函数／数据结构／查询的中文用途，旧日志保留并增加有日期的释义。
- **文件**：仅更新 doc/project_structure.md、doc/api_reference.md、dev_record.md；无运行时代码或数据变更。
- **验证**：链接、核心定义与源码对应、旧日志保留及差异格式检查；未重跑代码测试，历史测试数字不作为本次新结果。
- **后续**：每批按 AGENTS.md 的说明要求，在文档与 Commit description 中记录具体操作或保存内容。


## 2026-10-03｜ID 6347 根关系与弦长闭环

- **开发记录**：[docs/开发规格/23_ID6347根关系与弦长闭环.md](docs/开发规格/23_ID6347根关系与弦长闭环.md)
- **公共计算**：intersection_operations.py 增加 quadratic_coefficients（核验二次系数）、quadratic_root_relation（返回根和或积）、classify_quadratic_roots（返回判别式与不同实根数）；QuadraticRootStatus 保存资格计算结果。chord_length_from_relations 根据已知根和积与坐标映射计算弦长，不补做韦达。
- **模型组织与保存**：intersection_proposals.py 的 derive_root_relation 提出根关系和资格属性，derive_chord_length 消费已有属性并提出长度；model_042/043/050 负责入口转交，应用器统一提交到以消元事实 ID 为键的 properties，记录来源并处理冲突。
- **查询与回放**：ChordLengthQuery 只表示指定线／曲线的弦长目标，extract_answer 只读结果；solve_chord_length_slice 固定组织 RM78→RM42→RM43→RM50，ID 6347 原始查询得到 8。
- **文件**：新增 model_050.py、test_bound_chord_length.py、[闭环规格](docs/开发规格/23_ID6347根关系与弦长闭环.md)和 v8 轨迹；更新公共计算、提案、状态、应用器、RM42/43、定理库、回放入口及三份维护文档／规格导航。
- **验证**：新增 27 项、相关回归 402 passed；原题 CLI 成功，独立交点距离、顺序交换、水平／竖直线、相切／无实根／一次式、隔离和回滚通过。
- **限制／下一步**：数值标准抛物线与独立直线固定链；不生成命名交点，不代表自主选择。下一批明确 ID56 未知直线参数化、命名根关联与斜率非零条件。


## 2026-10-03｜ID56 参数化契约与命名直线初态

- **开发记录**：[docs/开发规格/24_ID56命名直线与参数化契约.md](docs/开发规格/24_ID56命名直线与参数化契约.md)
- **文件职责**：新增 named_line_facts.py，解析命名直线、交点集合和斜率和；更新 transition_state.py 接入这些给定结构、Origin 坐标定义和只读直线查询。新增 test_bound_named_line_input.py 验证原题及输入边界。
- **核心定义**：register_named_line 规范端点顺序与直线身份，parse_named_line_fact 记录关系；NamedLine 保存身份，NamedIntersection 保存无序点集来源，SlopeSum 保存数值斜率和及待验证非零 x 差，分别供 RM78／RM55 后续消费。NamedLineQuery 只表达目标；from_facts 不生成参数，extract_answer 不求参。
- **效果／验证**：ID56 原始 facts/query 可完整解析；14 项新增、416 项相关回归通过，保存 parsed_only 初态证据，答案仍为空、revision=0。
- **契约／下一步**：明确水平分支排除、局部参数作用域、无序根对及分母证据，见[规格](docs/开发规格/24_ID56命名直线与参数化契约.md)。下一批先实现 RM78 参数化与根对关联，再扩展符号根关系及 RM55；本批不是原题求解闭环。


## 2026-10-04｜ID56 RM78 参数化与无序根关联

- **开发记录**：[docs/开发规格/25_ID56参数化与命名根关联实现.md](docs/开发规格/25_ID56参数化与命名根关联实现.md)
- **公共计算／提案**：intersection_operations.py 的 parameterize_through_point 检查水平分支并生成过点直线族与符号消元；intersection_proposals.py 的 parameterize_named_line 包装结果和来源，model_078.py 按模式转交，均不直接提交状态。
- **保存／提交**：LineParameterization 保存局部参数、过点来源与派生方程 ID，IntersectionReduction 新字段保存无序点标签及交点来源；BoundAction.incidence_id 明确过点关系。应用器将参数、直线、消元及两根条件原子提交，冲突回滚。
- **效果**：ID56 提出 x=uy+1、y²−2uy−2=0 与 {A.y,B.y} 根集合关联；参数与原题符号隔离，答案仍为空。详见[开发记录](docs/开发规格/25_ID56参数化与命名根关联实现.md)。
- **文件／验证**：更新公共计算、提案、状态、应用器、RM78 与旧初态测试；新增 test_bound_named_parameterization.py、子步骤轨迹与规格，同步维护文档。新增14项、相关回归430项通过。
- **限制／下一步**：首批数值 x 轴标准抛物线；下一批符号 RM42/43，再接 RM55 分母验证、求参与新结构统一归约。不计整题求解。


## 2026-10-04｜ID56 符号韦达与斜率求参闭环

- **开发记录**：[docs/开发规格/26_ID56符号韦达与斜率求参闭环.md](docs/开发规格/26_ID56符号韦达与斜率求参闭环.md)
- **公共计算／提案**：intersection_operations.py 的二次系数、根关系和资格函数支持指定局部实参数；derive_root_relation 核验根关联后提出符号结果。新增 slope_proposals.py，solve_named_slope_sum 读取既有根关系、证明分母非零，再提出参数赋值；model_055.py 转交绑定应用。
- **提交／查询**：BoundAction.slope_sum_id 选择给定斜率和；应用器归约消元式与坐标映射，和赋值／直线一起提交并保留来源。solve_named_slope_slice 固定组织四步执行，既有查询只读方程。
- **效果／验证**：ID56 得到 u=−1/2、2x+y−2=0；新增18项、相关回归448项通过，独立交点斜率核验及全链重放通过，保存 v9 完整轨迹。
- **文件**：新增 slope_proposals.py、test_bound_named_slope.py、规格及轨迹；更新公共计算、根提案、应用器、RM55、回放入口、三份维护文档与规格导航／索引。
- **限制／下一步**：限数值 x 轴标准抛物线、原点斜率和及单个局部参数；回到全库选型，优先考虑 ID6347 焦点弦长备用路径 RM33，先明确过焦点前提。


## 2026-10-05｜ID6347 RM33 焦点弦长路径

- **开发记录**：[docs/开发规格/27_ID6347焦点弦长路径.md](docs/开发规格/27_ID6347焦点弦长路径.md)
- **文件／核心定义**：新增 focal_chord_proposals.py，derive_focal_chord 读取已有标准属性与根和，验证直线过焦点，提出焦点弦长；model_033.py 新增绑定入口。应用器增加 RM33 绑定／候选，沿用事务；solve_focal_chord_slice 组织标准模型→RM78→RM42→RM33 的独立固定回放。
- **保存／效果**：沿用 chord_length 供原查询读取，focus_on_line=1 保存成功验证标记，证明残差与来源记入轨迹；ID6347 得8，不执行 RM43 或额外根积性质，不覆盖 RM50 路径。
- **验证／文件**：新增 test_bound_focal_chord.py，15项新增、463项相关回归通过；保存 v10 独立轨迹，同步 API／实现地图／日志／规格，并完成原 TODO。
- **限制／下一步**：数值标准抛物线与独立直线；回到职责表与真实数据选型，先审查 RM34/35 等关系的前提与焦点证据复用。


## 2026-10-06｜RM34/35 焦点证据审查与首批选型

- **开发记录**：[docs/开发规格/28_RM34_RM35证据审查与首批选型.md](docs/开发规格/28_RM34_RM35证据审查与首批选型.md)
- **文件／核心定义**：新增 focal_chord_candidates.py 只读审查工具；build_audit 记录候选原文、哈希和解析缺口，verify_product_identities 独立核验四方向乘积。JSON快照保存审查结果，不是执行轨迹。同步维护文档及规格导航／职责表。
- **结论**：7条RM34、6条RM35、去重11条；首批4373数值积子链，1191轴向验证，1833符号后置。1254非焦点弦；1191解答使用横向积，弱标签不能直接视作正确动作。
- **验证**：候选计数、四方向符号恒等式和首批数值关系通过；不改运行时，不作整题已解或覆盖率声明，不重跑大规模回归。
- **下一步**：补显式焦点归属与命名交点证据，支持两来源核验，再实现数值RM34/35；RM59点积查询后接。


## 2026-10-07｜RM34/35 数值焦点弦与 RM59 原点点积

- **开发记录**：[docs/开发规格/29_RM34_RM35与原点点积闭环.md](docs/开发规格/29_RM34_RM35与原点点积闭环.md)
- **输入／证据**：named_line_facts.py 与 transition_state.py 记录独立命名交点、FocusOnLine 焦点归属和 OriginDotProductQuery 目标；新增 focal_chord_evidence.py，verify_focal_chord 返回给定／计算两来源的绑定、参数和核验记录，不写状态，供 RM33/34/35 使用。
- **模型／结果**：新增 model_034.py／model_035.py 并注册；focal_chord_proposals.py 的 derive_coordinate_product 提出弦所属 x/y积，derive_origin_dot 读取两项积及原点坐标后提出点积；RM59 转交绑定提案。bound_application.py 核对绑定，沿用原子提交；extract_answer 只读结果。
- **效果／验证**：4373 原题 RM7→RM34→RM35→RM59 得−3；1191投影轴向/横向(4,−16)，6347计算证据(1,−4)，无需RM33／RM43。新增30项、相关493项通过，文档链接与差异空白检查通过。
- **文件／证据**：新增 test_bound_focal_products.py、规格29与id4373_origin_dot_trace.json；bound_slice.py 增加固定回放入口，同步三份维护文档与规格导航／索引。
- **限制／下一步**：数值标准抛物线、原点点积；1191面积未求解，未接自主选择器。回到职责表选型；1833符号参数及坐标分量别名另批。

## 2026-10-10｜ID1833 坐标别名与只读乘积查询

- **开发记录**：[docs/开发规格/30_ID1833坐标别名与乘积查询.md](docs/开发规格/30_ID1833坐标别名与乘积查询.md)
- `src/state/coordinate_product_facts.py`（新增）→ 保存给定分量身份、计数和查询目标。CoordinateComponentAlias 保存标量／点／轴向及来源；IntersectionCount 保存给定交点数；CoordinateProductQuery 表达两分量乘积。parse_coordinate_product_fact 记录结构，validate_coordinate_product_input 检查声明矛盾与查询绑定，read_coordinate_product 只定位唯一命名点对的已有坐标积，不计算。
- `src/state/transition_state.py`（扩展）→ 接入新输入与答案读取。coordinate_aliases／intersection_counts 保存解析结果；from_facts 增加入口及末尾校验，extract_answer 调用只读定位。复用已有 NamedIntersection 与 properties，不修改模型提案或应用器。
- `tests/test_bound_coordinate_products.py`（新增）→ 验证原始初态、正性边界、数值查询衔接与冲突／歧义；`docs/开发规格/artifacts/id1833_coordinate_input.json` 保存 parsed_only 初态，供后续开发复核，不是执行轨迹。
- **效果／验证**：新增17项、针对性46项、相关509项通过。1833原始输入解析成功，revision=0、answer=None；显式p>0诊断可执行已有RM7，但RM35仍拒绝符号参数。数值构造输入经RM7→RM35读得−4。差异空白、文档链接及初态证据检查通过。
- **文件／边界**：新增规格30、输入模块、测试和证据；更新状态、三份维护文档、规格导航／索引。原始数据未改，原题未求解；不将已有数值接口说成符号支持。
- **下一步**：明确符号焦点弦条件来源、原式系数与正几何参数区别；正参数诊断须显式p>0，原始1833则需非退化且方向无关的处理，不能默认正性。


## 2026-10-14｜ID1833 方向无关符号焦点弦

- **开发记录**：[docs/开发规格/31_ID1833方向无关符号焦点弦.md](docs/开发规格/31_ID1833方向无关符号焦点弦.md)
- `src/solver/parabola_operations.py` → 公共核验：新增signed_parabola_parameter，返回轴向、有符号q、Abs(q)和待提交非零条件，复用标准式提取，不写状态。
- `src/theorems/focal_chord_evidence.py` → 来源处理：新增given_focus_sources抽提直接／别名焦点归属ID，数值与符号路径复用。
- `src/theorems/symbolic_focal_proposals.py`（新增）→ 提案组织：derive_symbolic_product核验给定焦点弦，提出类型导出的q≠0及一项坐标积；显式线方程／相关坐标未核验时返回未定。
- `src/theorems/focal_chord_proposals.py` → 扩展derive_coordinate_product的符号模式转交；`src/theorems/bound_application.py` → 扩展enumerate_actions的显式符号候选，复用既有条件／属性原子提交，不改变数值模式。
- `src/reasoning/bound_slice.py` → 新增solve_symbolic_focal_product_slice固定回放RM35及v12输出；`tests/test_bound_symbolic_focal.py`（新增）→ 验证原题、符号前提、轴向、拒绝边界和事务性。
- **效果／验证**：原始1833得−p²，终态保存p≠0及来源，不默认p>0，不产生方向框架或正参数属性。新增23项、相关532项通过；保存id1833_symbolic_product_trace.json，文档链接及空白检查通过。
- **文件／边界**：新增规格31、提案模块、测试及轨迹；同步三份维护文档与导航／索引。限一个实符号数值倍数系数和已给命名焦点弦；原题已固定回放，尚未接自主选择器。已有论文改动不触碰。
- **下一步**：回到职责表选有限模型／案例，按实际需要扩展符号交叉核验，不扩大到任意符号线求交。


## 2026-10-14｜RM38 椭圆切线与ID2126

- **开发记录**：[docs/开发规格/32_RM38椭圆切线与ID2126.md](docs/开发规格/32_RM38椭圆切线与ID2126.md)
- `src/solver/tangent_operations.py`（新增）→ 数值椭圆切线公共计算；ellipse_tangent核验实际分母及点归属，返回残差和隐式方程，不写状态。
- `src/theorems/tangent_proposals.py` → 新增derive_ellipse_tangent，复用已提交参数／框架核验，按轴向映射分母，提出附来源的切线；`src/theorems/models/model_038.py` → 新增propose_bound转交，旧接口保留。
- `src/theorems/bound_application.py` → 扩展check_binding／enumerate_actions到RM38，并允许其切线提案沿用事务提交；`src/state/transition_state.py` → 扩展from_facts接受椭圆TangentQuery，复用已有查询类和只读结果，不新增推导。
- `src/reasoning/bound_slice.py` → 新增solve_ellipse_tangent_slice与v13轨迹；固定预检标准方向后回放RM3/4→RM38，不读弱标注指导选择。
- `tests/test_bound_ellipse_tangent.py`（新增）→ 验证原题、二重交点、轴向、竖直／水平、缺参数、错误绑定、冲突及范围拒绝。
- **效果／验证**：ID2126原题得x/4+y/2−1=0，等价于x+2y−4=0。新增20项、相关552项通过，链接／空白／轨迹检查通过；新增id2126_ellipse_tangent_trace.json，同步三份维护文档与规格导航／索引。
- **边界／下一步**：仅原点中心轴对齐非圆数值椭圆已知点，不支持外点引切线、未知切点或符号参数。下一批先审查RM54／4795的中点身份与RM40/45弦方向职责；已有论文改动未触碰。


## 2026-10-14｜ID4795 中点身份与RM54／40／45职责审查

- **开发记录**：[docs/开发规格/33_ID4795中点身份与弦方向契约.md](docs/开发规格/33_ID4795中点身份与弦方向契约.md)
- `docs/开发规格/33_ID4795中点身份与弦方向契约.md`（新增）→ 保存弦／中点／匿名无序端点对的拟议身份、模型前提输出和实现顺序；RM54负责端点和，RM40直接消费中点，RM45为点差备选，不新增运行时定义。
- `docs/开发规格/artifacts/midpoint_chord_contract_audit.json`（新增）→ 保存原始输入、弱标签、数据哈希、当前解析阻碍及独立数学核验，供实现前复核；不是执行轨迹。
- `doc/project_structure.md`／`doc/api_reference.md` → 分别标明下一批接入顺序与尚无接口的边界；规格导航和职责索引同步链接审查。
- **结论／验证**：4795应走y轴RM4，独立核验2x+y−2=0及两实交点的中点；7439数学核验x+2y−3=0但对象语法延期。两个真实案例、5个边界探针及链接／空白检查通过；无运行时代码修改，不重跑或更新历史回归统计。
- **下一步**：先实现4795复合中点、弦身份／匿名端点对及只读Expression(l)初态；再RM4→RM40。RM54→RM45另批，处理中心未定、非内点冲突与同源绑定。现阶段不声称系统已解4795。


## 2026-10-14｜ID4795匿名中点弦与RM40闭环

- **开发记录**：[docs/开发规格/34_ID4795中点弦与RM40闭环.md](docs/开发规格/34_ID4795中点弦与RM40闭环.md)
- `src/state/chord_facts.py`（新增）→ 保存给定弦信息。`ChordIdentity`保存直线、曲线、端点对ID和来源；`AnonymousEndpointPair`保存无序端点对身份及给定来源，不能当成计算得到的根；`ChordMidpoint`保存同源中点坐标。`parse_chord_midpoint`核对声明、数值坐标及重复一致性，供RM40绑定，后续可供RM54使用。
- `src/state/transition_state.py` → 管理状态与只读答案。新增`chords/chord_endpoint_pairs/chord_midpoints`容器，扩展`from_facts`解析复合中点和独立Line查询；复用NamedLineQuery和extract_answer，不新增推导型查询。
- `src/solver/midpoint_operations.py`（新增）→ 公共数值计算。`ellipse_midpoint_chord`读取实际分母和中点，核验内点／非中心，返回ρ、法向量与直线；`canonical_numeric_line`归一化一次式，供同一直线等价核验。均不修改状态。
- `src/theorems/midpoint_proposals.py`（新增）→ 组织RM40提案。`check_midpoint_binding`核对曲线方程、弦及匿名对的同源性；`derive_midpoint_chord`读取已提交参数／框架、核验已有线方程，提出派生方程与弦级ρ、法向量、两不同实交点资格及来源，交应用器提交。
- `src/theorems/models/model_040.py`（新增）／`src/theorems/theorem_library.py` → 提供并注册RM40入口。`EllipseMidpointChord.propose_bound`转交上述提案；旧can_apply/apply保持不可用，不将绑定功能宣称已接旧求解器。
- `src/theorems/bound_application.py` → 绑定与事务提交。扩展`enumerate_actions/check_binding`按弦产生／核验候选；扩展`BoundApplicator.apply`仅接受绑定直线上的RM40派生方程，复用冲突检查、来源记录与no_op处理。
- `src/reasoning/bound_slice.py` → 固定诊断回放。新增`solve_midpoint_chord_slice`预检RM3/4方向，再回放RM40；CLI增加midpoint-chord和v14轨迹，不读取process、答案或弱标签指导动作。
- `tests/test_bound_midpoint_chord.py`（新增）→ 验证原题、初态无坐标／无答案、对象隔离、重复来源、轴向及退化边界、已有线一致性、错误绑定、事务回滚和幂等。求交仅用于独立测试核验，不进入运行时。

- **验证／效果**：新增22项、相关回归574项通过；原题固定RM4→RM40得2x+y−2=0。初态无答案，无端点坐标，保存parsed_only初态和v14轨迹。
- **文件／边界**：新增规格34及两份JSON证据，同步三份维护文档、导航和索引。限中心轴对齐数值非圆椭圆，符号／命名端点核验延期；未修改数据弱标注及用户论文文件。
- **下一步**：RM54提交同源匿名端点坐标和，RM45消费这些关系；不作为RM40强制依赖。


## 2026-10-15｜RM54匿名端点和与RM45点差闭环

- **开发记录**：[docs/开发规格/35_ID4795端点和与点差路径.md](docs/开发规格/35_ID4795端点和与点差路径.md)
- `src/solver/midpoint_operations.py` → 公共计算。抽提`verify_ellipse_midpoint`供两条路径核验资格；新增`midpoint_coordinate_sums`返回中点两倍，`ellipse_point_difference`读取端点和，返回ρ、法向量、直线及点差系数。均不写状态。
- `src/theorems/midpoint_proposals.py` → 模型提案。新增`derive_endpoint_sums`提出匿名对属性；新增`derive_point_difference_chord`读取同对属性及来源后组织点差计算。抽提`chord_line_proposal`核验已有线并提出统一结果，由应用器提交。复用现有properties保存`(pair_id,x_sum/y_sum)`，不是新端点坐标结构。
- `src/theorems/models/model_054.py`／`src/theorems/models/model_045.py` → 模型入口。前者新增绑定提案转交并保留旧接口；后者新增EllipsePointDifference，绑定入口转交RM45提案，旧接口不可用。
- `src/theorems/theorem_library.py` → 注册库。新增RM45注册；RM54沿用已有注册。
- `src/theorems/bound_application.py` → 候选与提交。扩展`enumerate_actions/check_binding`支持RM54/45同源弦绑定；扩展`apply`允许RM45向该弦直线提交派生方程。坐标和复用既有属性事务／来源机制。
- `src/reasoning/bound_slice.py` → 诊断编排。新增`solve_point_difference_slice`固定预检RM3/4后回放RM54→RM45；增加point-difference CLI和v15轨迹，不用弱标注、process或答案决定动作。
- `tests/test_bound_point_difference.py` → 新增20项测试，检查真实原题、坐标和依赖／来源／对象隔离、两轴与零分量、退化边界、冲突回滚及两条路径交叉幂等。

- **效果／验证**：ID4795固定RM4→RM54→RM45得到2x+y−2=0；本批20项、两路径42项、相关回归594项通过。保存v15原题轨迹，同步维护文档、导航及索引。
- **边界／下一步**：限数值匿名中点弦，不生成端点坐标，RM40无新增前置依赖，未接自主选择器。回到职责表选择有限案例；命名端点身份关联及核验另批。未修改用户论文及数据弱标注。


## 2026-10-18｜命名端点候选与身份核验契约

- **开发记录**：[docs/开发规格/36_命名端点候选与身份核验契约.md](docs/开发规格/36_命名端点候选与身份核验契约.md)
- `scripts/audit/named_chord_candidates.py`（新增）→ 候选审查；CASES保存从原事实人工转录的系数／中点与选型，audit_candidates读取原记录、探测解析并独立核验交点判别式和中点，非求解器。
- `docs/开发规格/artifacts/named_chord_candidate_audit.json`（新增）→ 保存7题原输入、弱标注、参考答案、数据哈希及独立计算，标记design_audit_only，不是模型轨迹。
- `docs/开发规格/36_命名端点候选与身份核验契约.md`（新增）→ 明确无序端点名关联现有匿名pair、来源分别保留、重排／重复／歧义处理及已有坐标核验职责；三份维护文档和导航／索引同步未实现边界。
- **效果／验证**：首批5644／3682／6164独立核验分别得2x+2y−3=0、y=x+1、2x−8y−9=0，均有两个不同实交点且中点正确；3119无实弦，7300结构化输入推得3x+4y−7=0，与参考答案不同，保留待审。不新增运行时覆盖，不更新历史594项回归统计。
- **下一步**：先解析命名关联和复合中点初态，再有限核验端点与已有直线，复用两条独立模型链。7439对象语法、命名中点别名、RM46另批；未修改数据或用户论文。


## 2026-10-18｜命名端点中点弦首批实现

- **开发记录**：[docs/开发规格/37_命名端点中点弦实现.md](docs/开发规格/37_命名端点中点弦实现.md)
- `src/state/chord_facts.py` → 输入关联。新增ChordEndpointNames保存pair_id、无序点名及交点来源；collect_named_chords两遍收集交点／复合中点，返回已处理事实位置，供主解析跳过。扩展parse_chord_midpoint合并弦来源，同时保留中点自身来源。
- `src/state/transition_state.py` → 状态与解析。新增chord_endpoint_names字典，from_facts调用上述前置收集；复用原匿名对、坐标存储和只读查询。
- `src/solver/midpoint_operations.py` → 公共核验。新增verify_chord_endpoints读取曲线、候选直线、中点及已给坐标，检查归属、不同性和中点一致性；不构造点，不修改状态。
- `src/theorems/midpoint_proposals.py` → 模型提案。check_midpoint_binding改为核对来源集合的关联，拒绝名称关联丢失或错绑；chord_line_proposal调用端点核验并记录坐标来源和核验操作；RM54／40／45读取弦来源并集，实际提交仍由原应用器完成。
- `tests/test_bound_named_midpoint.py` → 新增32项，覆盖三题两链、初态无答案、反序／重排、来源合并、身份冲突、已有数值／符号坐标、回滚及幂等。

- **效果／验证**：三原题均完成RM3→RM40和RM3→RM54→RM45，结果依次2x+2y−3=0、y=x+1、2x−8y−9=0；新增32项通过，相关回归626项通过。保存三个初态与六条轨迹，同步维护文档和导航索引。
- **边界／下一步**：数值椭圆有限关联，已有符号坐标未定，不生成端点坐标；未接自主选择器。回到职责表选型，7439线段语法、命名中点别名与RM46另批。


## 2026-10-19｜ID7439线段弦对象与原题闭环

- **开发记录**：[docs/开发规格/38_ID7439线段弦对象实现.md](docs/开发规格/38_ID7439线段弦对象实现.md)
- `src/state/segment_chord_facts.py`（新增）→ 有限线段输入关联。SegmentChord保存segment、line、curve及IsChordOf来源；collect_segment_chords两遍收集关系／中点，创建内部直线身份，返回已处理事实位置供主解析跳过，不做几何计算。
- `src/state/chord_facts.py` → 中点存储。抽提store_chord_midpoint，在对象已解析后核验数值坐标、合并来源并复用既有弦／匿名对；原parse_chord_midpoint转交该函数，保留原语法。
- `src/state/transition_state.py` → 状态与查询入口。新增segment_chords字典、LineSegment声明识别和前置收集；Expression(OverlappingLine(H))定位既有NamedLineQuery，查询不求解方程。
- `src/theorems/midpoint_proposals.py` → 绑定提案。扩展check_midpoint_binding，校验线段类型、内部直线、曲线及关系来源；允许来源为中点与身份声明并集，丢失／错绑关系则拒绝。公共计算和状态提交未新增。
- `tests/test_bound_segment_chord.py`（新增）→ 22项验证，覆盖原题两链、初态、独立交点核验、重排／重复、来源、对象隔离、退化与延期语法拒绝。

- **效果／验证**：原始7439固定RM3→RM40和RM3→RM54→RM45均得x+2y−3=0。新增22项、相关回归648项通过，保存初态及两条轨迹；同步三份维护文档、导航和模型索引。
- **边界／下一步**：仅数值椭圆复合中点，不生成端点坐标；命名中点／显式所在直线别名和RM46后置。下一批可审查命名中点的来源关联；未接自主选择器，未修改用户论文。


## 2026-10-19｜命名中点别名与RM46资格审查

- **开发记录**：[docs/开发规格/39_命名中点别名与RM46资格审查.md](docs/开发规格/39_命名中点别名与RM46资格审查.md)
- `scripts/audit/midpoint_alias_contract.py`（新增）→ 独立审查。CASES保存原事实的数值转录，numeric_probe沿点差方向代入并返回实交点／中点资格；audit保留8题输入和解析缺口、比较参考答案，检查6个双曲线边界。
- `docs/开发规格/artifacts/midpoint_alias_contract_audit.json`（新增）→ 保存原文、事实、来源数据哈希及独立结果，标记design_audit_only，不作模型轨迹。
- `docs/开发规格/39_命名中点别名与RM46资格审查.md`（新增）→ 规定弦身份、别名声明、点坐标的来源关联、解析顺序、冲突和快照复查；单列RM46有限实弦资格。三份维护文档与导航／索引同步未实现边界。
- **效果／验证**：2227／2324／3337／2290／4761独立核验与答案一致；7300原文和事实支持3x+4y−7=0，与答案不同，保留隔离。双曲线6类边界通过，1801有实弦、3119无实弦。未修改运行时或数据，不更新历史648项回归统计。
- **下一步**：仅实现三个线段命名中点别名案例及来源链核验；命名端点中点别名和RM46另批。


## 2026-10-22｜线段命名中点别名首批实现

- **开发记录**：[docs/开发规格/40_线段命名中点别名实现.md](docs/开发规格/40_线段命名中点别名实现.md)
- `src/state/midpoint_alias_facts.py`（新增）→ 别名关联与快照检查。ChordMidpointAlias保存chord_id、segment、point、声明sources及coordinate_id／xy快照。collect_midpoint_aliases收集线段别名；resolve_midpoint_aliases在原事实解析后只关联已给数值；check_midpoint_alias在绑定时核对当前记录，过期返回conflict、缺失不可应用、符号未定，均不补推坐标。
- `src/state/chord_facts.py` → 既有中点记录。扩展ChordMidpoint的可选alias_point字段，标明值来自哪个命名点，供绑定时检测别名丢失；不是新增坐标对象。
- `src/state/transition_state.py` → 状态与解析编排。新增midpoint_aliases容器，from_facts先收集别名、末尾解析坐标关联，复用PointCoordinates、弦／匿名对及只读查询。
- `src/theorems/midpoint_proposals.py` → 模型绑定。check_midpoint_binding在读取中点前调用别名快照检查；RM40／54／45计算、提案和原应用器提交不变，读取已有来源并集。
- `tests/test_bound_midpoint_alias.py`（新增）→ 48项测试，覆盖三题两链、来源、重排、缺／符号坐标、冲突、共享点隔离和三模型快照篡改回滚。
- `tests/test_bound_segment_chord.py` → 移除已过时的“命名中点必须拒绝”用例，其成功行为由新测试覆盖；其他拒绝边界保留。

- **效果／验证**：2227使用RM4，2324／3337使用RM3；两条独立链分别得到2x+y−3=0、5x+9y−14=0、x+2y−2=0。新增48项、线段相关69项、相关回归695项通过，保存三个初态及六条轨迹，维护文档和导航同步。
- **边界／下一步**：仅数值线段中点别名，缺坐标不可应用、符号未定、过期快照不自动刷新。下一批命名端点中点别名2290／4761，RM46另批；查询仍只读，未接自主选择器。


## 2026-10-22｜命名端点中点别名2290／4761

- **开发记录**：[docs/开发规格/41_命名端点中点别名实现.md](docs/开发规格/41_命名端点中点别名实现.md)
- `src/state/midpoint_alias_facts.py` → 扩展现有别名模块。ChordMidpointAlias将segment改为可空，新增pair_id、endpoints，保存命名无序对的身份快照。collect_midpoint_aliases新增端点语法并按唯一ChordEndpointNames关联；check_midpoint_alias按两种来源分别核验身份，再复用坐标快照检查。resolve_midpoint_aliases原样复用；模型计算、提案、应用器提交与查询未修改。
- `tests/test_bound_endpoint_midpoint_alias.py`（新增）→ 37项测试。验证两原题两链、来源／初态、反序／重排／重复、歧义／矛盾、缺／符号坐标、三个模型中的身份与坐标篡改回滚、已有端点核验和共享中点隔离。
- `docs/开发规格/artifacts/endpoint_midpoint_alias_traces.json`（新增）→ 保存两个初态及四条固定执行轨迹，包含端点身份、别名、原坐标快照和模型读取来源，供回放复核。

- **效果／验证**：2290采用RM4、4761采用RM3，两条独立链分别得到9x+4y−13=0和x+2y−2=0。新增37项、相关回归732项通过，保存两初态及四轨迹，同步三份维护文档、导航和索引。
- **边界／下一步**：数值椭圆唯一点对绑定，符号中点未定，查询不补推；RM46另批按独立实弦资格推进，未接自主选择器。


## 2026-10-22｜RM46有限双曲线点差实现

- **开发记录**：[docs/开发规格/42_RM46双曲线点差与实弦资格.md](docs/开发规格/42_RM46双曲线点差与实弦资格.md)
- `src/state/chord_facts.py`、`src/state/segment_chord_facts.py` → 输入身份关联。扩展既有中点／交点及线段收集函数，允许双曲线，复用弦身份、无序端点对及别名来源，不生成端点坐标。
- `src/solver/midpoint_operations.py` → 公共计算。新增 `hyperbola_point_difference`，读取带符号系数和端点坐标和，返回方向、直线、代入二次式与判别式；独立检查实弦资格，不修改状态。
- `src/theorems/midpoint_proposals.py` → 模型提案。扩展 `check_midpoint_binding` 和 `derive_point_difference_chord`，核验双曲线绑定、同对坐标和及来源；按轴向选择正负系数，提出直线及弦级 `midpoint_q`、`intersection_discriminant`，供提交和轨迹复核。
- `src/theorems/models/model_046.py`、`src/theorems/bound_application.py` → 模型入口与状态提交。新增 RM46 的 `propose_bound` 转交公共提案；扩展候选、类型隔离及派生直线提交许可，应用器沿用事务提交与冲突回滚。RM54兼容双曲线，RM40／45仍限椭圆。
- `src/reasoning/bound_slice.py` → 固定链诊断。新增 `solve_hyperbola_chord_slice` 和 `hyperbola-chord` 模式，回放 RM5/6→RM54→RM46，再读取已提交直线；不是自主选择器。
- `tests/test_bound_hyperbola_chord.py`（新增）、`tests/test_bound_segment_chord.py` → 行为验证。新增25项覆盖真实题、轴向符号、独立交点核验、退化、前提缺失、错绑与回滚；旧线段拒绝测试改用仍不支持的抛物线类型。

- **效果／验证**：1801／4359固定链得x−y−3=0；3119无实弦拒绝，不计原题已解。新增25项、针对性46项、相关回归757项通过；保存三题轨迹，同步实现地图、API、规格导航与模型索引。
- **边界／下一步**：限原点中心、坐标轴向数值双曲线；中心方向未定，未接自主选择器。回到职责表选择下一组有限案例；不存在直线的答案表达另行定契约。


## 2026-10-22｜RM41下一组有限案例选型

- **开发记录**：[docs/开发规格/43_RM41有限案例选型与输出契约.md](docs/开发规格/43_RM41有限案例选型与输出契约.md)
- `scripts/audit/vieta_batch_selection.py`（新增）→ 选型审查。CASES保存6题范围；audit读取原始事实探测现有固定链并保存诊断；independent_length独立求交，仅核验3057／6347的弦长，不用于运行时。
- `docs/开发规格/artifacts/vieta_batch_selection.json`（新增）→ 保存数据哈希、原始事实／查询、实际执行模型与结果；明确是选型证据，不是RM41轨迹。
- **效果／验证**：审查命令通过，现有78→42→43→50分别得到√15、8，与独立计算一致。选定下一批78→41→50；其余4题因中点查询或曲线类型扩展后置。规格、实现地图、API规划与导航索引同步。
- **边界／下一步**：运行时未改，757项是上一批结果，不作本批新回归。下一批实现RM41数值二次和积原子提案与边界测试；符号模式及否定答案契约后置。


## 2026-10-22｜RM41数值根关系联合提案

- **开发记录**：[docs/开发规格/44_RM41数值根关系联合提案.md](docs/开发规格/44_RM41数值根关系联合提案.md)
- `src/theorems/intersection_proposals.py` → 根关系模型提案。新增derive_root_relations，读取已绑定消元记录，复用韦达和实根分类计算，一次提出root_sum、root_product、discriminant、distinct_real_roots；不直接修改状态。
- `src/theorems/models/model_041.py` → RM41入口。新增propose_bound，转交联合提案；旧apply保留。
- `src/theorems/bound_application.py` → 绑定、候选与提交编排。扩展check_binding和enumerate_actions支持RM41，按同一曲线、直线、方程及消元记录绑定；原应用器继续负责原子提交、幂等及冲突回滚。
- `src/reasoning/bound_slice.py` → 固定链诊断。扩展solve_chord_length_slice的joint_roots选项，选择78→41→50，默认仍为78→42→43→50；CLI新增joint-root-chord。查询继续只读。
- `tests/test_bound_joint_roots.py`（新增）→ 联合提案验证。覆盖两题等价性、来源、重复执行、部分属性补齐、冲突原子性、错绑／多直线隔离及重根、非实根、退化和符号拒绝。

- **效果／验证**：3057／6347原题固定78→41→50分别得√15／8，与原分步链一致；新增21项、针对性48项、相关回归778项通过。两题轨迹另存，维护文档及规格导航同步。
- **边界／下一步**：数值二次模式，重根／非实根仅记录代数关系；符号联合模式和否定答案后置。回到职责表选择有限案例，中点查询需单独制定契约。


## 2026-10-22｜ID1827正向中点契约审查

- **开发记录**：[docs/开发规格/45_ID1827根关系到中点契约.md](docs/开发规格/45_ID1827根关系到中点契约.md)
- `scripts/audit/root_midpoint_contract.py`（新增）→ 有限设计审查。CASES保存4题范围；audit记录原始输入与当前解析缺口；probe_midpoint执行现有78→41子链，按仿射回代核验中点并独立求交比较，确认缺失命名根关联。
- `docs/开发规格/artifacts/root_midpoint_contract.json`（新增）→ 保存数据哈希、4题入口诊断及1827计算证据；不是新RM54轨迹。
- **效果／验证**：审查命令通过；1827主变量为y、根和4，仿射平均与独立求交均得(1,2)，反序／重排通过。规格45明确命名关联、同源资格、原子提交和只读查询，维护文档及导航同步。
- **边界／下一步**：运行时未改，原查询尚不支持；778项为上一批结果。下一批接数值命名根关联、查询及RM54正向中点；兼容原端点和与符号根关系，其他曲线／符号联合／否定答案另批。

## 2026-11-20｜ID1827正向中点

- **开发记录**：[docs/开发规格/46_ID1827正向中点实现.md](docs/开发规格/46_ID1827正向中点实现.md)
- `src/theorems/root_midpoint_proposals.py` → 数值根中点核验与提案。MidpointCoordinateQuery保存无序点对；verify_numeric_association重查命名身份及原式回代；derive_midpoint_from_roots读取有来源的根和／资格，提出midpoint_x/y；read_midpoint只读取完整结果，不推导。
- `src/state/transition_state.py` → 查询入口。扩展复合中点坐标查询解析与只读结果分派，不创建虚构端点或命名中点坐标。
- `src/theorems/intersection_proposals.py` → 消元与韦达提案。数值RM78填写已有命名关联字段并记录所有重复声明来源；多点对歧义拒绝。RM42/43区分数值关联与原符号参数化路径，RM41核验数值关联。
- `src/theorems/bound_application.py`、`src/theorems/models/model_054.py` → 模型编排。增加derive_midpoint_from_roots显式模式候选与入口，沿用原子属性提交；旧derive_endpoint_sums保持不变。
- `tests/test_bound_root_midpoint.py` → 新增13项验证，覆盖原题／轴交换、重排／重复、来源缺失、过期原式、非仿射回代、幂等、部分补齐、冲突和退化。

- **验证**：新增13项通过，相关回归791项通过；原题得到(1,2)，另验证RM42替代路径。
- **限制／下一步**：固定回放，未接自主选择器；抛物线给定中点事实入口、符号联合、其他曲线消元及否定答案后置。

## 2026-11-20｜RM19／RM20有限选型

- **开发记录**：[docs/开发规格/47_RM19_RM20通径有限案例契约.md](docs/开发规格/47_RM19_RM20通径有限案例契约.md)
- `scripts/audit/latus_rectum_contract.py` → 有限选型审查。CASES保存4题范围；audit保留原输入与解析缺口；independent_probe独立求交验证两题通径，不调用参考答案。
- `docs/开发规格/artifacts/latus_rectum_contract.json` → 设计证据。保存数据哈希、原始输入、弱标签和独立结果，不作为RM19/20执行轨迹。

- **效果／验证**：审查命令通过，6057独立得8√3/3，6770得4；发现6770标签19错位，应使用20，未改数据。
- **边界／下一步**：本批无运行时扩展；先实现RM19资格与长度查询，再RM20。四项后置范围保持不变。同步维护文档和规格导航。

## 2026-11-20｜RM19／RM20通径实现

- **开发记录**：[docs/开发规格/48_RM19_RM20通径实现.md](docs/开发规格/48_RM19_RM20通径实现.md)
- `src/state/latus_facts.py` → 新增有限资格解析。LatusEvidence保存线段、焦点／垂直目标和来源；collect_latus_facts读取原始关系，拒绝跨曲线绑定；SegmentLengthQuery只表达线段长度目标。
- `src/state/segment_chord_facts.py`、`src/state/transition_state.py` → 扩展抛物线线段弦身份、资格容器和Length(L)只读查询；给定抛物线中点仍拒绝。
- `src/solver/latus_operations.py` → 新增公共计算。latus_length核验有限正参数，返回2b²/a或2p，不写状态。
- `src/theorems/latus_proposals.py` → 新增模型资格及提案。check_latus_binding核对弦与方程；derive_latus读取标准参数、轴向和关系来源，验证过焦点且垂直正确轴，提出弦级chord_length。
- `src/theorems/models/model_019.py`、`src/theorems/models/model_020.py`、`src/theorems/theorem_library.py`、`src/theorems/bound_application.py` → 扩展RM19绑定入口，新增并注册RM20，生成候选；实际属性写入继续由原应用器原子提交。
- `tests/test_bound_latus.py` → 新增真实题与方向、缺资格、重排重复、冲突回滚测试。

- **效果／验证**：两题固定链分别8√3/3、4，新增12项通过；此前相关回归801项通过，保存两条轨迹。
- **下一步**：回到职责表选型；倾角和圆相关路径另批，原四项后置范围保持不变。

## 2026-11-20｜RM32有限案例选型

- **开发记录**：[docs/开发规格/49_RM32焦点三角形周长契约.md](docs/开发规格/49_RM32焦点三角形周长契约.md)
- `scripts/audit/focal_perimeter_contract.py` → 有限审查。probe执行标准参数事实投影并用距离求和核验；audit保存4题输入、参考字段及当前缺口，不调用参考答案计算。
- `docs/开发规格/artifacts/focal_perimeter_contract.json` → 设计证据。保存数据哈希、投影与独立检查；1552参考字段为空，不能记录答案匹配。

- **效果／验证**：审查命令通过，两题RM3→RM11事实投影及距离求和得到16／18；不是原题闭环。维护文档同步待实现边界。
- **下一步**：焦点对／查询身份后接RM32，保留用户后置范围；运行时未改，不更新历史回归数。

## 2026-11-20｜RM32数值周长实现

- **开发记录**：[docs/开发规格/50_RM32焦点三角形周长实现.md](docs/开发规格/50_RM32焦点三角形周长实现.md)
- `src/state/focal_perimeter_facts.py` → 新增焦点身份及查询。FocusPair保存曲线、无序焦点对和声明来源；collect_focus_pairs合并反序重复、拒绝歧义；FocalPerimeterQuery保存三个顶点，read_perimeter只读取唯一角色绑定的结果。
- `src/state/transition_state.py` → 扩展焦点对容器、事实收集和周长查询分派，不求焦点坐标。
- `src/solver/focal_perimeter_operations.py` → 新增公共计算与核验。focal_perimeter返回2√a²+2√c²；verify_coordinates核验已有点在椭圆上、焦点属于标准焦点集合且两焦点不重合，不写状态。
- `src/theorems/focal_perimeter_proposals.py` → 新增绑定和提案。check_perimeter_binding核对曲线、焦点对、第三点及归属；derive_focal_perimeter读取已提交参数与来源，提出角色身份键下perimeter，交应用器提交。
- `src/theorems/bound_application.py`、`src/theorems/models/model_032.py` → 扩展RM32候选和绑定入口，复用原子提交与回滚，保留旧模型入口。
- `tests/test_bound_focal_perimeter.py` → 新增17项，覆盖真实题、换轴、反序重复重排、缺c²／来源、错绑、已有坐标、退化求和、幂等及冲突回滚。

- **效果／验证**：998／1552固定链得16／18；17项新测试通过，补充隔离测试前相关回归819项通过，保存两题轨迹。1552参考为空，不计匹配。
- **下一步**：回到职责表选有限案例；原后置范围不变，非自主选择器。

## 2026-11-20｜RM30有限面积选型

- **开发记录**：[docs/开发规格/51_RM30焦点三角形面积契约.md](docs/开发规格/51_RM30焦点三角形面积契约.md)
- `scripts/audit/focal_area_contract.py` → 新增有限审查。probe按事实转录构造点并核验原曲线、夹角和行列式面积；audit保存5题输入与当前缺口。
- `docs/开发规格/artifacts/focal_area_contract.json` → 保存数据哈希、三题几何见证及延期范围，不是模型轨迹。
- **验证／效果**：三题独立面积√3/3、1、√3；可达最大角和不可达角检查通过。同步资格／输出契约及维护文档，运行时未改。
- **下一步**：先角度身份与查询，再数值RM30；保留后置范围及RM32退化求和语义。

## 2026-11-21｜RM30数值面积实现

- **开发记录**：[docs/开发规格/52_RM30数值焦点面积实现.md](docs/开发规格/52_RM30数值焦点面积实现.md)
- `src/state/focal_area_facts.py` → 新增角度事实和面积目标。AngleFact保留顶点、无序两侧点、弧度值及来源，collect_angles合并反序重复并拒绝矛盾；FocalAreaQuery与read_area只定位、读取唯一面积结果。
- `src/state/transition_state.py` → 扩展角度容器、解析及面积查询分派，pi仅在角度解析环境中作为常量提供。
- `src/solver/focal_area_operations.py` → 新增公共资格与计算。focal_area验证非退化和可达性后返回面积及余量；verify_point_angle以已有点坐标核对真实夹角，不提交焦点坐标。
- `src/theorems/focal_area_proposals.py` → 新增RM30绑定与提案。检查焦点对、归属、参数与角度来源，复用已有坐标归属核验，提出独立area身份下的面积；应用器负责提交。
- `src/theorems/models/model_030.py`、`src/theorems/theorem_library.py`、`src/theorems/bound_application.py` → 新增并注册RM30绑定入口与候选，沿用原子提交和回滚。
- `tests/test_bound_focal_area.py` → 新增23项，验证三题、轴向、角身份、来源、可达性、坐标矛盾、歧义、幂等和回滚。

- **效果／验证**：三题固定链得√3/3、1、√3，23项新测试、相关回归843项通过，保存三题轨迹。
- **下一步**：回到职责表选有限案例，后置范围保持不变。

## 2026-11-21｜RM22有限距离选型

- **开发记录**：[docs/开发规格/53_RM22焦点到渐近线距离契约.md](docs/开发规格/53_RM22焦点到渐近线距离契约.md)
- `scripts/audit/focus_asymptote_contract.py` → 新增选型审查。probe执行标准模型事实投影与四种点线距离核验；audit记录4题输入和缺口，并补y轴诊断。
- `docs/开发规格/artifacts/focus_asymptote_contract.json` → 保存数据哈希、真实输入及独立证据，不是RM22执行轨迹。
- **效果／验证**：两题与y轴诊断四种距离均√3，审查命令通过；维护文档同步同曲线查询与输出契约。
- **下一步**：先接查询身份，再数值RM22；用户后置范围保持不变。运行时未改，不更新历史回归数。

## 2026-11-22｜RM22数值共同距离

- **开发记录**：[docs/开发规格/54_RM22数值共同距离实现.md](docs/开发规格/54_RM22数值共同距离实现.md)
- `src/state/focus_asymptote_query.py` → 新增同曲线查询。FocusAsymptoteDistanceQuery保存双曲线身份；read_focus_asymptote_distance仅从唯一曲线方程且来源匹配的已提交属性读取结果，不进行几何推导。
- `src/state/transition_state.py` → 扩展查询解析及分派，拒绝跨曲线Focus／Asymptote组合，不扩展通用集合距离。
- `src/solver/focus_asymptote_operations.py` → 新增公共计算。focus_asymptote_distance检查正数值参数并返回√b²；verify_asymptote用规范化直线核验已有渐近线，不修改状态。
- `src/theorems/focus_asymptote_proposals.py` → 新增RM22绑定与提案。核验唯一曲线方程、已提交参数／框架和来源；检查已有c²及同曲线渐近线，提出focus_asymptote_distance，交应用器原子提交。
- `src/theorems/models/model_022.py`、`src/theorems/bound_application.py` → 接入RM22绑定入口和候选，保留旧入口；提交／冲突回滚复用原机制。
- `tests/test_bound_focus_asymptote.py` → 新增14项，覆盖真实题、换轴、不同a²同b²、多曲线隔离、缺来源、过期原式、渐近线矛盾、幂等和回滚。

- **效果／验证**：两题固定链均√3，14项新测试、相关回归857项通过，保存两题轨迹。
- **下一步**：回到职责表选有限案例；已有派生核验限c²／渐近线，左右别名及用户后置范围不变。

## 2026-11-23｜RM24有限数值选型

- **开发记录**：[docs/开发规格/55_RM24数值等轴性质契约.md](docs/开发规格/55_RM24数值等轴性质契约.md)
- `scripts/audit/equal_axis_contract.py` → 新增审查。CASES保存5题范围；audit验证既有链、半轴资格及解析缺口，不把基线轨迹当RM24执行。
- `docs/开发规格/artifacts/equal_axis_contract.json` → 保存数据哈希、原输入、执行模型及资格结果。
- **效果／验证**：审查通过，650／1412基线√2；2287拒绝资格、3316别名延期。维护文档同步输入／输出契约。
- **下一步**：数值RM24独立提案及边界测试，原后置范围保持；运行时未修改。

## 2026-11-23｜RM24数值等轴性质实现

- **开发记录**：[docs/开发规格/56_RM24数值等轴性质实现.md](docs/开发规格/56_RM24数值等轴性质实现.md)
- `src/solver/equal_axis_operations.py` → 新增数值资格计算。equal_axis_eccentricity核验有限正半轴平方且a²=b²，返回√2，供模型提案使用，不修改状态。
- `src/theorems/equal_axis_proposals.py` → 新增RM24绑定与提案。check_equal_axis_binding核对唯一双曲线方程；derive_equal_axis_eccentricity复用参数／框架核验，检查来源及已有c²一致性，提出eccentricity属性和等轴核验证据，交应用器提交。
- `src/theorems/models/model_024.py` → 扩展模型入口。propose_bound调用严格数值提案，保留旧入口隔离，不复用旧can_apply的放宽资格。
- `src/theorems/bound_application.py` → 扩展动作编排。enumerate_actions产生绑定曲线／方程的RM24候选，check_binding分派资格检查；属性提交、幂等和冲突回滚复用既有应用器。
- `tests/test_bound_equal_axis.py` → 新增19项测试。核验两题、换轴、缩放、非等轴、多曲线隔离、来源、过期原式、c²／e矛盾、重复及回滚，并对照既有离心率链。

- **效果／验证**：650／1412固定5→24均√2；19项新测试及相关回归876项通过。artifacts/equal_axis_traces.json保存两题真实执行轨迹；独立路径不等于新增可解题数量。
- **下一步／限制**：回到职责表选择有限案例；符号、别名等用户后置范围保持不变，未接自主选择器。

## 2026-11-25｜RM28数值双准线选型

- **开发记录**：[docs/开发规格/57_RM28数值双准线契约.md](docs/开发规格/57_RM28数值双准线契约.md)
- `scripts/audit/directrix_pair_contract.py` → 新增有限审查。CASES保存首批与延期案例；probe执行既有参数子链并独立核验双准线偏移及顶点距离比；audit保存原始输入、查询缺口和数据哈希，供RM28实现核对。
- `docs/开发规格/artifacts/directrix_pair_contract.json` → 保存参数事实投影及独立数学证据，不是RM28执行轨迹。
- **效果／验证**：审查命令通过，2779独立结果x=±1/2，y轴与缩放诊断一致；1834右准线查询延期。明确唯一曲线绑定、c²来源、双直线原子提案及集合只读契约。
- **下一步／限制**：先查询身份，再接数值RM28；运行时未改，未更新历史回归统计，用户后置范围不变。

## 2026-11-25｜RM28数值双准线实现

- **开发记录**：[docs/开发规格/58_RM28数值双准线实现.md](docs/开发规格/58_RM28数值双准线实现.md)
- `src/state/directrix_pair_query.py` → 新增双准线只读身份。DirectrixPairQuery保存曲线；pair_keys区分正负轴侧两条直线；pair_snapshot保存为EquationFact.source中的输入／输出摘要；read_directrix_pair核对来源及快照后返回规范化方程frozenset，不推导准线。
- `src/state/transition_state.py` → 扩展原始查询解析、方程目标分类和结果分派。Expression(Directrix(G))在G为Hyperbola时定位双准线；初态无结果，抛物线路径不变。
- `src/solver/directrix_pair_operations.py` → 新增公共计算。directrix_pair核验有限正参数及c²=a²+b²，返回实轴两侧的直线表达式，供提案使用，不提交状态。
- `src/theorems/directrix_pair_proposals.py` → 新增绑定与提案。check_directrix_binding复用唯一双曲线绑定检查；derive_directrix_pair核验参数来源及已有直线，提出缺失方程；等价已有结果保留，矛盾或过期拒绝。
- `src/theorems/models/model_028.py`、`src/theorems/theorem_library.py`、`src/theorems/bound_application.py` → 新增并注册RM28绑定入口及候选。propose_bound调用数值提案；原应用器负责双直线原子提交、幂等与回滚，不启用旧状态执行。
- `tests/test_bound_directrix_pair.py` → 新增23项验证，覆盖原题、换轴、缩放、多曲线、缺参数／来源、过期原式、部分补齐、冲突回滚、只读性和排除范围。
- `scripts/audit/directrix_pair_contract.py` → 更新既有审查。audit允许记录已支持的查询身份，不再强制断言原始查询失败；仍不执行RM28。
- **效果／验证**：2779原始查询固定5→12→28得到x=±1/2，23项新增测试、去重相关回归899项通过；保存真实执行轨迹。
- **下一步／限制**：回到职责表选有限案例；用户后置范围不变，未接自主选择器或旧答案比较器。

## 2026-11-26｜RM51有限斜率弦长选型

- **开发记录**：[docs/开发规格/59_RM51有限斜率弦长契约.md](docs/开发规格/59_RM51有限斜率弦长契约.md)
- `scripts/audit/slope_chord_contract.py` → 新增有限审查。CASES保存两题ID；probe执行已有RM78→RM41参数子链，独立计算有限斜率弦长，并用显式根坐标距离及RM50结果交叉核验；audit汇总原输入、弱标签、数据哈希及诊断。显式解根只用于审查，不是未来RM51的执行步骤。
- `docs/开发规格/artifacts/slope_chord_contract.json` → 保存根变量、回代映射、和积、斜率和数值核验证据，供实现时对照；不是RM51轨迹。
- **效果／验证**：审查命令通过，两题√15、8；明确y根到x坐标差转换、有限斜率资格及既有弦长属性复用。只形成独立RM51开发契约，未改运行时、未重跑历史899项回归。
- **下一步／限制**：先公共资格核验，再RM51绑定；原后置范围不变，竖直弦保留RM50路径。

## 2026-11-26｜RM51有限斜率弦长实现

- **开发记录**：[docs/开发规格/60_RM51有限斜率弦长实现.md](docs/开发规格/60_RM51有限斜率弦长实现.md)
- `src/theorems/intersection_proposals.py` → 扩展弦长模型提案。抽提verified_root_pair供RM50／51检查已有和积、判别式及两实根资格，不补缺失事实；新增derive_slope_chord_length核验来源和当前原式／回代一致性，提出已有chord_length属性，交应用器提交。
- `src/solver/intersection_operations.py` → 扩展公共计算。新增slope_chord_length，复用数值仿射与根差检查，读取α、γ，计算k=γ/α及|Δx|=|α|√(S²−4P)，返回长度及计算记录；α=0拒绝，不生成点坐标或状态。
- `src/theorems/bound_application.py` → 扩展动作编排。check_binding与enumerate_actions接入RM51的曲线／直线／消元关系绑定；提交、幂等和回滚复用原机制。
- `src/theorems/models/model_051.py` → 扩展模型入口。propose_bound调用独立数值提案，保留旧入口，不调用RM50模型。
- `tests/test_bound_slope_chord.py` → 新增26项验证。覆盖两题、联合／分步韦达、主变量交换、水平与竖直弦、缩放、多曲线、缺来源、过期原式、退化及冲突回滚。
- **效果／验证**：两题原始查询78→41→51分别√15、8，保存独立执行轨迹；新增26项、相关回归925项通过。增加独立模型路径，不声明新增可解题数量。
- **下一步／限制**：回到职责表选有限案例，竖直弦仍走RM50；后置范围不变，未接自主选择器。

## 2026-11-27｜RM73数值两点直线选型

- **开发记录**：[docs/开发规格/61_RM73数值两点直线契约.md](docs/开发规格/61_RM73数值两点直线契约.md)
- `scripts/audit/two_point_line_contract.py` → 新增有限审查。CASES保存两题ID；audit明确抽取A、B声明与坐标并保留原题查询；probe核验既有无序直线身份、独立行列式直线和两端点归属，供RM73实现对照，不提交状态。
- `docs/开发规格/artifacts/two_point_line_contract.json` → 保存原始输入、事实投影、诊断查询及水平／竖直证据；不是RM73轨迹或原题求解结果。
- **效果／验证**：审查命令通过，1168／1199事实投影分别得到2x−y−4=0、4x−3y+4=0，反序身份及水平／竖直诊断通过；原题最值／轨迹未解。
- **下一步／限制**：先双坐标绑定与快照，再RM73数值入口；运行时未修改，历史回归未重跑，后置范围不变。

## 2026-11-27｜RM73数值两点直线实现

- **开发记录**：[docs/开发规格/62_RM73数值两点直线实现.md](docs/开发规格/62_RM73数值两点直线实现.md)
- `src/solver/two_point_line_operations.py` → 新增公共计算。two_point_line核验两组有限实坐标不重合，计算并规范化行列式直线，返回表达式，不改状态。
- `src/state/two_point_line_facts.py` → 新增双坐标来源与快照核验。point_pair_inputs按无序端点身份读取当前坐标及来源；coordinate_snapshot绑定输入，line_snapshot将输入／输出摘要存入EquationFact.source；fresh_two_point_line仅核对来源和快照，供只读查询使用。
- `src/state/transition_state.py` → 扩展普通坐标输入和直线读取。坐标解析补记点声明来源；NamedLineQuery对RM73结果检查新鲜度，过期返回None，不重算直线，旧直线读取保持原语义。
- `src/theorems/two_point_line_proposals.py` → 新增绑定及提案。check_two_point_binding核验双坐标ID与动作快照；derive_two_point_line核对已有线，提出一条缺失直线，等价已有线不重复创建，冲突拒绝。
- `src/theorems/bound_application.py` → 扩展动作及提交。BoundAction新增可选coordinate_ids和coordinate_snapshot，其他模型拒绝携带；候选保存当前双坐标绑定，提交仅放行RM73正确身份／owner／role及快照的直线，原事务负责幂等与回滚。
- `src/theorems/models/model_073.py`、`src/theorems/theorem_library.py` → 新增并注册RM73。propose_bound调用数值两点提案，不接入旧状态执行。
- `tests/test_bound_two_point_line.py` → 新增28项验证，覆盖两题坐标、反序／重排、水平／竖直、缺坐标／来源、旧动作与结果失效、等价／冲突、多线歧义、隔离和幂等。
- **效果／验证**：1168／1199事实投影得到两条预期直线，保存RM73轨迹；新增28项、相关回归953项通过。原题最值／轨迹未求解。
- **下一步／限制**：回到职责表选案例；若接距离链先核验消费端新鲜度，后置范围不变。

## 2026-11-27｜RM73到RM52派生直线距离契约

- **开发记录**：[docs/开发规格/63_RM73_RM52派生直线距离消费契约.md](docs/开发规格/63_RM73_RM52派生直线距离消费契约.md)
- `scripts/audit/named_line_distance_contract.py` → 新增消费链审查。CASES选择870／3239三点投影；probe通过内部类型化查询诊断RM73→RM52，用坐标行列式距离交叉核验，并记录目标点变化及派生直线过期后的当前行为；audit保存原题、投影与数据哈希。
- `docs/开发规格/artifacts/named_line_distance_contract.json` → 保存原始查询缺口、数值基线及过期状态反例，供后续实现验收；不是原题求解报告，内部查询绕过明确标记。
- **效果／验证**：审查通过，两题投影距离3、6√10/5；复现原始复合查询未接入、RM52消费旧线及旧距离读取缺口。6261根式坐标解析另批。
- **下一步／限制**：先复合查询身份，再派生线核验与距离依赖证据原子提交／读取；运行时未改、历史回归未重跑，后置范围不变。

## 2026-11-27｜RM73到RM52派生直线距离实现

- **开发记录**：[docs/开发规格/64_RM73_RM52派生直线距离实现.md](docs/开发规格/64_RM73_RM52派生直线距离实现.md)
- `src/state/named_distance_evidence.py` → 新增距离依赖证据。DistanceSnapshot保存点／线／坐标／方程ID、依赖摘要及距离值；distance_inputs核验唯一新鲜RM73直线与数值目标坐标；make_distance_snapshot组织证据，read_named_distance只核对来源、快照和结果，不计算距离。
- `src/state/transition_state.py` → 扩展复合查询及证据容器。Distance(P,LineOf(A,B))复用无序直线身份和PointLineDistanceQuery；distance_snapshots保存已提交证据，相关距离读取经新鲜度检查，初态／过期返回None。
- `src/theorems/distance_proposals.py` → 扩展RM52消费提案。计算前核验派生线和目标来源，提出距离及匹配证据；已有数值缺证据或依赖过期拒绝补造，数值冲突拒绝，旧显式线／准线分支不变。
- `src/theorems/bound_application.py` → 扩展事务提交。Proposal增加distance_snapshots；应用器核对模型、绑定键、提案数值与当前依赖摘要，将证据和距离一起写入delta及状态，重复幂等、冲突回滚。
- `tests/test_bound_named_distance.py` → 新增21项测试。覆盖两题原始诊断查询、反序重排、点在线上为零、竖线／缩放、旧点／旧线／缺证据、多线歧义、隔离及回滚。
- **效果／验证**：870／3239原始诊断查询投影链得到3、6√10/5，保存双模型实际轨迹；新增21项、相关回归974项通过，过期消费及旧距离缺口已按有限范围修复。
- **下一步／限制**：回到职责表选案例；原题离心率／方程未解，后置范围不变，旧距离分支未全面迁移。

## 2026-11-27｜RM53数值两点距离选型

- **开发记录**：[docs/开发规格/65_RM53数值两点距离契约.md](docs/开发规格/65_RM53数值两点距离契约.md)
- `scripts/audit/point_pair_distance_contract.py` → 新增有限审查。CASES定位1199／5211；probe读取已有坐标与来源，计算距离平方和非负距离，并用独立几何距离核验；audit保留原题、投影及数据哈希，不执行RM53或提交结果。
- `docs/开发规格/artifacts/point_pair_distance_contract.json` → 保存两题坐标投影、查询入口缺口、反序与零距离等诊断证据，供后续实现验收；非原题求解或RM53轨迹。
- **效果／验证**：审查通过，1199／5211诊断距离5、2√13；明确同坐标／同一点距离为0，不能套用RM73非重合前提。原题轨迹未解。
- **下一步／限制**：先点对查询与绑定，再RM53计算和证据事务；运行时未改、历史回归未重跑，后置范围不变。

## 2026-11-27｜RM53数值两点距离实现

- **开发记录**：[docs/开发规格/66_RM53数值两点距离实现.md](docs/开发规格/66_RM53数值两点距离实现.md)
- `src/state/point_pair_distance.py` → 新增点对查询与证据。PointPairDistanceQuery按排序二元组表达距离目标并保留重复点；pair_inputs核验数值坐标／来源并生成摘要；PointPairDistanceSnapshot保存点对、坐标ID、摘要及结果，read_pair_distance只核验并读取，不推导距离。
- `src/solver/point_pair_operations.py` → 新增公共计算。point_pair_distance返回非负距离、坐标差及平方和；允许同一点／同坐标为0，不写状态。
- `src/theorems/point_pair_proposals.py` → 新增RM53绑定及提案。check_point_pair_binding核验双坐标ID和动作快照；derive_point_distance提出距离及证据，拒绝旧值缺证据／依赖过期和冲突，不创建直线。
- `src/state/transition_state.py` → 扩展类型分派与证据容器。两个声明Point的Distance解析为点对查询；point_pair_snapshots保存提交证据，读取过期返回None，既有点线／焦点查询继续按类型分派。
- `src/theorems/bound_application.py` → 扩展动作和事务。新增points二元组，仅RM53可用；复用coordinate_ids／coordinate_snapshot，候选由点对查询产生。Proposal增加点对证据映射，应用器核验绑定、键及摘要，将距离与证据原子提交并记录delta。
- `src/theorems/models/model_053.py` → 扩展已有模型入口。propose_bound调用独立数值点对提案，旧入口保留。
- `tests/test_bound_point_pair_distance.py` → 新增25项，验证两题、零距离、反序重排、水平／竖直、来源失效、相同距离不同坐标、隔离和回滚；`tests/test_bound_line_distance.py`调整旧语法断言，确认合法同点查询在点线专用切片中为inapplicable。
- **效果／验证**：两题投影5、2√13；新增25项、相关回归999项通过。调整同点查询兼容断言，保留点线专用切片范围。保存RM53实际轨迹，不代表原题轨迹目标完成。
- **下一步／限制**：回到职责表选案例；后置范围不变，未接自主选择器。

## 2026-11-28｜RM58数值三点面积选型

- **开发记录**：[docs/开发规格/67_RM58数值三点面积契约.md](docs/开发规格/67_RM58数值三点面积契约.md)
- `scripts/audit/coordinate_area_contract.py` → 新增有限审查。CASES定位870／3239；probe读取三坐标，核验一般三点行列式、六种排列及独立多边形面积；audit保存原题、投影、数据哈希和非原点／退化诊断，不执行RM58。
- `docs/开发规格/artifacts/coordinate_area_contract.json` → 保存面积预期、现有查询类型和未完成读取证据，供后续实现验收；非RM58轨迹或原题求解报告。
- **效果／验证**：审查通过，两题面积6、3；明确三点非退化资格、独立坐标证据及RM30／RM58双向一致性。原题离心率／方程未解。
- **下一步／限制**：先三点绑定和查询多来源契约，再RM58数值提案；运行时未改，历史回归未重跑，后置范围不变。

## 2026-11-28｜RM58数值三点面积实现

- **开发记录**：[docs/开发规格/68_RM58数值三点面积实现.md](docs/开发规格/68_RM58数值三点面积实现.md)
- `src/state/coordinate_area_facts.py` → 新增三坐标证据及交叉校核。area_inputs读取三点数值坐标和来源；CoordinateAreaSnapshot保存点／坐标ID、摘要和面积，read_coordinate_area只读核验；verify_area_agreement检查同三顶点的坐标／焦点结果，拒绝冲突及过期坐标证据。
- `src/solver/coordinate_area_operations.py` → 新增公共计算。coordinate_area核验有限实坐标与非共线资格，返回一般三点行列式及非负面积，不修改状态。
- `src/theorems/coordinate_area_proposals.py` → 新增RM58绑定及提案。核对三个坐标ID、动作快照和允许字段，计算后校核已有面积，提出数值及独立证据交应用器提交。
- `src/state/focal_area_facts.py`、`src/theorems/focal_area_proposals.py` → 扩展面积协调。保留FocalAreaQuery三顶点目标，focal_area_owners定位原焦点结果，read_area协调两条来源且坐标过期不回退；RM30仅在存在坐标结果／证据时增加反向一致性检查，纯RM30路径不变。
- `src/state/transition_state.py`、`src/theorems/bound_application.py` → 扩展证据容器、三点动作与事务。points／coordinate_ids支持按模型核验长度；RM58候选来自面积查询，新增coordinate_area_snapshots映射，提交前核验绑定和摘要，数值／证据一起写入delta及状态。
- `src/theorems/models/model_058.py`、`src/theorems/theorem_library.py` → 新增并注册RM58绑定入口，propose_bound调用坐标提案，不启用旧状态执行。
- `tests/test_bound_coordinate_area.py` → 新增26项验证，覆盖两题、六排列、非原点、退化／非数值、快照失效、隔离、RM30／58双向一致／冲突及歧义。
- **效果／验证**：870／3239投影面积6、3，保存RM58轨迹；新增26项、相关回归1025项通过。将RM30交叉校核限定在已有坐标结果／证据时，保持纯RM30歧义提交语义。
- **下一步／限制**：回到职责表选有限案例；原题目标未解，后置范围不变。

## 2026-11-29｜RM56底高面积依赖选型

- **开发记录**：[docs/开发规格/69_RM56底高面积依赖契约.md](docs/开发规格/69_RM56底高面积依赖契约.md)
- `scripts/audit/base_height_area_contract.py` → 新增底高依赖审查。probe显式回放RM73／53／52提交底线、底长和高，再独立核验乘积、换底及过期拒读；audit按id保存真实投影和数据哈希，供RM56实现验收。
- `docs/开发规格/artifacts/base_height_area_contract.json` → 保存原题目标、投影、实际依赖模型顺序及面积6／3的交叉核验结果，明确未执行RM56；不是原题求解报告。
- **效果／验证**：审查命令通过，两题底高乘积6／3，与独立RM58及行列式一致；换底一致，底端点变化后距离拒读。诊断显式切换查询，不是自主选择或RM56轨迹。
- **下一步／限制**：先底边角色、依赖摘要和多来源面积读取，再RM56提案／原子提交。运行时未改、历史1025项未重跑，原题目标及后置范围不变。

## 2026-11-29｜RM56数值底高面积实现

- **开发记录**：[docs/开发规格/70_RM56底高面积实现.md](docs/开发规格/70_RM56底高面积实现.md)
- `src/state/base_height_area_facts.py` → 新增底高身份与证据核验。base_inputs核对三顶点、底端点、对应底线及已提交的底／高；BaseHeightAreaSnapshot保存角色、方程ID、依赖摘要与面积，read_base_area仅核验并读取，依赖重新发布但值相同也使旧面积失效。
- `src/solver/base_height_operations.py` → 新增公共乘积计算。base_height_area只接收正有限实数底长和高，返回bh/2，不计算距离或修改状态。
- `src/theorems/base_height_proposals.py` → 新增RM56提案。check_base_binding核对动作依赖摘要；derive_base_area计算并提出面积与证据，validate_base_proposal在提交前检查完整负载，拒绝缺证据、错误值或夹带写入。
- `src/state/transition_state.py` → 扩展状态存储。base_height_area_snapshots按“三角形＋底边”的结果键保存证据，供只读查询与后续提交校核；原面积查询类型复用。
- `src/theorems/bound_application.py` → 扩展绑定与事务。BoundAction新增base_points和dependency_snapshot，仅RM56允许使用；enumerate_actions只从已齐备的底／高度量产生候选。Proposal新增底高证据映射，应用器核验后将面积和证据原子提交并记录delta。
- `src/state/coordinate_area_facts.py`、`src/state/focal_area_facts.py`、`src/theorems/focal_area_proposals.py` → 扩展面积协调。verify_area_agreement、read_area及RM30提案检查同三顶点不同底边／坐标／焦点结果；冲突拒绝，底高证据过期不回退其他来源，无底高记录时保持旧行为。
- `src/theorems/models/model_056.py` → 扩展已有模型入口。新增propose_bound调用底高提案；复用既有注册，旧状态接口保持不变。
- `tests/test_bound_base_height_area.py` → 新增45项验证。覆盖两题投影、六种角色排列、换底、零高度、依赖失效／重新发布、错绑、幂等、严格提交和RM30／58双向一致／冲突回滚。
- **效果／验证**：870／3239投影面积6／3；新增45项、相关回归1070项通过。不是原题求解或自主规划。
- **下一步／限制**：回到职责表选有限案例，后置范围不变。

## 2026-11-29｜RM57给定两边夹角面积选型

- **开发记录**：[docs/开发规格/71_RM57给定两边夹角面积契约.md](docs/开发规格/71_RM57给定两边夹角面积契约.md)
- `scripts/audit/sine_area_contract.py` → 新增选型审查。audit按ID27提取原始给定边角、记录数据哈希及当前解析缺口；probe独立计算两边夹角面积并用辅助坐标行列式交叉核验，辅助坐标不进入求解输入。
- `docs/开发规格/artifacts/sine_area_contract.json` → 保存原题／投影、边角角色、面积24、诊断角度结果和当前解析错误；明确未执行RM57，供下一批验收。
- **效果／验证**：审查命令通过，ID27投影面积24；锐／直／钝角与退化边界独立核验。当前给定长度解析尚不支持，非RM57执行或原题求解。
- **下一步／限制**：先给定长度事实及夹角绑定，再RM57提案与证据提交；RM53派生长度适配另批。运行时未改、历史1070项未重跑，用户后置范围不变。

## 2026-11-29｜RM57给定两边夹角面积实现

- **开发记录**：[docs/开发规格/72_RM57给定边角面积实现.md](docs/开发规格/72_RM57给定边角面积实现.md)
- `src/state/given_length_facts.py` → 新增给定长度输入。collect_given_lengths完整解析正整数／有理数字面量，规范无序端点并合并同值来源；GivenSegmentLengthFact保存端点、精确长度和输入来源，不生成RM53证据。
- `src/state/sine_area_facts.py` → 新增边角绑定与结果证据。sine_inputs核验角顶点、两条邻边、来源及已有坐标一致性；SineAreaSnapshot保存角色键、依赖摘要和面积，read_sine_area仅核验并读取，新增坐标或同值新来源也使旧快照失效。
- `src/solver/sine_area_operations.py` → 新增公共数值计算。check_sine_inputs核验正有限边长及0<theta<pi；sine_area返回ab·sin(theta)/2，不求边长、不修改状态。
- `src/theorems/sine_area_proposals.py` → 新增RM57提案与负载核验。check_sine_binding检查允许字段及摘要；derive_sine_area提出面积和证据，validate_sine_proposal在写入前拒绝缺证据、错误值或额外状态变化。
- `src/state/transition_state.py` → 扩展解析和存储。given_lengths保存给定长度事实，sine_area_snapshots保存已提交面积证据；原三顶点面积查询复用，初态不计算面积。
- `src/theorems/bound_application.py` → 扩展动作与事务。RM57复用points、point和dependency_snapshot绑定三顶点、角顶点及依赖；候选仅消费齐备事实，Proposal新增正弦面积证据映射，应用器严格核验后原子提交并记录delta。
- `src/state/coordinate_area_facts.py`、`src/state/focal_area_facts.py`、`src/theorems/focal_area_proposals.py` → 扩展面积协调。verify_area_agreement、read_area及RM30提案检查RM57与已有路径和不同角顶点的一致性；缺证据／过期不回退，无RM57记录时保留旧行为。
- `src/theorems/models/model_057.py` → 扩展已有入口。propose_bound调用给定边角提案，复用既有注册，旧状态接口保留。
- `tests/test_bound_sine_area.py` → 新增53项测试。覆盖ID27、边角输入、反序重排、缺来源、旧快照、坐标互补角矛盾、RM30／56／58两种顺序、多顶点、严格提交、幂等回滚及只读查询。
- **效果／验证**：ID27投影面积24，无补造坐标／RM53结果；新增53项、相关回归1123项通过，文档链接及diff格式检查通过。
- **下一步／限制**：回到职责表选有限案例；原题离心率未解，RM53派生长度适配及用户后置范围不变。

## 2026-11-29｜RM49给定两直角边求斜边选型

- **开发记录**：[docs/开发规格/73_RM49给定直角边求斜边契约.md](docs/开发规格/73_RM49给定直角边求斜边契约.md)
- `scripts/audit/hypotenuse_contract.py` → 新增斜边选型审查。probe复用现有边角身份核验，独立计算平方和正根并用辅助点距交叉核验；audit按ID27保存原题、事实投影、数据哈希与查询缺口，不执行RM49。
- `docs/开发规格/artifacts/hypotenuse_contract.json` → 保存角色键、输入来源、预期平方100和长度10、反序／重排及非直角诊断，标明未执行RM49；辅助坐标只用于审查，不进入求解输入。
- **效果／验证**：审查通过，ID27投影斜边10；角色反序／重排及非直角拒绝核验通过。拟议点对线段长度查询尚未解析，非RM49执行或原题求解。
- **下一步／限制**：先查询和直角角色，共享边角核验，再RM49计算／证据／严格提交。运行时未改，历史1123项未重跑，后置范围不变。

## 2026-11-29｜RM49给定两直角边求斜边实现

- **开发记录**：[docs/开发规格/74_RM49给定直角边求斜边实现.md](docs/开发规格/74_RM49给定直角边求斜边实现.md)
- `src/state/side_angle_facts.py` → 抽提共享边角核验。given_side_angle_inputs读取同三点的两条给定边与夹角，核对角色、来源和已有坐标，返回输入及摘要；不计算面积或斜边。
- `src/state/sine_area_facts.py` → 保留RM57证据职责。sine_inputs改为调用共享核验的兼容入口，既有面积快照与读取语义不变。
- `src/state/hypotenuse_facts.py` → 新增线段目标与斜边证据。SegmentPairLengthQuery表示两个不同点间的线段长度目标；hypotenuse_inputs核验直角并将目标第三边来源纳入摘要。HypotenuseSnapshot保存角色、平方与长度；read_segment_pair_length只读核验同目标全部结果，过期／冲突不回退。
- `src/solver/hypotenuse_operations.py` → 新增公共计算。hypotenuse接收两条正有限数值直角边，返回平方和及唯一正根，不写状态。
- `src/theorems/hypotenuse_proposals.py` → 新增RM49提案。check_hypotenuse_binding校核角色与摘要；derive_hypotenuse计算后检查已有第三边／目标坐标和同目标结果，提出平方、长度与证据；validate_hypotenuse_proposal严格核验完整负载。
- `src/state/transition_state.py` → 扩展查询与存储。Length(LineSegmentOf(A,B))解析为无序点对目标，hypotenuse_snapshots保存提交证据，答案读取分派到只读核验；与Length(H)及Distance(A,B)保持独立。
- `src/theorems/bound_application.py` → 扩展候选与事务。RM49复用points、point及dependency_snapshot绑定三角形与直角顶点；候选由当前目标寻找第三点，Proposal新增斜边证据映射，应用器核验后原子提交并记录delta。
- `src/theorems/models/model_049.py` → 扩展已有入口。propose_bound调用斜边提案，复用原注册，旧状态接口保留。
- `tests/test_bound_hypotenuse.py` → 新增45项验证。覆盖ID27、反序／重排、直角资格、目标边／坐标冲突、依赖失效、多顶点结果、严格提交、幂等、只读查询及RM53隔离。
- **效果／验证**：ID27投影斜边10；本批新增45项，相关回归1168项通过，原RM57兼容。文档链接及diff格式检查通过。
- **下一步／限制**：回到职责表选有限案例；原题离心率未解，派生长度消费及用户后置范围不变。

## 2026-12-04｜RM27数值椭圆双准线选型

- **开发记录**：[docs/开发规格/75_RM27数值椭圆双准线契约.md](docs/开发规格/75_RM27数值椭圆双准线契约.md)
- `scripts/audit/ellipse_directrix_contract.py` → 新增选型审查。probe显式回放标准参数及RM11，再独立计算准线并核验双侧焦点／准线距离比；audit按id保存投影、原题和数据哈希，不执行RM27。
- `docs/开发规格/artifacts/ellipse_directrix_contract.json` → 保存参数链、预期x=±4／y=±10/3、距离比和当前查询缺口，供下一批验收，非原题解答。
- **效果／验证**：审查通过，5491／5290投影双准线及双侧距离比一致；仅执行RM3／4与RM11，未执行RM27，未重跑历史1168项回归。
- **下一步／限制**：先Ellipse集合查询与类型化快照，再RM27计算／提案／严格提交；方向选择和抛物线关联未解，后置范围不变。

## 2026-12-09｜RM27数值椭圆双准线实现

- **开发记录**：[docs/开发规格/76_RM27数值椭圆双准线实现.md](docs/开发规格/76_RM27数值椭圆双准线实现.md)
- `src/solver/directrix_pair_operations.py` → 扩展公共双准线计算。directrix_pair新增kind关键字，Ellipse校核a²>b²>0、c²=a²−b²后返回两条轴向直线；默认Hyperbola仍校核c²=a²+b²，不修改状态。
- `src/state/directrix_pair_query.py` → 扩展集合读取和类型化快照。pair_snapshot将实体类型与生产模型纳入摘要，分别标记RM27／RM28；read_directrix_pair只读完整、新鲜的两条准线并返回无序集合，不推导参数或准线。
- `src/state/transition_state.py` → 扩展查询解析。Expression(Directrix(...))的集合目标允许Ellipse，复用DirectrixPairQuery；不接RightDirectrix或OneOf选择。
- `src/theorems/directrix_pair_proposals.py` → 扩展绑定和提案。check_directrix_binding分别核验RM27椭圆／RM28双曲线及允许字段；derive_directrix_pair消费已提交参数，提出两条方程与来源。新增validate_directrix_proposal严格校核RM27完整负载，拒绝缺一条或夹带写入。
- `src/theorems/bound_application.py` → 扩展候选及提交入口。RM27候选绑定椭圆原式，应用器在写入前检查完整提案，复用事务提交两条准线；部分有效结果补齐、重复幂等、冲突回滚。
- `src/theorems/models/model_027.py` → 扩展已有模型入口。propose_bound调用双准线提案，复用现有注册；旧状态入口保留。
- `tests/test_bound_ellipse_directrix.py` → 新增29项验证。覆盖5491／5290投影、轴向／缩放、多曲线及类型隔离、缺来源／过期／冲突、部分补齐、严格负载、退化参数和只读查询；原RM28测试同时验证兼容。
- **效果／验证**：5491／5290投影x=±4、y=±10/3；双准线专项52项（新增29项）、相关回归1197项通过。命令：`python3 -m pytest -q tests/test_bound_*.py tests/test_theorem_missing_models.py tests/test_solver_symbolic.py tests/test_answer_extractor_symbolic_solver.py tests/test_evaluation_protocol.py`。文档链接及diff检查通过。
- **下一步／限制**：回到职责表选有限案例；旧格式准线快照需从原始事实重放，右准线选择／抛物线关联及用户后置范围不变。

## 2026-12-25｜P1：Conic-Solver 新核心

- **开发记录**：[docs/核心开发/00_P1核心计划.md](docs/核心开发/00_P1核心计划.md)
- 新包 `src/conic_solver/`（分支 `conic-solver-core`）：通用解析器（lang）、问题表示模型与目标（representation）、TP 框架与 19 个试点 TP（patterns：0–13、17、21、29、52、53）、应用器／符号闭包／答案抽取／回放与有界搜索（engine）、数据加载／答案比较／覆盖率（eval）。
- `AGENTS.md` 已按新决策重写；`doc/project_structure.md` 新增新核心导航，旧流程标为历史参考。
- **效果／验证**：解析 100%，语义解释约 96%，目标解析 ≥99.6%；`python3 -m pytest tests/conic_solver -q` 45 项通过；v3 标注引导搜索答对 644 题（3 题错误，均为数据问题）。
- **下一步／限制**：P2 按族实现其余 61 个 TP；第二批目标（Range/Min/Max/轨迹、分情况分支）未处理；预测器（P3）未开始。

## 2026-12-25｜P2-A：直线–曲线交点族

- **开发记录**：[docs/核心开发/01_P2交点族计划.md](docs/核心开发/01_P2交点族计划.md)
- `src/conic_solver/patterns/tp_intersection.py`、`tp_chord.py` → 新增 17 个 TP：78（代入／参数化）、72、41–43、65–67、50、51、33–35、54、55、59、61；方向覆盖按关系类型判断，遗漏情形单独标记。
- `engine/closure.py`、`extract.py`、`applicator.py` → 对称约化、析取约束、定义式、k·t = 1 恒等式、候选根经线性别名核对不等式；存在遗漏情形时不抽取答案。
- `engine/replay.py` → 搜索预算按新状态计、标注贪心后的饱和阶段、轨迹最小化、时间预算。
- `eval/answers.py` → 逗号分隔的值列表按集合比较。
- **效果／验证**：本族 532 题搜索答对 154 题（此前 2 题），精确率 98.7%（2 题错误为数据问题）；`python3 -m pytest tests/conic_solver -q` 68 项通过。
- **下一步／限制**：覆盖 28.9%，未达 35% 目标，主要缺共线、点差、面积、圆等 TP；平均耗时未达 1 s 目标；v3 全体探针待下一批后重跑。

## 2026-12-25｜P2-B：共线与点差族

- **开发记录**：[docs/核心开发/02_P2共线与点差族计划.md](docs/核心开发/02_P2共线与点差族计划.md)
- `src/conic_solver/patterns/tp_point_difference.py`、`tp_collinear.py` → 新增 TP 44、45、46（含斜率积模式）、40、62（三点共线、长度比、平行）；竖直弦覆盖与中点弦存在性检查。`tp_standard.py` → TP 3／5 增加 `classify` 模式。
- `representation/builder.py` → 无端点的弦补匿名端点；`LineOf(P,Q)` 与过两已知不同点的直线合并；中点在弦所在直线上。
- `engine/closure.py`、`extract.py`、`replay.py` → 参数定义回代、目标表达式求值、对称等价判断改为以目标为准、含参数答案延后到饱和后读出、最小化单独计时。
- `eval/data.py` → 勘误表接入（`reference_answer(record, use_errata)`，只用于轨迹构建与诊断）。
- `data/answer_errata.json` → 补入 7300（参考答案斜率写反）、6863（形式化与原题不一致），共 7 条；此后由 Claude 维护。
- `doc/` → 旧文档改名为 `api_reference_EGR.md`、`project_structure_EGR.md`（历史参考）；新建 `api_reference.md`（conic_solver 接口）与 `project_structure.md`（新核心导航）；`AGENTS.md` 的“记录与提交”补充两条规则。
- **效果／验证**：本族 567 题答对 192 题（此前 88），P2-A 532 题答对 212 题（此前 154），两族精确率均 ≥ 98%，错题均为数据问题；v3 全体首版范围 4169 题答对 1297 题（P1 为 644），精确率 98.6%；`python3 -m pytest tests/conic_solver -q` 96 项通过。
- **下一步／限制**：长度比的两值答案需分情况读出（第二批）；最小化应按实例回放；下一族建议面积 56–58／68 与圆 75–76。

## 2026-12-25｜P2-C：三角形度量、面积与圆族

- **开发记录**：[docs/核心开发/03_P2面积与圆族计划.md](docs/核心开发/03_P2面积与圆族计划.md)
- `src/conic_solver/patterns/tp_triangle.py`、`tp_circle.py` → 新增 TP 47、49、56、57、58、30、31、32、68、75（read／construct）、76（line／tangent_point／circles），共 52 个 TP。
- `patterns/common.py`、`tp_chord.py`、`tp_collinear.py`、`tp_standard.py` → `direction`、`line_members`、`foci`、`segment_or_new`；TP 61 统一取方向向量；椭圆未指明顶点记为析取。
- `representation/builder.py` → 直径、周长定义，裸轴线段作长度。
- `engine/closure.py`、`extract.py` → |F₁F₂| = 2c、曲线–曲线交点代入、`not_on` 转 ≠、周期根归一、e = 0 与 e ≠ 0 冲突、含自由未知量的解族不赋值、目标符号检查、对称约化限时、候选方程去重。
- `eval/answers.py` → 识别 `arccos15/17` 写法。`data/answer_errata.json` → 补入 48、6031、4275、5819、6774、3284，共 13 条。
- **效果／验证**：本族 946 题答对 298 题（此前 95），交点族 239、共线与点差族 214，v3 首版 4169 题答对 1576 题（此前 1297），精确率 98.7%（除去勘误题 99.6%）；`python3 -m pytest tests/conic_solver -q` 133 项通过。
- **下一步／限制**：两值答案需分情况读出（第二批）；7 道历史真错题待诊断；轨迹最小化应按实例回放；下一族可选切线 37–39 与齐次化 77。


## 2026-12-26｜经验证的轨迹数据集

- **开发记录**：[docs/核心开发/04_轨迹数据集计划.md](docs/核心开发/04_轨迹数据集计划.md)
- `src/conic_solver/engine/applicator.py` → `apply_pattern(..., binding=...)` 只试指定的绑定；`binding_signature`。
- `engine/replay.py` → `replay_steps` 按“TP＋模式＋绑定”逐步回放，报告失败的步；`minimize` 改为按实例删步；`search` 在答对后自动最小化。
- `eval/trajectories.py`（新）→ 记录构建、冻结代码快照的并行导出、汇总、版本比较（`export`／`compare` 命令）。
- `data/answer_errata.json` → 5819 的更正答案改用数据集写法 `arccos(1/3)`。`.gitignore` 忽略 `data/trajectories/`；AGENTS.md 增加“每批结束时导出并比较”。
- **效果／验证**：第一版导出 5357 条记录，用时 67 分钟；solved 1593 题（1582 题按官方答案、11 题按勘误答案），首版覆盖 38.2%，精确率 99.4%。与 P2-C 探针相比新增 18 题、丢失 0 题。最小化后平均步数 5.60 → 3.52，与弱标注 TP 集合完全一致的只有 22.2%。`python3 -m pytest tests/conic_solver -q` 143 项通过。
- **下一步／限制**：35 条最小化未完成；5819 下次导出计为 solved；下一族按 `missing_tps` 优先级做切线 37–39 与齐次化 77。


## 2026-12-27｜P2-D：切线与齐次化族

- **开发记录**：[docs/核心开发/05_P2切线与齐次化计划.md](docs/核心开发/05_P2切线与齐次化计划.md)
- `src/conic_solver/patterns/tp_tangent.py`（新）→ TP 37（椭圆参数化）、38／39（`at_point`、`contact_chord`）。`tp_parameters.py` → TP 77（`eccentricity`、`ratio`，消元后对每个根做 b > 0、长度为正的可行性检查）。`registry.py` 加入 tp_tangent，共 56 个 TP。
- `representation/builder.py`、`patterns/common.py` → `TangentOfPoint`／`TangentPoint` 的切点认定（`via`、`point_status`），切线集合展开到成员；TP 66、76 改为读取认定结果。`tp_standard.py` → TP 3–6 补轴端点。
- `engine/closure.py` → 由形状量确定的坐标、截距、连通小方程组；含 |u| 的方程分情况求解；整组解的不等式检查、点集别名去重；解表完整性检查（`missed_real_solution`）；`_solve` 进程内记忆。`extract.py` → 约去公因子、方程系数的已知非零公因子。
- `data/answer_errata.json` → 补入 7348、1857（参考答案错误）、717、4056（形式化笔误），共 17 条。
- **效果／验证**：导出 `v3_6473ed7-dirty` 答对 1719 题（基线 1593），首版覆盖 41.2%，精确率 99.54%；本族 307 题答对 70（基线 44，目标 ≥ 62）。与基线比较：新增 134 题，丢失 8 题，其中 6 题单进程重跑答对，属于时间波动；新错 2 题（717、4056）。`python3 -m pytest tests/conic_solver -q` 177 项通过。
- **下一步／限制**：717、4056 是形式化矛盾，读出答案前不核对全部已知量就发现不了，未达到“丢失 0、新错 0”；两条切线的答案需分情况读出；77 题集主要卡在 19／20、16、渐近线集合关系；超过 20 s 的答对题增到 134 道，下一批考虑按代价排序 TP。


## 2026-12-27｜闭包边界审计

- **开发记录**：[docs/核心开发/06_闭包边界审计.md](docs/核心开发/06_闭包边界审计.md)
- `src/conic_solver/engine/closure.py` → 无法区分的解组不再取第一组，只写目标读数（`_store_readout`）；`missed_real_solution` 按绝对值分情况、逐个平方掉至多 3 个根号；SymPy 返回空解的恒等式不报冲突（`_vanishes_identically`）；目标符号判定不了时按数值定号。没有规则移出闭包。
- `engine/extract.py`、`representation/model.py` → 新字段 `goal_readout`，值目标与方程目标按部分读取。
- `tests/conic_solver/test_closure_boundary.py`（新）→ 9 项边界测试。`doc/api_reference.md` 第 3、5、6 节按“纯代数／表示恒等式”重写闭包规则。
- **效果／验证**：审计结论是闭包中没有领域知识规则；只用闭包能解 10 题（首版 0.24%）。导出 `v3_5956f9c-dirty` 答对 1718 题（基线 1719），精确率 99.54%，平均 3.60 步，0 步轨迹 10 题。与基线比较：新增 4 题（用到本批修改：1507；其他：29、1220、4480），丢失 5 题（1117、5803 为时间波动；181、1564、2256 原来靠静默选根答对），新错 0 题。`python3 -m pytest tests/conic_solver -q` 186 项通过。
- **下一步／限制**：三角方程的解表完整性仍未检查（59 道答对题触发）；181、1564、2256 需要对称读出；回放随哈希种子变化（E5），另开任务。


## 2026-12-28｜回放可复现性

- **开发记录**：[docs/核心开发/07_回放可复现性.md](docs/核心开发/07_回放可复现性.md)
- `src/conic_solver/patterns/tp_collinear.py` → TP 62 `ratio` 的绑定枚举（`_segment_pair`）先把两段长度符号按字符串排序，再定向 (P, R, Q, λ)。原来按集合顺序取，定向随 `PYTHONHASHSEED` 变化。方程不变，只固定绑定签名。
- `tests/conic_solver/test_replay_determinism.py`（新）→ 在子进程中分别用种子 0 和 1 回放并搜索 3166，比较状态摘要与轨迹。`doc/api_reference.md` 注明回放与种子无关，以及 TP 62 的定向规则；`doc/project_structure.md` 增加本行。
- **效果／验证**：
  - 基线 `v3_5956f9c-dirty`（1718 题）的并行回放：修改前种子 0 下 1713 题、种子 1 下 1708 题；修改后种子 0–3 下各 1712 题，全部状态摘要相同。失败的 6 题中，5 题是旧数据中 TP 62 定向相反，另一题是 3036。
  - 63 题子集在种子 0–9 下摘要一致。60 题搜索子集在种子 0 和 1 下的答对集合与轨迹都一致；修改前有 5 题的轨迹不同。
  - 导出 `v3_908fd4e-dirty`：答对 1716 题。丢失的 3765、6785 单进程重跑都答对，属于时间波动；新增 0 题，新错 0 题。新导出在种子 0 和 1 下都回放 1715 题。
  - `python3 -m pytest tests/conic_solver -q` 共 188 项通过。
- **下一步／限制**（待确认，见 07 第 6 节）：
  - `closure.time_limit` 按墙钟时间计时，负载高时结果会变。`test_absolute_values_are_split_into_sign_cases` 的失败是这个原因，与种子无关。
  - TP 37、56 的 `bind` 会在真实状态上创建坐标符号，3036 的轨迹依赖这个副作用，不能精确回放。


## 2026-12-28｜回放可复现性（二）：只读绑定与 CPU 时限

- **开发记录**：[docs/核心开发/07_回放可复现性.md](docs/核心开发/07_回放可复现性.md)（第 8 节）
- `src/conic_solver/patterns/tp_tangent.py`、`tp_triangle.py` → TP 37 `parametrize` 和 TP 56 `_axis_parallel_base` 在枚举绑定时不再创建坐标符号，判断结果不变。
- `engine/applicator.py` → `apply_pattern` 在 `bind` 前后比较状态的规模签名（`_footprint`），有变化就抛 `BindMutation`。
- `engine/closure.py` → `time_limit` 改按进程 CPU 时间计时（`ITIMER_PROF`）。
- `tests/conic_solver/test_replay_determinism.py` 新增 4 项：搜索轨迹可以精确回放、`bind` 不创建坐标、修改状态的 `bind` 报错、时限只计 CPU 时间。`doc/api_reference.md` 同步。
- **效果／验证**：
  - 全体答对轨迹的绑定扫描：修改状态的 `bind` 从 2 个模式（189 题）降到 0。
  - 导出 `v3_54522f6-dirty`：答对 1717 题（上一版 1716），精确率 99.54%。新增 1384、2123、2337、6539，来自只读绑定；丢失 3036（原来靠副作用答对），1769、5772 单进程重跑答对，属于时间波动；新错 0 题，crash 0 次。
  - 新导出在种子 0、1 下都回放 1717／1717 题，状态摘要相同。
  - `python3 -m pytest tests/conic_solver -q` 共 192 项通过。
- **下一步／限制**：
  - 本机有性能核和能效核。负载下进程跑在能效核上，同一求解要用更多 CPU 时间，所以 2768 的测试在负载下仍会超时失败。
  - 要彻底消除这类波动，需要确定性预算或调大 `SOLVE_SECONDS`。
  - 搜索与最小化的预算仍按墙钟时间计算。


## 2026-12-29｜P2-E：双曲线渐近线与通径族

- **开发记录**：[docs/核心开发/08_P2渐近线与通径族计划.md](docs/核心开发/08_P2渐近线与通径族计划.md)
- `src/conic_solver/patterns/tp_latus.py`（新）→ TP 18／19／20（`chord` 全长 2b²/a 或 2p，`half` 焦点到端点 b²/a 或 p）。`tp_lines.py` → TP 22（`distance` d = b、`foot` \|FM\| = b）、23（`construct`：共渐近线系，量 `lam[G]`，记 λ ≠ 0，焦点轴可判定时记 λ 的符号）、24（`perpendicular`、`relate`）。`registry.py` 加入 tp_latus，共 62 个 TP。
- `patterns/common.py` → `perpendicular_to_focal_axis`、`carrier_lines`。`representation/builder.py` → `resolve_feet`：R1（垂足在两条直线上，两线垂直）、R2（与同一条直线垂直的匿名渐近线是同一条）。闭包不变。
- `tests/conic_solver/test_asymptote_latus.py`（新）→ 36 项；`test_replay_determinism.py` 增加 3473（TP 23）。`data/answer_errata.json` → 补入 3450、6488（参考答案缺指数），共 19 条。`doc/api_reference.md`、`doc/project_structure.md` 同步。
- **效果／验证**：
  - 本族 306 题答对 138（基线 26，目标 ≥ 70）。
  - 导出 `v3_022389e-dirty` 答对 1916 题（基线 1717），首版覆盖 45.95%，精确率 99.53%，平均 3.52 步。
  - 与基线比较：新增 201 题，其中 186 题用到 TP 18–24，14 题来自 R1，1 题为时间波动；丢失 2 题，6972 为时间波动，4196 为真丢失；新错 1 题（6488，已勘误）。
  - R1／R2 的 400 题抽样：丢失 0，超时没有增多，所以保留。
  - 用到新 TP 的 198 条轨迹全部精确回放。`python3 -m pytest tests/conic_solver -q` 228 项通过。
- **下一步／限制**：
  - 4196：18 `half` 之后，37 产生三角方程，搜索超出预算。试过限制 37，但另丢 5 题，已撤回；需要在搜索中按代价排序 TP。
  - 垂足类 46 题只答对 1 题，缺 \|OM\| = a 与垂足坐标。
  - 下一批首项：TP 3–10 的“写出标准式”（D7）。


## 2026-12-29｜P2-F：TP 3–10 的写出标准式

- **开发记录**：[docs/核心开发/09_P2写出标准式计划.md](docs/核心开发/09_P2写出标准式计划.md)
- `src/conic_solver/patterns/tp_standard.py` → TP 3–10 各加一个写出模式（3／5 `write_x`、4／6 `write_y`、7–10 `write_right`／`left`／`up`／`down`，方向 G2A）：类型与焦点轴（开口）确定后，用曲线的 a、b（或 p）写出标准式，建立 frame 与焦点、顶点坐标；椭圆记 a > b；中心不确定在原点时记“标准位置”假设。
- `patterns/common.py` → `focal_axis`、`parabola_opening`、`standard_centre`（判定不了或提示矛盾时为 None，不选择）、`common_asymptote_source`（从 tp_lines 移来）、假设文本。`tp_lines.py` → TP 23 改用这些函数。`tp_parameters.py` → TP 77 `eccentricity` 在 c 已是数值时不绑定（原来会得出 e = c）。闭包不变。
- `tests/conic_solver/test_standard_form.py`（新）→ 33 项；`test_replay_determinism.py` 加 6711。`data/answer_errata.json` → 补入 1213、2130、5170、5235（参考答案错误），共 23 条。`doc/api_reference.md`、`doc/project_structure.md` 同步。
- **效果／验证**：
  - 求方程而未给方程的 392 题答对 236（基线 83，目标 ≥ 200）：椭圆 63、双曲线 132、抛物线 41。
  - 导出 `v3_d22ca3e-dirty` 答对 2103 题（基线 1916），首版覆盖 50.43%，精确率 99.57%，平均 3.48 步。
  - 与基线比较：新增 189 题，其中 186 题用到写出模式（34 题在本批题集外），6488 为勘误生效，5772、6785 为时间波动；丢失 2 题（3765、4198），单进程重跑都答对，属于时间波动；新错 1 题（5235，已勘误）。带假设的答对轨迹 86 → 139；用到 TP 23 的轨迹 104 → 67（38 题改走写出 ＋ 21）。
  - 带假设的 55 道探针新增题，原题都写了“标准方程”“焦点在 x 轴上”或“以坐标轴为对称轴”，没有收紧假设。改动前后回放基线中用到 TP 23 的 104 条、TP 77 的 42 条轨迹，状态摘要完全一致。400 题抽样 400／400，耗时与对照组持平。用到写出模式的 226 条轨迹全部精确回放。`python3 -m pytest tests/conic_solver -q` 261 项通过。
- **下一步／限制**：
  - 闭包批：方程组中被唯一确定的未知量（09 的 C1，两焦半径之和为常数的 4732 等）。
  - 轴判定不了的单个答案题约 68 道（椭圆过两点需要 mx² + ny² = 1；`pm` 写法要先在 R₀ 中解释）；两条方程集合的 61 题属于第二批。


## 2026-12-29｜全标注未解题诊断

- **开发记录**：[docs/核心开发/10_全标注未解题诊断.md](docs/核心开发/10_全标注未解题诊断.md)；逐题归因 [docs/核心开发/10_逐题归因.jsonl](docs/核心开发/10_逐题归因.jsonl)（307 题：主因、次因、模块、修正方式、依据）
- `src/conic_solver/eval/diagnose.py`（新）→ 离线诊断工具（读参考答案、弱标注与 `process`，正式求解路径不得导入）：R₀ 信号、标注饱和与全池单调饱和、约束库的代数检验（lex Gröbner 消元）、分层抽样与外推、大预算复跑。求解代码（patterns、engine、representation）未改。
- `tests/conic_solver/test_diagnose.py`（新）→ 7 项：问题类型口径、抽样与外推、C1 型约束库的检验（4732）、`pm` 信号（876）、求解路径不导入诊断模块。`doc/api_reference.md` 增加第 8 节，`doc/project_structure.md` 增加本行与模块行。
- **效果／验证**：
  - 对象为 `v3_d22ca3e-dirty` 中 status 为 unresolved 且无 `missing_tps` 的 1798 题；按耗时档 × 问题类型分层抽 307 题（`random.Random(10)`），判定规则在人工归因前写定。
  - 主因外推（约 95% 区间）：第二批 393（324–462）、R₀ 表示 405（332–479）、TP 绑定与判型 351（281–421）、闭包 263（202–324）、TP 输出 148（99–197）、数据 107、不确定 77、搜索 48、抽取 6。
  - 按修正方式：TP 3–10 读参判型约 237 题（预计收益 150–220）、闭包纯代数约 263 题（44 道样本中 34 道经代数检验确认约束库已定答案，预计 150–250）、R₀ 集合成员与分支约 286 题（预计 120–200）。
  - 满预算档 153 题大预算复跑（60 s、深度 9、600 个新状态）解出 7 题，答案都正确；只差预算的外推约 42 题。
  - 勘误未补入，候选 7733、7316 列在记录中。`python3 -m pytest tests/conic_solver -q` 共 268 项通过。
- **下一步／限制**：建议下一批为 P2-G 读参判型，再做扩展后的闭包批（C1 并入目标导向的消元、C-pair、C-sym、C-subst）；人工归因的次因可能漏记，收益按把握打了折；代数检验在复数上进行，`underdetermined` 偏保守。


## 2026-12-29｜P2-G：TP 3–10 读参判型与 TP 54 绑定修补

- **开发记录**：[docs/核心开发/11_P2读参判型与绑定修补计划.md](docs/核心开发/11_P2读参判型与绑定修补计划.md)
- `src/conic_solver/patterns/common.py` → 读参与写出共用一套判定：
  - `read_focal_axis` 合并方程给出的轴与 `focal_axis` 的提示，`parabola_opening` 增加 `axis` 参数和“准线上的点”；
  - `equation_nonzero`：分母按方程含义非零，只作判定依据（D2 做法 A）；
  - `read_kind`：Curve／ConicSection 只按方程判型；`conic_kind`／`curves` 让读参后的 Curve 按 frame 的类型参与 TP；
  - `_coordinate_axis`：坐标 y = 0 就判定点在 x 轴上；
  - `standard_centre`：两焦点坐标可含形状量；
  - `sign_of`／`holds` 增加可选参数 `nonzero`。
- `patterns/tp_standard.py` → 3–6 读参与 `classify` 用 `read_focal_axis`，7–10 读参合并 sgn(k) 与开口提示；证据矛盾或判定不了为 undetermined。`patterns/tp_chord.py` → TP 54 认出被并入焦点、顶点等已有角色的点的中点。`tp_triangle.py`、`tp_collinear.py`、`tp_tangent.py` → 类型判定改用 `curves`／`conic_kind`。闭包与 R₀ 不变。
- `tests/conic_solver/test_standard_reading.py`（新）→ 42 项；`test_replay_determinism.py` 加 6559、3466；`test_diagnose.py` 中 876 的预期改为 `underdetermined`。`data/answer_errata.json` → 补入 6556、2134（参考答案错误），共 25 条。`doc/api_reference.md`、`doc/project_structure.md` 同步。
- **效果／验证**：
  - 导出 `v3_c279c91-dirty` 答对 2256 题（基线 2103），首版覆盖 54.10%，精确率 99.51%，平均 3.46 步。
  - 新增 155 题：151 题用到本批改动（焦点轴提示 72、抛物线开口提示 47、分母非零 18、Curve 判型 9、写出 1、TP 54 4）；1769、3765、4198 为时间波动，5235 为勘误生效。
  - 丢失 2 题（1384、6785），单进程重跑都答对，属于时间波动。新错 3 题：6556、2134 已勘误；2305 为记号约定的例外（D9）。
  - D9 曾按要求试做法 C（目标问 a、b 时记“标准式中 a、b 取正”）。回放发现 251、6233 的参考答案保留两个符号，加假设后由对变错：目标直接问 a、b 的 41 题中 5 题保留两个符号、约 7 题取正，找不到区分的规则。因此改回做法 A。
  - 第一次导出中，共焦点题的写出模式提前一步，24 条基线轨迹多出“标准位置”假设。修正 `standard_centre` 后重新导出；带假设的答对轨迹 139 → 143，新增的 4 条都是新增题。
  - 1888 条基线轨迹回放：1885 条状态完全一致；458、6883 以 `classify` 开头，按 D7 失败，新导出中各短一步。400 题抽样 399／400（6785 为时间波动），耗时持平。
  - `python3 -m pytest tests/conic_solver -q` 310 项通过。
- **下一步／限制**：
  - K-axis 实际 137（外推 210）、K-type 9（外推 27）。
  - 61／72 的 5 道样本题实为 R-oneof，留给 R₀ 集合成员批；62／68 的向量式需改 R₀。
  - 闭包的 `shape_symbols`、`link_focal_distance` 按声明类型判断（D6）。
  - 下一批建议：闭包批（10 的 F3）。
