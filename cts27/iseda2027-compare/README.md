# ISEDA 2027 英文稿与实验复核

[查看论文](manuscript.pdf) · [LaTeX 正文](manuscript.tex) · [图表生成程序](render.py) · [实验复核程序](recheck.py)

本稿为 6 页匿名英文稿，尚未投稿。两个阶段的实验说明在 [第一轮](../README.md) 和 [第二轮](../v2/README.md)。本稿增加 W、A 与 [D](../dsize/README.md) 三项对照，沿用原稿 S 的搜索、约束和最终决定。详见[新增对照](../external/README.md)和[中文速览](../external/brief.pdf)。

## 论文阅读顺序

- 第 1 页图 1 对照四种搜索在回退前后的偏斜收益和重布线次数。一次重布线对应一个有修改的设计，不等于一次单元替换。
- 第 2 页图 2、图 3 和算法 1 说明为何考虑内部驱动器，以及搜索过程中何时停止。图 2 只作原理示意。
- 第 3 页表 I 与第 4 页图 4 列出输入规模和初始偏斜。图 4 对应 AES 同一批寄存器的实际位置，颜色表示提取后上升沿到达时间，叉号表示替换的驱动器。
- 第 4 页表 II 中的 † 表示详细布线后回退，长横线表示未发起重布线。表 III 同时列出尝试和保留的单元数，以及仅放宽电容容差后的结果。第 5 页图 5 展示 Salsa20 估计阶段各步累积改动的影响。
- 第 5 页表 IV 分开列出固定连线回放和重布线残差。图 6 对比 Salsa20 双点方案的 281 个负裕量端点。第 6 页表 V 列出搜索开销，CPU 时间不包含整个物理设计流程。
- 第 6 页表 VI 给出最终保留修改的设计在最大到达时间、下降沿偏斜、建立与保持裕量、电容违规数和时钟线长方面的变化。

## 数据来源与统计口径

B 是未经修改的时钟树。L 只改叶级，P 使用布局估计，R 只按时钟指标搜索，S 在最优候选首次未通过检查时停止，G 会尝试其他候选，H 在首轮所有符合时钟条件的候选都被拒时尝试双点补偿。W 使用文献启发的裕量排序，A 调用 AIMA Python 爬山搜索，D 在固定位置下适配 DiffCCD 的尺寸选择。

| 文件 | 内容 |
|---|---|
| [per_design.csv](per_design.csv) | 80 组设计与配置的偏斜、编辑数、判决及原因，对应 29 个不同物理实现 |
| [policies.csv](policies.csv) | 9 种非基线策略的汇总，含电容容差放宽至 0.01 fF 的结果 |
| [retained.csv](retained.csv) | S 实际保留修改的 4 个设计，变化量均为修改后减基线 |
| [delta.csv](../v2/tables/delta.csv) | 估计、回放和重布线后的时序差异及电气违规变化 |
| [stop_first.csv](../v2/tables/stop_first.csv) 和 [search.csv](../v2/tables/search.csv) | 每个设计的检查次数与 CPU 时间 |
| [AES 记录](../runs/aes_cipher_top/) 和 [Salsa20 记录](../runs/salsa20/prefix/) | 端点图和物理位置图的原始数据 |

所有平均降幅都对 8 个开发电路等权计算。保持原树或回退的电路计为零收益。已有原始布线时，S 和 R 最终保留相同的 15 次替换，平均降幅均为 8.63%。S 的重布线次数从 7 次降至 4 次，不能换算为总运行时间加速。单工艺角、单布局的结果仍需独立电路验证。

## 复核和编译

在解压后的 cts27 目录执行以下命令。报告复核依赖 Bash、Python 3、Tcl 与 sha256sum。重绘图表另需 ReportLab 和 Liberation Serif 字体。已随源码附上全部矢量图与表格，直接编译可跳过报告复核和图表重绘。

~~~bash
sha256sum -c v2/checksums.sha256 --quiet
sha256sum -c iseda2027-compare/manifest.sha256 --quiet
sha256sum -c external/upstream.sha256 --quiet
python3 external/compare.py
python3 external/sensitivity.py
python3 dsize/check.py
python3 iseda2027-compare/recheck.py
/usr/bin/python3 iseda2027-compare/render.py
bash iseda2027-compare/build.sh
~~~

本次使用 Tectonic 0.15.0 编译，亦附有 pdfLaTeX 构建分支。编译前验证校验和，因为重绘或重新编译会使 PDF 元数据随环境变化。复现包供本地使用，包含原始文本报告、实验脚本和输入，省略大型 ODB 和 SPEF。重新进行物理实验另需 OpenROAD、Yosys、ORFS 和 Nangate45，见 v2/README.md。复现包中的日志可能包含本地路径，请勿直接作为匿名审稿附件。
