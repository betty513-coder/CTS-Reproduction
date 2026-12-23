# CTS-Reproduction

在固定时钟树上复现时钟缓冲器尺寸调整实验。主方法 S 在排名首位的候选首次违反时序或电气约束时停止。实验覆盖 Nangate45 典型角的 8 个设计、12,140 个时钟引脚和 10 种配置。逐设计复用相同物理结果后，共 29 个物理实现。

[主表](cts27/iseda2027-compare/policies.csv) · [80 组逐电路记录](cts27/iseda2027-compare/per_design.csv) · [中文速览](cts27/external/brief.pdf) · [最新 6 页论文](cts27/iseda2027-compare/manuscript.pdf) · [实验细节](cts27/iseda2027-compare/README.md)

## 摘要中的对照基线

| 对照 | 对比结果 | 核查位置 |
|---|---|---|
| B · OpenROAD TritonCTS 初始树 | S 的布线后上升沿偏斜平均降低 8.63%，缓冲器数量不变 | [逐设计报告](cts27/iseda2027-compare/per_design.csv) |
| R · 仅优化时钟指标 | 复核后均保留 15 次替换，重布线由 7 次降至 4 次，减少 42.86% | [论文表 III](cts27/iseda2027-compare/summary.tex) |
| D · DiffCCD 尺寸选择的固定布局适配 | 最终降幅相同，候选检查由 62 次降至 18 次，减少 70.97%。重布线由 5 次降至 4 次，减少 20% | [D 的测量](cts27/dsize/summary.csv) 和 [S 的测量](cts27/external/summary.csv) |

[当前英文摘要与正文](cts27/iseda2027-compare/manuscript.tex) · [同分选择和电容容差的影响](cts27/iseda2027-compare/comparison.tex)

## 先复算，再决定是否重新布线

在仓库根目录运行。命令会校验文件散列并使用独立副本，输出目录显示在终端。请以普通 Linux 用户运行，保留 Python 断言。离线复算不需要 EDA 软件或联网。

~~~bash
bash reproduce.sh verify
~~~

需要 Bash 4+、Python 3.10、Tcl 8.6 和 GNU coreutils。脚本在副本中删除最终汇总表，从原始文本报告重算三轮实验，并逐字节核对新增对照和论文 CSV。收到 Git 分支包时可先运行以下命令。

~~~bash
git clone --branch reproduce/cts-iseda2027 CTS-Reproduction.bundle CTS-Reproduction
cd CTS-Reproduction
bash reproduce.sh verify
~~~

## 可选的复现级别

| 命令 | 实际工作 | 额外环境 |
|---|---|---|
| `bash reproduce.sh paper` | 复算并生成图表和 6 页论文，核对提取后的正文 | ReportLab、Liberation Serif / Sans、Droid Sans Fallback、Tectonic 0.15.0 或 pdfLaTeX、Poppler |
| `bash reproduce.sh smoke /path/to/OpenROAD-flow-scripts` | 从已映射 GCD 和需要重新综合的 Divider 分别验证停止和提交路径，核对布线后引脚及修改记录 | 下述物理环境 |
| `bash reproduce.sh full /path/to/OpenROAD-flow-scripts` | 在全新工作目录跑完整物理实验、附加对照及核验。最后比较 80 项主表 | 物理环境及 NumPy，参考版本 2.2.6 |

图表使用的 Python 可通过环境变量 `FIGURE_PYTHON` 指定。参考环境用 `FIGURE_PYTHON=/usr/bin/python3 bash reproduce.sh paper`。首次运行 TeX 可能需要下载宏包。不同字体或排版工具版本会影响文本换行，经验证的参考版本为 Tectonic 0.15.0。输出 PDF 在命令打印目录下的 `cts27/iseda2027-compare/manuscript.pdf`。

### 物理环境

- Linux、Bash、Python 3、Tcl、GNU time（/usr/bin/time）、tar、awk、gzip。请准备可写的 ORFS 工作目录。脚本按相对路径查找 flow，启动时校验 10 个工艺和布线配置文件。
- 参考工具为 OpenROAD 26Q4-2853-g93e80ffb10、Yosys 0.68+post a5af9d690，支持 read_slang 和 ABC。通常将两个命令放进 PATH 即可。原实验机器也支持已有的本地运行环境。完整重跑需要数小时，建议预留至少 5 GB 空间。工具版本、线程和平台文件差异可能导致校验不一致，失败的输出仍保留在新工作目录。
- 工艺文件和工具二进制不打包，ORFS 固定在以下提交。克隆工艺目录不会自动安装 OpenROAD 或 Yosys。

~~~bash
git clone --no-recurse-submodules https://github.com/The-OpenROAD-Project/OpenROAD-flow-scripts.git
git -C OpenROAD-flow-scripts checkout --detach 685b3e2b28efc17ab5752c5484a5850e0e43b775
bash reproduce.sh smoke "$PWD/OpenROAD-flow-scripts"
~~~

## 代码与结论

| 路径 | 用途 |
|---|---|
| [cts27/inputs](cts27/inputs) 和 [place.tcl](cts27/place.tcl) | 网表、RTL、布局和 CTS |
| [guard.tcl](cts27/v2/guard.tcl) 和 [limits.tcl](cts27/v2/limits.tcl) | S、G 与时序及逐引脚限制 |
| [route.tcl](cts27/route.tcl) 和 [measure.tcl](cts27/measure.tcl) | 布线、OpenRCX 和 OpenSTA |
| [external](cts27/external/README.md) | W 裕量排序、A 通用爬山、并列和电容容差分析 |
| [dsize](cts27/dsize/README.md) | D 固定位置下的 DiffCCD 尺寸选择适配 |
| [runs](cts27/runs) 和 [recheck.py](cts27/iseda2027-compare/recheck.py) | 文本证据和最终判决 |

S 相对 OpenROAD 原树平均降低 8.63% 的提取后上升沿偏斜，按各电路的百分比等权平均。未修改和回退计零。S 与 D 保留相同的降幅，S 需重布线 4 个设计，D 为 5 个，候选检查分别为 18 和 62。重布线次数按策略单独计，不能折算为运行时间加速。W 和 D 都是受限适配。实验未覆盖多角、不同布局和独立测试集。早期报告位于 cts27 和 v2，主结论请以 iseda2027-compare 为准。

本分支用于合作者复核，包含未投稿稿件、第三方基准和参考实现。保留原文件版权信息与 [AIMA MIT 许可](cts27/external/aima/LICENSE)。更多来源见[输入说明](cts27/README.md)。请在公开分发前检查授权和匿名审稿要求。未收录商业库、账号凭据、ODB、SPEF 或作者下载的参考文献全文。
