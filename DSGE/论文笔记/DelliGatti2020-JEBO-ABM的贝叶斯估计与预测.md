---
title: "Rising to the challenge: Bayesian estimation and forecasting techniques for macroeconomic agent based models"
authors: "Domenico Delli Gatti, Jakob Grazzini"
year: 2020
journal: "Journal of Economic Behavior & Organization"
zotero_key: "DelliGatti2020BayesianABM"
tags:
  - status/待读
  - method/ABM实证
  - method/贝叶斯估计
  - topic/ABM与DSGE之争
  - reading/导读
created: "2026-12-02"
---

# ABM 的贝叶斯估计与预测：迎接挑战

## 元数据
- **作者**：Domenico Delli Gatti（米兰天主教大学，金融脆弱性 ABM 一脉）、Jakob Grazzini
- **年份**：2020
- **期刊**：Journal of Economic Behavior & Organization 178: 875-902
- **链接**：https://www.sciencedirect.com/science/article/pii/S016726812030357X

> 本笔记为**导读笔记**，基于摘要与学界共识整理。

---

## 一、论文定位

正面回应 DSGE 阵营最硬的一条批评——**"ABM 不能估、不能预测，只是讲故事"**。作者把 DSGE 的贝叶斯估计流程（先验 → 模拟样本 → 似然/模拟推断 → 后验 → 预测评估）完整移植到 ABM 上，展示 ABM 也能做系统性的参数推断与样本外预测。

## 二、方法要点（精读时核对）

1. ABM 似然不可解 → 用**模拟推断**（simulated minimum distance / SMM 一族）或近似贝叶斯计算（ABC）；
2. 先验设置、后验抽样（MCMC）与模型比较都可以照搬 DSGE 计量文献的框架；
3. 用实际 ABM 模型演示了完整流程，并讨论计算成本。

## 三、对本项目的启示

- **对照实验的"公平性"设计**：两边模型用同一套先验、同一套目标矩做参数化，审稿人就没法说"DSGE 是估的、ABM 是拍的"；
- **技术路线**：tech-washing ABM 若要估计参数，SMM/ABC 是现成工具，本文是入口文献；
- **论文话术**："ABM 的计量短板正在被系统性补上（Delli Gatti & Grazzini 2020；Poledna et al. 2023）"——一句话堵住最常见的审稿意见。

---

## 相关资源

- 预测实证姊妹篇：[[Poledna2023-EER-用ABM做经济预测]]
- DSGE 侧贝叶斯估计标准综述：[[An2007-EconRev-DSGE模型的贝叶斯分析]]
- 理论纲领：[[Dosi2019-JEvoEcon-更多即不同且复杂：ABM宏观的理据]]
