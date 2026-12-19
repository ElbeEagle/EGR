# Conic-Solver 论文图 v3（矢量版）

TikZ 源文件，编译为矢量 PDF；PNG 仅供预览。运行 `sh build.sh` 重新生成全部图。宽约 186–188 mm，按通栏原尺寸使用时最小正文字号 7.2 pt（上下标更小）。

| 文件 | 位置 | 回答的问题 |
| --- | --- | --- |
| `fig1_solving_principle` | §3.3 | 整个求解过程如何推进，求解器需要满足什么 |
| `fig2_overview` | §4.1 | 其中一步由哪些模块完成，模块之间如何配合 |
| `fig3_pattern_predictor` | §4.4 | 预测器的输入、判断过程和输出：如何选出下一步的模式 |
| `conicfig.tex` | — | 三张图共用的字体、线型和图形符号 |

统一符号：圆圈为几何，方块为代数，双向箭头为同一对象上的绑定（Fig. 1 已改为双线箭头，Fig. 2 在下次修改时统一），黑色方块为本步新增条件，粗箭头为主流程。

## Caption 草稿

**Fig. 1.** Dual-track solving principle for conic-section problems. A problem representation evolves from $R_0$ to an answer-ready $R_T$ through transformation patterns $P_0, P_1, \ldots$. Each pattern either advances within the geometric or algebraic track (G2G, A2A) or crosses the two tracks (A2G, G2A), while every algebraic expression stays bound to its geometric object. Dashed arrows indicate alternative transformations at the same step. The four steps shown are an illustrative sequence.

**Fig. 2.** Overview of Conic-Solver, shown as one solving step. The problem representation model binds geometric objects and algebraic expressions along two tracks. The pattern predictor abstracts the current representation into descriptors and combines direction conditions with neural ranking to propose top-$k$ patterns. The pattern applicator binds, verifies, and executes a candidate from the transformation-pattern pool and writes the new condition back. The step repeats until the representation is answer-ready. The example shows a new algebraic condition; a step may also add a geometric one.

**Fig. 3.** Pattern predictor of Conic-Solver. The current representation and the solving goal are abstracted into binary descriptors. Four direction conditions compare what is known with what is missing on the two tracks and assign a weight to each transformation direction. In parallel, a neural network scores the 80 patterns. Soft fusion combines both, so a pattern in a less favored direction is ranked lower but not removed. The top-$k$ patterns are passed to the pattern applicator, and the direction and pattern of each verified step are recorded in the derivation. Bar lengths are schematic.

## 状态

- 方向条件与软融合是已确定的设计，尚未实现；投稿前需完成实现与消融实验。
- `paper_draft_v12.tex` 尚未引用这三张图；Fig. 4 待按新表示结构重画。
- `fig3_when_how` 是上一版 Fig. 3（以双曲线例题展示方向变化），已被 `fig3_pattern_predictor` 取代，仅作备查。
- Fig. 3 的条形长度为示意值，按 $\lambda=0.5$ 自洽计算，不是实验结果。
