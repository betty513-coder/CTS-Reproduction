# 从全局布线反馈到局部时钟树修正

2026 年 12 月 22 日，ISEDA 2027 方向一实验与匿名英文稿。先打开 [中文交互报告](report.html)，可切换对照组、逐电路查看物理和时序指标。论文在 [paper/manuscript.pdf](paper/manuscript.pdf)，主表在 [tables/comparison.csv](tables/comparison.csv)。

## 结论和边界

8 个设计共有 12,140 个寄存器时钟引脚和 2,064 个时钟缓冲器。以提取寄生参数后的最大与最小上升沿时钟到达时间之差为主指标。每个设计单独求降低百分比，再对 8 个设计等权平均。下表偏斜列为各设计绝对偏斜的算术平均值，两种平均的分母不同。

| 组 | 实现目录 | 估计方法和可改位置 | 平均偏斜（ps） | 相对 B 的平均降幅 |
|---|---|---|---:|---:|
| B | ref | OpenROAD CTS 原树 | 20.05 | — |
| L | leafopt | 全局布线，限叶级 | 19.59 | 8.18% |
| P | placeopt | 布局估计，路径上除根外的各级 | 16.04 | 20.12% |
| R | routeopt | 全局布线，路径上除根外的各级 | 15.93 | 20.41% |

R 在 7 个设计上改善，FIFO 无改动。R 对 P 直接逐电路比较的平均降幅为 −0.15%。两组相对 B 的均值相减得到 0.29 个百分点。两种算法的分母不同，目前无法证明全局布线指导比布局估计稳定有效。更明确的发现是上层缓冲器有优化价值。R 的 38 次替换中 24 次位于叶级以上，4 次使用普通 BUF，未增加缓冲器。Dynamic Node 仅修改 5 个内部缓冲器就将偏斜从 29.77 ps 降到 23.22 ps。GCD 虽然相对降幅达 51.65%，绝对改善只有约 0.78 ps，去掉 GCD 后其余七个设计平均降低 15.95%。

32 组配置对应 24 份不同的物理实现，每个设计内相同编辑清单共享布线与提取结果。所有最终详细布线器违规标记均为零。基线有 4 个设计未满足建立时间，R 的保持裕量均非负。Ibex 最差建立裕量恶化 28.60 ps，最大电容违规数从 51 增至 57。Salsa20 的相应计数从 21 增至 23。GCD 建立总负裕量恶化 3.18 ps。若事后将负裕量、总负裕量、布线标记、转换时间或电容违规计数恶化的设计回退到 B，三个设计被回退，8 个设计平均收益为 8.63%。这一计算需要 B 和 R 两份最终结果，未计入在线搜索。它按违规数量筛选，无法替代逐路径、逐引脚签核。

实验限于单时钟、单布局、Nangate45 typical、无硬宏。R 中 5 个设计的无向量功耗活动传播未收敛，保留读数供排查，不能据此宣称节能。没有评估多工艺角、布局随机种子、商业签核或与其他独立 CTS 引擎的差距。研究贡献和新颖性仍需同行评估。

## 方法与数据

- [place.tcl](place.tcl) 统一生成 35% 核心利用率、0.50 放置密度的方形布局，完成 CTS、合法化和保持修复。每个电路共享同一份 cts.odb 和 cts.sdc。时钟周期为 GCD 0.5 ns，FIFO、Divider、Salsa20 4 ns，其余 2 ns。I/O 延迟为周期的 20%。信号可用 metal2–10，时钟可用 metal4–10。
- [search.tcl](search.tcl) 在固定时钟线寄生参数下，从最早和最晚时钟引脚回溯。逐一试换 CLKBUF_X3 为 CLKBUF_X2、CLKBUF_X1、BUF_X2 或 BUF_X1，每次全树重新测量，恢复后校验。目标为上升沿偏斜加 0.2 倍下降沿偏斜与 0.1 倍最大上升沿延迟。上升沿偏斜必须严格下降，下降沿偏斜和最大上升沿延迟分别至多比初始值增加 1 和 0.5 ps，目标至少改善 0.05 ps。每轮提交一处，最多 12 处，已修改的单元锁定。固定拓扑、引脚归属和单元原点。没有训练独立绕行预测器或重构子树。
- [route.tcl](route.tcl) 重新执行全局和详细布线、OpenRCX 提取。[measure.tcl](measure.tcl) 通过 OpenSTA 评测。最终 SPEF 没有参与搜索。[verify.tcl](verify.tcl) 另在 B 的详细布线上回放各编辑清单，用于分析布线变化影响。
- [all_stages.csv](tables/all_stages.csv) 收录 72 行。每个设计 B 有 CTS、GRT、DRT 三阶段，P、L、R 各有 GRT、DRT 两阶段。source 指向实际结果目录，reuse 文件记录复用关系。时间默认用 ps，包括 TNS。线长用 μm，功耗用 mW，运行时间用秒。setup_pair_signed 是 OpenSTA 报告的带符号时序路径对偏斜，与全体时钟引脚的极差分列。
- [motivation.csv](tables/motivation.csv) 和 [sinks.csv](tables/sinks.csv) 给出三个阶段的偏斜与去均值到达误差。[branches.csv](tables/branches.csv) 覆盖 2,056 个有父节点的缓冲器。RMST 使用驱动与所有负载的引脚坐标，含虚拟负载。实际线长减 RMST 是有符号残差，允许出现负值。叶级相关系数见 [branch_summary.csv](tables/branch_summary.csv)。
- [paired.csv](tables/paired.csv) 汇总 B、P、R 及变化量。[search.csv](tables/search.csv) 汇总 P、R 试探与编辑。[replay.csv](tables/replay.csv) 是四组固定基线布线回放。[cost.csv](tables/cost.csv) 记录 P、R 重新生成估计并搜索的 CPU 时间和修改清单摘要。R 的中位数为 4.59 秒，不含初始 CTS、最终重新布线和提取。重复导出和搜索得到的 16 份编辑清单均与原清单一致。
- runs/电路名/组名/ 保存原始记录。search.tsv 和 edit.tcl 是搜索轨迹和提交指令，drt.tsv、drt.tree、drt.log 和 drt.max_capacitance 等是测量依据。S38584 的 joint、global、place 目录是独立批量试改的早期诊断，仅用于论文中的失败案例。其他试验草稿不参与主结果。

