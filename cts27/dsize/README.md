# ICCAD 2025 尺寸选择对照 D

[论文原文](https://www.cse.cuhk.edu.hk/~byu/papers/C291-ICCAD2025-DiffCCD.pdf) · [实验定义](protocol.md) · [逐电路](comparison.csv) · [逐轮](rounds.csv) · [汇总](summary.csv)

采用 Ji 等人 DiffCCD 的时序损失权重和 Gumbel-Softmax 尺寸参数化。位置和拓扑被冻结，驱动器单点更新，使用 OpenSTA 离散测量表，省略数据布局、可微 RC 近似、ADMM 和 GPU 实现。受限版 D 的数据只适用于上述设置。

| 策略 | 完整候选检查 | 送布线替换数 | 重布线设计数 | 回退 | 最终偏斜降幅 |
|---|---:|---:|---:|---:|---:|
| S 提前停止 | 18 | 15 | 4 | 0 | 8.63% |
| D 限定尺寸选择 | 62 | 18 | 5 | 1 | 8.63% |

18 个有可行替换的轮次中，15 轮建立时序损失相同，按原时钟分数决定。另 3 轮均在 Ibex，所选清单与 W 一致，回退原因是 15 个已有电容违规加重。主种子 2027 与附加种子 0–31 在逐轮回放中均与穷举同一可行邻域的最优项一致。它们共用相同的 STA 数据，不是独立物理样本。

D 的 8 份替换清单与已有同设计记录逐条相同，4 份复用 routeopt，1 份复用 slack，3 份为空。独立执行了候选搜索和固定连线时序回放。复用的详细布线和提取报告只计为原有物理实现，按每个非空清单为该策略计一次重布线工作量。不能据此推断全流程耗时降幅。

在 cts27 目录执行以下命令可用原始报告复核。所需 Python 3 标准库已足够。

~~~bash
python3 dsize/check.py
python3 iseda2027-compare/recheck.py
~~~

从头搜索需要原始 OpenROAD 环境及 ODB、SPEF 文件。准备好前几轮结果后，在独立副本中移出 runs 下各设计的旧 dsize 目录，执行以下命令。driver.py 进行逐轮交互，neighbors.tcl 使用 v2/common.tcl 和 v2/limits.tcl 计算可行集。仅当已有全部同序替换清单时复用布线，其他情况使用 route.tcl。

~~~bash
python3 dsize/driver.py
mapfile -t designs < tasklist
bash dsize/route.sh "${designs[@]}"
python3 dsize/check.py
~~~
