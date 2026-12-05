# DSGE 对照项目精读指南

> 创建：2026-12-02
> 用途：tech-washing ABM 论文的 DSGE 方法对照。每篇论文的笔记就在本目录同名条目下，Obsidian 打开 `DSGE/论文笔记/` 即可作为独立 vault 使用。
> 文献条目：`DSGE/docs/DSGE文献_zotero导入.ris`，拖入 Zotero 即导入（26 篇；本指南 16 篇有笔记，其余 10 篇为延伸条目）。
> 原则：**先读方法论对比（知道仗怎么打），再读 DSGE 技术（学会对方武器），再读环境 DSGE（拿现成零件），最后读漂绿形式化（我们的增量所在）。**

---

## 阅读路线总览

```
① 方法论对比（为什么做对照）
   Farmer & Foley → Fagiolo & Roventini → Dosi & Roventini → Haldane & Turrell
        │
② DSGE 技术（怎么造对方的模型）
   Smets & Wouters → Christiano et al. → An & Schorfheide →（异质性升级）Kaplan et al. HANK
        │
③ 环境 DSGE（拿现成零件）
   Annicchiarico & Di Dio → Heutel →（福利基准）Golosov →（金融维度）Diluiso / Ferrari & Nispi Landi
        │
④ 漂绿形式化（我们的增量）
   Xu, Li & Liu（信号博弈）+ Marquis et al.（实证校准，RIS 条目）
        │
⑤ 对照设计落笔：同参数、同冲击、同评估协议
   参照 Poledna et al.（预测对照协议）+ Delli Gatti & Grazzini（ABM 估计）
```

---

## ① 方法论对比组（写 introduction 与 related work 用）

| 论文 | 笔记 | 只读这些 | 用途 |
|---|---|---|---|
| Farmer & Foley 2009, Nature | [[Farmer2009-Nature-经济需要基于主体的建模]] | 全文（2 页评论） | 开场引用：为什么要做方法对照 |
| Fagiolo & Roventini 2012, OFCE | [[Fagiolo2012-OFCE-DSGE与ABM中的宏观经济政策]] | 对比框架五维度（微观基础/预期/动态/验证/政策） | **对照实验的设计骨架** |
| Dosi & Roventini 2019, J Evol Econ | [[Dosi2019-JEvoEcon-更多即不同且复杂：ABM宏观的理据]] | §2-3 加总批判与复杂性论证 | 理论背书：异质性不是近似是本质 |
| Haldane & Turrell 2018, OREP | [[Haldane2018-OREP-宏观经济学的跨学科模型]] | §2 模型史 + §5 模型组合主张 | 政策含义一节的话术（模型组合） |

**配套反方（RIS 已收，暂无笔记）**：Blanchard (2016) PIIE、Galí (2018) JEP——写论文必须呈现，不然审稿人替对方打。

**对照设计实证组**：

| 论文 | 笔记 | 用途 |
|---|---|---|
| Poledna et al. 2023, EER | [[Poledna2023-EER-用ABM做经济预测]] | "同一评估协议"的对照程序范本 |
| Delli Gatti & Grazzini 2020, JEBO | [[DelliGatti2020-JEBO-ABM的贝叶斯估计与预测]] | ABM 参数估计 SOP，回应"ABM 不经验" |

## ② DSGE 技术组（建模与估计基本功）

| 论文 | 笔记 | 只读这些 | 用途 |
|---|---|---|---|
| Smets & Wouters 2007, AER | [[Smets2007-AER-美国商业周期的冲击与摩擦：贝叶斯DSGE方法]] | 模型方程清单 + 先验表；Dynare 官方案例文件 | **经济体骨架底稿** |
| Christiano, Eichenbaum & Evans 2005, JPE | [[Christiano2005-JPE-名义刚性与货币政策冲击的动态效应]] | 三摩擦的相对贡献 + IRF 图式 | 政策传导形状基准 |
| An & Schorfheide 2007, Econometric Reviews | [[An2007-EconRev-DSGE模型的贝叶斯分析]] | §2-3 状态空间/似然/先验 | 估计流程 SOP（Dynare `estimation` 的说明书） |
| Kaplan, Moll & Violante 2018, AER | [[Kaplan2018-AER-HANK视角下的货币政策]] | 摘要 + §1 + HANK vs RANK 对比 | 对照谱系的"中间档"（TANK 版可用 Dynare 做） |

