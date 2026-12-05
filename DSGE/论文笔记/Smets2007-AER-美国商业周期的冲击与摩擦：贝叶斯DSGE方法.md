---
title: "Shocks and Frictions in US Business Cycles: A Bayesian DSGE Approach"
authors: "Frank Smets, Rafael Wouters"
year: 2007
journal: "American Economic Review"
doi: "10.1257/aer.97.3.586"
zotero_key: "Smets2007ShocksFrictions"
tags:
  - status/待读
  - method/DSGE核心
  - method/贝叶斯估计
  - topic/建模标杆
  - reading/导读
created: "2026-12-02"
---

# 美国商业周期的冲击与摩擦：贝叶斯 DSGE 方法

## 元数据
- **作者**：Frank Smets（ECB）、Rafael Wouters（比利时国家银行）
- **年份**：2007
- **期刊**：American Economic Review 97(3): 586-606（被引 8000+，中型 DSGE 的行业标杆）
- **链接**：https://www.aeaweb.org/articles?id=10.1257/aer.97.3.586

> 本笔记为**导读笔记**，基于摘要与学界共识整理；Dynare 官方仓库自带可复现的 `fs2000`/`Smets_Wouters_2007` 案例文件。

---

## 一、论文定位

把一个新凯恩斯中型 DSGE（Calvo 定价、工资刚性、习惯形成、资本调整成本、可变资本利用率等一堆摩擦）**用美国数据做完整贝叶斯估计**，展示：微观基础的结构性模型不仅能拟合宏观时间序列，还能做冲击分解与政策反事实。之后所有央行 DSGE（ECB 的 NAWM、美联储 SIGMA 等）都以它为原型。

## 二、建模要点（精读时逐条核对）

1. **七类结构冲击**（生产率、投资、风险溢价、政府支出、货币政策、价格加成、工资加成）——识别商业周期来源的框架；
2. **贝叶斯估计流程**：校准一批深度参数 + 估计其余参数（先验设定见表，冲击标准差用逆伽马先验）；
3. **模型评估**：与无限制的 VAR 比样本外预测——"DSGE 也能预测"的开山之作。

## 三、对本项目的启示

- **DSGE 底稿来源**：tech-washing DSGE 版的"经济体骨架"（家庭、厂商、货币政策规则）可直接从 Smets-Wouters 或其 Dynare 简化版改出来，再嵌入绿色部门；
- **估计口径对齐**：我们的 ABM vs DSGE 对照中，DSGE 侧按 SW07 的标准做校准/估计，就是"用 DSGE 自己的最佳实践"——对照才公平；
- **预期管理**：SW07 级别模型有几十个方程，第一次上手建议先用 Dynare 案例跑通再改，别从零写。

---

## 相关资源

- 货币政策传导基准：[[Christiano2005-JPE-名义刚性与货币政策冲击的动态效应]]
- 估计方法综述：[[An2007-EconRev-DSGE模型的贝叶斯分析]]
- 绿色化改造的直接模板：[[Annicchiarico2015-JEEM-新凯恩斯模型中的环境政策与宏观动态]]