## 离线核验

在解压后的 cts27 目录执行。只需 Python 3 标准库和 Bash，保留 Python 断言。归档含原始文本记录，省略体积大的物理数据库和寄生文件，原工作区保留这些文件。

~~~bash
sha256sum -c checksums.sha256 --quiet
bash check_results.sh
~~~

脚本会从原始记录重建表格、检查物理一致性并生成中文报告。实验包附有本地基准和来源注释，仅作本次研究复现，公开再分发前需分别核对第三方许可。论文匿名源码包单独提供。

## 从输入完整重跑

将 cts27 置于 OpenROAD-flow-scripts 根目录，与 flow 同级。使用本机已有的 ~/OpenROAD-runtime/run 或在 PATH 中准备 OpenROAD 26Q4-2853-g93e80ffb10、Yosys 0.68+post a5af9d690（需 read_slang 和 ABC），另需 Linux、Bash、GNU time、awk、gzip、Python 3。当前 ORFS 版本为 685b3e2b28efc17ab5752c5484a5850e0e43b775。平台文件的校验清单按相对路径记录。命令会创建同级新目录并打印其路径，不覆盖现有实验。

~~~bash
sha256sum -c platform.sha256 --quiet
bash fresh.sh
~~~

fresh.sh 复制输入与脚本到新目录，再调用 rerun.sh。布局用两个线程，布线与搜索用一个线程。工具版本、线程调度和输入变化可能改变结果。全流程会重新生成多份 ODB 和 SPEF，建议预留至少 3 GB。新目录中的表格和报告用于核验本研究，若改设计或参数，需重新检查报告和论文中的固定文字与数值。

- GCD、AES、Dynamic Node、Ibex 取自本机 OpenROAD-26Q1.tar.gz 下 src/gpl/test/design/nangate45 的已映射 Verilog 文件。没有沿用原 DEF 和 SDC。
- ISCAS’89 的 s38584.v、Secworks 的 salsa20.v、PULP common_cells 的 fifo_v3 和 Snitch 的 snitch_serial_divider 来自本机已有基准副本。后两者配套文件见 inputs/sv。四个设计以 synth.sh 和 extra.sh 重新综合，未定义值使用 setundef -zero 处理。实验只检验物理设计，未对 RTL 做形式等价证明。
- NangateOpenCellLibrary_typical.lib、LEF、RC 和布线脚本取自 ORFS 的 flow/platforms/nangate45。GCD 单独使用 flow/designs/nangate45/gcd 的电源网格。

## 论文编辑

[匿名英文稿](paper/manuscript.pdf) 共 5 页。[IEEEtran 源文件](paper/manuscript.tex) 配套 figure1.pdf 至 figure3.pdf。当前 PDF 由 paper/build.py 以 ReportLab 和 Liberation Serif 绘制，可在本机用 /usr/bin/python3 paper/build.py 重新生成。图表读取本次结果，正文按本次实验撰写。重新生成会覆盖手工修改的稿件。环境中没有 TeX 编译器，未验证 IEEEtran 编译后的分页和会务模板。安装 IEEEtran、booktabs、microtype 等 LaTeX 包后，在 paper 下运行两次 pdflatex -halt-on-error manuscript.tex 即可检查。正式提交前需核对[会议要求](https://www.eda2.com/iseda/sub.html)、匿名信息、引用和版面。本次没有提交论文。