**起源与辩护方（RIS 已收）**：Kydland & Prescott (1982)、Galí (2018)。

## ③ 环境 DSGE 组（绿色政策建模的现成零件）

| 论文 | 笔记 | 只读这些 | 用途 |
|---|---|---|---|
| **Annicchiarico & Di Dio 2015, JEEM** | [[Annicchiarico2015-JEEM-新凯恩斯模型中的环境政策与宏观动态]] | 全文——这是**DSGE 底稿** | 排放进生产函数 + 政策规则的基准结构 |
| Heutel 2012, RED | [[Heutel2012-RED-环境政策应如何应对经济周期]] | 政策规则化思想 + 福利口径 | 监管强度规则的设计语言 |
| Golosov et al. 2014, Econometrica | [[Golosov2014-ECTA-一般均衡中的最优化石燃料税]] | 闭式碳税公式 | 福利损失的换算标尺 |
| Diluiso et al. 2021, JEEM | [[Diluiso2021-JEEM-气候行动与宏观金融稳定：央行的角色]] | 绿/棕双部门 + 政策可信度 | 双部门结构模板 |
| Ferrari & Nispi Landi 2024, Macro Dyn | [[Ferrari2024-MacroDyn-不惜一切拯救地球：央行与非常规绿色政策]] | 模型结构 + Dynare 代码（作者主页） | **代码底稿候选** |

**延伸（RIS 已收）**：Fischer & Springborn (2011)（税/配额/强度三工具对比，RBC 版）；Annicchiarico et al. (2021) NBER 综述（全领域索引）。

## ④ 漂绿形式化组（tech-washing 的 DSGE 化锚点）

| 论文 | 笔记 | 用途 |
|---|---|---|
| Xu, Li & Liu 2025, IJPE | [[Xu2025-IJPE-ESG信息披露中的漂绿：跨期信号博弈]] | **DSGE 版微观块的目标函数与信息结构来源**；非单调监管效应是共同故事 |
| Marquis, Toffel & Zhou 2016, Org Sci（RIS 条目） | —（精读后再补） | 监管概率、规范压力的校准来源 |

## ⑤ 绿色 ABM 对照素材（RIS 已收，确认 ABM 侧口径时用）

- Lamperti et al. (2020, TFSC)：ABM-IAM 的绿色转型政策实验设计；
- Lamperti et al. (2019, NCC)：气候金融不稳定的 ABM 证据；
- Dosi, Fagiolo & Roventini (2010, JEDC)：K+S 模型政策实验范本。

---

## 从文献到模型：tech-washing DSGE 化路线图

1. **骨架**：Dynare 跑通 Smets-Wouters 简化版（或 Ferrari & Nispi Landi 双部门版）；
2. **绿色化**：按 Annicchiarico & Di Dio (2015) 加排放/减排块；
3. **漂绿化（核心增量）**：厂商绿色投入分"真"与"秀"两种，监管以概率 q 抽查、查实处罚——信息结构按 Xu et al. (2025) 的信号博弈写进厂商期望收益；
4. **三级对照谱系**：RANK-DSGE → TANK/双类型 DSGE → 全 ABM（现有 tech-washing 模型），分解异质性、网络、有限理性各自的贡献；
5. **评估协议**：照 Poledna et al. (2023) 的规矩——同参数先验、同政策冲击、同评价指标（转型时间、累计排放、福利损失）。

---

## 状态清单（2026-12-02）

| 能力 | 状态 |
|---|---|
| 文献检索与引文核实 | ✅ 26 篇，RIS 可导入 |
| Obsidian 笔记仓库 | ✅ 16 篇导读 + 本指南 |
| Zotero 导入 | ⏳ 拖入 `docs/DSGE文献_zotero导入.ris` 即可 |
| Dynare 环境 | ❌ 待装（MATLAB 或 Octave + Dynare） |
| E-DSGE 基准复现 | ❌ 待做 |
| tech-washing DSGE 版 | ❌ 待做 |
