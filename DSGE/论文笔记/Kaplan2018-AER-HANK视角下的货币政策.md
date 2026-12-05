---
title: "Monetary Policy According to HANK"
authors: "Greg Kaplan, Benjamin Moll, Giovanni L. Violante"
year: 2018
journal: "American Economic Review"
doi: "10.1257/aer.20160042"
zotero_key: "Kaplan2018HANK"
tags:
  - status/待读
  - method/DSGE核心
  - method/HANK
  - topic/异质性
  - reading/导读
created: "2026-12-02"
---

# HANK 视角下的货币政策

## 元数据
- **作者**：Greg Kaplan（芝加哥大学）、Benjamin Moll（LSE）、Giovanni Violante（普林斯顿）
- **年份**：2018
- **期刊**：American Economic Review 108(3): 697-743
- **链接**：https://www.aeaweb.org/articles?id=10.1257/aer.20160042

> 本笔记为**导读笔记**，基于摘要与学界共识整理。

---

## 一、论文定位

**DSGE 阵营对"异质性"批评的内部回应**：把 Krusell-Smith 式的不完备市场异质家庭（连续时间，HJB + KF 方程）嵌入新凯恩斯框架，得到 HANK（Heterogeneous Agent New Keynesian）。核心发现：货币政策传导的主渠道从代表性主体模型里的跨期替代，变成**间接的一般均衡效应**（劳动需求扩张 → 手持现金式消费）——结论方向与 ABM 阵营的直觉一致，但路径完全不同。

## 二、方法要点（精读时核对）

1. 两类资产（流动性/非流动性）+ 不可保险的特殊收入冲击 → 现实的财富分布与高 MPC 群体；
2. 连续时间求解：HJB 方程描述个体最优，Kolmogorov Forward 方程描述分布演化；
3. HANK vs RANK 的 IRF 对比：财政反应函数成为货币政策效果的关键决定因素。

## 三、对本项目的启示

- **对照谱系里的"中间档"**：tech-washing 对照可以做成三级——RANK-DSGE（全代表性）→ HANK 式两类型 DSGE（有限异质性）→ 全 ABM（全异质+网络），把"异质性贡献"分解开，这比二元对照有更强的发表说服力；
- **话术**：HANK 证明主流宏观自己也承认代表性主体丢东西——引用它作为"对照必要性"的内部证据，比只引 ABM 阵营的批评更有力；
- **技术可行性**：两类型（TANK）版本可以用标准 Dynare 做，不用碰连续时间机器——本项目 DSGE 版大概率走这条路。

---

## 相关资源

- 代表性主体基准：[[Smets2007-AER-美国商业周期的冲击与摩擦：贝叶斯DSGE方法]]
- ABM 侧纲领：[[Dosi2019-JEvoEcon-更多即不同且复杂：ABM宏观的理据]]
