---
title: "Bayesian Analysis of DSGE Models"
authors: "Sungbae An, Frank Schorfheide"
year: 2007
journal: "Econometric Reviews"
doi: "10.1080/07474930701220071"
zotero_key: "An2007BayesianDSGE"
tags:
  - status/待读
  - method/DSGE核心
  - method/贝叶斯估计
  - topic/估计方法
  - reading/导读
created: "2026-12-02"
---

# DSGE 模型的贝叶斯分析

## 元数据
- **作者**：Sungbae An（当时宾大）、Frank Schorfheide（宾大，DSGE 计量权威）
- **年份**：2007
- **期刊**：Econometric Reviews 26(2-4): 113-172（DSGE 计量专刊综述）
- **链接**：https://doi.org/10.1080/07474930701220071

> 本笔记为**导读笔记**，基于摘要与学界共识整理。

---

## 一、论文定位

**DSGE 贝叶斯估计的标准教科书级综述**。把"结构模型 → 状态空间 → 似然 → 先验 → 后验抽样（MCMC）→ 模型比较（边际数据密度）→ 脉冲响应与预测的分布"整条流水线讲清楚。做 DSGE 实证前必读，读它就知道 Dynare 的 `estimation` 命令背后在干什么。

## 二、内容地图（精读时核对）

1. 线性化 DSGE 的解（Blanchard-Kahn）与状态空间表示、Kalman 滤波求似然；
2. 先验选择实践：哪些参数校准、哪些估计、先验分布怎么定；
3. Metropolis-Hastings 抽样后验、收敛诊断；
4. 模型评估：边际似然比较、样本外预测表现；
5. 识别问题（identification）的讨论——参数能不能被数据认出来。

## 三、对本项目的启示

- **DSGE 侧的估计 SOP**：tech-washing DSGE 版若要做正式估计（而非纯校准），按本文流程走即可；
- **对照公平性**：本文的先验-后验框架可以直接套到 ABM 侧的 SMM/ABC 上（见 Delli Gatti & Grazzini 2020）——两个范式共享同一套贝叶斯语言，对照论文的方法部分会非常好写；
- **识别问题自查**：我们的模型里"漂绿支出占比"这类参数的识别强度要主动讨论，本文 §识别 一节是话术来源。

---

## 相关资源

- 应用标杆：[[Smets2007-AER-美国商业周期的冲击与摩擦：贝叶斯DSGE方法]]
- ABM 侧对应：[[DelliGatti2020-JEBO-ABM的贝叶斯估计与预测]]
