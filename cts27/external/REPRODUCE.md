# 对照实验复核

## 从已有报告重新计算

在 cts27 目录执行。脚本只读取已保存的工具输出，重新计算表格使用 Python 3 标准库。检查时保持 Python 断言启用。

~~~bash
sha256sum --quiet -c external/upstream.sha256
python3 external/compare.py
python3 external/sensitivity.py
python3 dsize/check.py
python3 iseda2027-compare/recheck.py
~~~

- compare.py 检查 W 的最优可行选择和 A 的最优邻居选择，逐一核对修改数、实例位置、接线、扇出、寄存器时钟引脚、复用依据、时序及电气报告。再把 S 和 G 与原稿数据逐项核对。
- sensitivity.py 重建 A 的全部最高分选择，验证两条路径已覆盖所有并列最优项。在每个电容容差点上重新判定同一批最终报告，脚本不重新选尺寸。A_uniform_mean 是分别选中两种并列项的概率均为一半时的均值。其余电路不受随机选择影响。matched_ties.csv 使用相同并列选择比较 S 与 A。A 与 G 的候选检查方式不同，穷举所有可行邻居会增加检查次数。
- recheck.py 独立重算 10 个配置的主表，与外部对照结果交叉核对。分母均为 8 个设计。原有 26 个物理实现保留，另做 3 个从 CTS 检查点到寄生提取的完整物理实现。附加的同分测试复用了查验过的相同替换清单。
- checks 计入每个通过时钟条件、再调用完整时序和电气判定的候选。排除初始化、提交一致性检查及最终复核。同样的检查次数在不同设计上可能耗时不同。
- routes 以已有 OpenROAD 原树为起点。某个策略提交非空替换清单，就计该策略一次重布线。实验可复用相同数据库，但对每种策略独立计费。不可由此推导运行时间加速比。
- 提取后的回退条件与原稿一致。要求上升沿时钟到达范围严格缩小，下降沿范围增量不超过 1 ps，最大上升沿到达时间增量不超过 0.5 ps。建立和保持的最差裕量、总负裕量不低于基线与零的较小者。禁止增加布线违规、出现新违规引脚，已有转换时间与电容违规加重容差分别为 0.00001 ns、0.00001 fF。电容敏感性只修改最后一项。

## 重新运行搜索和布线

请在单独副本上运行，避免影响已保存的实测结果。先按上级目录及 v2/README.md 的说明准备原有电路、库、CTS 检查点、基线和相关对照组。小型复现包仅提供报告复核，未打包 ODB 和 SPEF。运行 AIMA 另需 NumPy。参考实现取自 [AIMA Python](https://github.com/aimacode/aima-python/tree/f2b817e70b5f52dbb1cdc35cf5aff209779ead77)，原始模块与 MIT 许可保存在 aima 目录。

在全新扩展实验目录中运行以下脚本。它们会使用 cts27/runs 下已有的基线与第一、二轮结果。若在复现包上重新运行物理实验，请先将每个设计已有的 slack、hill、hill_alt 和 stop_alt 报告目录移到副本外归档，避免复用旧输出。运行环境和原有搜索流程见 [第二轮说明](../v2/README.md)。

~~~bash
mapfile -t designs < tasklist
bash external/run.sh "${designs[@]}"
bash external/route.sh "${designs[@]}"
python3 external/hill.py
bash external/hill_route.sh "${designs[@]}"
python3 external/check_tie.py
python3 external/tie_control.py
python3 external/compare.py
python3 external/sensitivity.py
~~~

原论文启发的 W 对照范围及实验中追加的核查见 [protocol.md](protocol.md)。W 的关键实现在 slack.tcl。A 的 Python 接口是 hill.py，OpenROAD 可行邻域由 neighbors.tcl 生成。附加检查 tie_control.py 只对 v2/guard.tcl 的同分遍历次序及输出目录做调整。
