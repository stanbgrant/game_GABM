---
title: "Economic forecasting with an agent-based model"
authors: "Sebastian Poledna, Michael G. Miess, Cars Hommes, Katrin Rabitsch"
year: 2023
journal: "European Economic Review"
doi: "10.1016/j.euroecorev.2022.104306"
zotero_key: "Poledna2023ABMForecasting"
tags:
  - status/待读
  - method/ABM实证
  - topic/ABM与DSGE之争
  - topic/预测对照
  - reading/导读
created: "2026-12-02"
---

# 用 ABM 做经济预测（首个击败 VAR/DSGE 的 ABM）

## 元数据
- **作者**：Sebastian Poledna（IIASA）、Michael Miess、Cars Hommes（UvA，行为宏观大家）、Katrin Rabitsch
- **年份**：2023
- **期刊**：European Economic Review 151: 104306
- **链接**：https://doi.org/10.1016/j.euroecorev.2022.104306
- **代码**：https://github.com/iiasa/abm（MATLAB，含校准脚本）；Julia 复刻版 BeforeIT.jl（GitHub: ViennaInstitute）

---

## 一、论文定位

**ABM 经验表现的里程碑**：第一个在样本外宏观预测上与 VAR、DSGE 基准打平甚至更好的 ABM。用奥地利国民账户、投入产出表、人口普查等真实数据，把 2010Q1–2019Q4 分成 40 个参考季度滚动预测，主体规模达百万级，并按 ESA 2010 覆盖所有经济部门。并用模型预测了新冠封锁的中期宏观影响。

## 二、方法要点（精读时核对）

1. **数据驱动的初始化与校准**：主体级资产负债表直接来自官方统计，不是拍脑袋参数；
2. **滚动样本外评估**：和 VAR/DSGE 在同一评估协议下比 RMSE——这是它被认真对待的关键；
3. **部门级拆解**：ABM 的细粒度结构能给出行业层面预测，DSGE 给不了。

## 三、对本项目的启示

- **对照协议的范本**：我们的 ABM vs DSGE 比较也应该"同一评估协议下比同一件事"——政策冲击后的转型路径、福利损失、达到清洁稳态的时间，而不是各说各话；
- **回应"ABM 不能经验化"**：有了这篇 + Delli Gatti & Grazzini (2020)，审稿人再说 ABM 不经验，直接引这两篇；
- **工程参照**：BeforeIT.jl 证明这类模型可以被高效复现——如果未来要做大规模 tech-washing ABM 的性能优化可参考。

---

## 相关资源

- ABM 贝叶斯估计配套：[[DelliGatti2020-JEBO-ABM的贝叶斯估计与预测]]
- 方法论背景：[[Fagiolo2012-OFCE-DSGE与ABM中的宏观经济政策]]
