# DSGE 对照项目说明

> 创建日期：2026-12-02
> 本文件夹（`D:\aa复杂系统\mihoyo\DSGE`）是 **tech-washing 论文的 DSGE 对照实验**工作区。
> 目标：把 `D:\AAresearch\ABM\llle` 里基于 Ille & Sanchez Carrera (2025) 的漂绿/tech-washing **ABM 论文**，用 **DSGE 方法重做一遍**，做同参数、同政策情景下的方法间对照（ABM vs DSGE），回答"异质主体 + 有限理性 + 网络结构到底改变了什么"。

---

## 一、项目定位

tech-washing ABM 的核心机制：异质企业在"真绿色投入 vs 象征性漂绿"之间选择，受补贴/监管政策与同行网络影响，宏观上涌现出不同的绿色转型路径。DSGE 对照版要做的事：

1. 把同一经济环境**重铸为代表性主体（或少量类型）的优化问题**：家庭效用最大化、企业在绿色资本与"漂绿支出"之间配置、政府补贴/税收政策；
2. 引入**信息不对称**的处理（漂绿在 DSGE 里通常只能以"信号博弈/期望失真"的简化形式进入，这本身就是对照的核心发现点）；
3. 在**同一组政策冲击**（绿色补贴、披露监管强度、碳税）下，对比 ABM 与 DSGE 的稳态、转型动态与福利结论；
4. 输出一篇"方法对照"工作论文：差异归因于异质性、网络、有限理性还是非线性阈值。

## 二、文件夹结构

| 路径 | 内容 |
|---|---|
| `README.md` | 本文件 |
| `论文笔记/` | **Obsidian 笔记仓库**（直接用 Obsidian 打开该文件夹作为 vault），每篇论文一篇笔记 + `DSGE精读指南.md` 总览 |
| `docs/DSGE文献_zotero导入.ris` | 文献条目（26 篇），**拖入 Zotero 即可导入**，格式与 `mihoyo/docs/LLM-Agent文献_zotero导入.ris` 一致 |
| `model/`（待建） | DSGE 模型代码：Dynare `.mod` 文件（或 Python 版：gEconpy / sequence-jacobian） |
| `notebooks/`（待建） | 对照实验与作图 |

## 三、两条工具链（备选）

| 方案 | 栈 | 适合 |
|---|---|---|
| A. Dynare | MATLAB/Octave + Dynare | 主流、RANK/E-DSGE 开箱即用、和文献结果可复现对照 |
| B. Python | gEconpy（DSGE 求解）或 sequence-jacobian（HANK） | 和现有 ABM 代码同栈，画图/对接数据方便 |

建议先 A 后 B：先用 Dynare 把 Annicchiarico & Di Dio (2015) 的 E-DSGE 基准跑通，再把 tech-washing 模块加进去。

## 四、当前文献地图（按用途分四组）

1. **方法论对照组**（ABM vs DSGE 之争，写对照论文的合法性来源）：Farmer & Foley 2009；Fagiolo & Roventini 2012；Dosi & Roventini 2019；Haldane & Turrell 2018；Poledna et al. 2023；Delli Gatti & Grazzini 2020。
2. **DSGE 技术组**（建模与估计基本功）：Smets & Wouters 2007；Christiano, Eichenbaum & Evans 2005；An & Schorfheide 2007；Kaplan, Moll & Violante 2018（HANK，异质性的 DSGE 内解法）。
3. **环境 DSGE 组**（绿色政策建模的现成零件）：Annicchiarico & Di Dio 2015；Heutel 2012；Golosov et al. 2014；Diluiso et al. 2021；Ferrari & Nispi Landi 2024；Fischer & Springborn 2011；Annicchiarico et al. 2021 综述。
4. **漂绿形式化组**（tech-washing 机制的博弈论/实证锚点）：Xu, Li & Liu 2025（跨期信号博弈）；Marquis, Toffel & Zhou 2016（选择性披露实证）；绿色 ABM 对照素材 Lamperti et al. 2019/2020。

详细阅读顺序与每篇怎么读，见 `论文笔记/DSGE精读指南.md`。

## 五、状态

- [x] 文献检索与引文核实（2026-12-02，26 篇）
- [x] Zotero 导入文件 `docs/DSGE文献_zotero导入.ris`
- [x] Obsidian 笔记仓库 `论文笔记/`（16 篇导读 + 精读指南）
- [ ] Zotero 导入后同步 PDF；导读笔记升级为精读笔记
- [ ] Dynare 环境搭建；E-DSGE 基准复现
- [ ] tech-washing DSGE 版建模与对照实验
