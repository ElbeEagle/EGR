# Conic-Solver 论文图 v3（矢量版）

TikZ 源文件，编译为矢量 PDF；PNG 仅供预览。运行 `sh build.sh` 重新生成全部图。Fig. 1、3、4 宽约 188 mm；Fig. 2 宽约 202 mm，排入通栏时约缩至 93%，正文字号约 7.4 pt。

| 文件 | 位置 | 回答的问题 |
| --- | --- | --- |
| `fig1_solving_principle` | §3.3 | 整个求解过程如何推进，求解器需要满足什么 |
| `fig1_solving_principle_alt` | 备用 | 同 Fig. 1，另画出同一步的备选转换 |
| `fig2_overview` | §4.1 | 其中一步由哪些模块完成，模块之间如何配合 |
| `fig3_pattern_predictor` | §4.4 | 预测器的输入、判断过程和输出：如何选出下一步的模式 |
| `fig4_execution_trace` | §5.2 | Conic10K ID 410（抛物线焦半径）如何经过两步求解 |
| `conicfig.tex` | — | 四张图共用的字体、线型和图形符号 |

统一符号：圆圈为几何条件，方块为代数条件，双线双箭头为几何–代数对应（correspondence），黑色为本步新增条件，连续的 0/1 格子为描述子向量，灰色虚线长条为两条推理轨；小圆角矩形为问题表示，大圆角框为转换模式，粗箭头为主流程。

Caption 以 `paper_draft_v13.tex` 为准。

## 状态

- 方向估计器与软融合是已确定的设计，尚未实现；投稿前需完成实现与消融实验。
- `paper_draft_v13.tex` 已引用四张图，路径为 `Figures/<文件名>.pdf`；编译前需把 PDF 放入论文工程的 `Figures/` 目录。
- `fig3_when_how` 是上一版 Fig. 3（以双曲线例题展示方向变化），已被 `fig3_pattern_predictor` 取代，仅作备查。
- Fig. 3 的条形长度为示意值，按 $\lambda=0.5$ 自洽计算，不是实验结果。
