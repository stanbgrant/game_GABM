---
title: "Large Language Models Empowered Agent-based Modeling and Simulation: A Survey and Perspectives"
authors: "Chen Gao, Xiaochong Lan, Nian Li, Yuan Yuan, Jingtao Fu, Zhihong Li, Depeng Li, Yong Li"
year: 2024
journal: "Humanities and Social Sciences Communications (Nature)"
doi: "10.1057/s41599-024-03611-3"
zotero_key: "Gao2024LLMABMSurvey"
tags:
  - status/已处理
  - method/LLM智能体
  - method/ABM综述
  - topic/LLM与ABM结合
  - topic/文献地图
  - reading/精读
created: "2026-12-01"
---

# 大语言模型赋能的基于主体建模与仿真：综述与展望

## 元数据
- **作者**：Chen Gao, Yong Li 等（清华大学，EconAgent 同团队）
- **年份**：2024
- **期刊**：Humanities and Social Sciences Communications, 11:1268
- **类型**：综述
- **arXiv**：https://arxiv.org/abs/2312.11970

---

## 一、论文定位

**LLM × ABM 这个交叉领域的第一篇系统性综述**，是这个方向的"文献地图"。组织框架是两条线：

1. **为什么需要结合**：ABM 的规则主体缺乏认知与适应性；LLM 有知识、推理、自然语言能力，但缺乏与环境的闭环交互——二者互补；
2. **怎么结合**：LLM 作为 agent 的"大脑"，嵌入 ABM 的感知-决策-行动循环。

---

## 二、领域地图（按应用域分）

| 应用域 | 代表工作 | 要点 |
|---|---|---|
| **经济仿真** | EconAgent（同团队）、TwinMarket、StockAgent | 宏观/金融市场，LLM 主体 vs 规则/RL 主体的涌现规律对比 |
| **社会仿真** | Generative Agents（Smallville）、AgentSims、S3 | 社会行为、信息传播、观点动力学 |
| **具身/游戏** | Voyager（Minecraft）、BUTLER（ALFWorld） | 开放世界探索与技能获取 |
| **通用平台** | UGI（城市数字孪生） | 指出"LLM 驱动 ABS 的开放平台仍然缺乏" |

## 三、关键开放问题（综述 §6）

1. **规模与成本**：LLM 调用成本限制 agent 数量（通常几十到几百），远小于传统 ABM 的百万级——蒸馏小模型、混合规则/LLM 分层是出路；
2. **评估困难**：LLM 主体行为的"可信度"缺乏标准化度量；
3. **幻觉与一致性**：长程模拟中角色漂移；
4. **开放平台缺失**：领域缺少统一框架，多数工作是临时拼的；
5. **环境接口**：LLM 与复杂仿真环境的状态/动作语义对齐是集成的主要工程量。

---

## 四、对我的项目的启示

- **定位佐证**："LLM 决策替换规则决策 + 对照实验"是被综述认可的主流范式，我的 game_GABM 第一阶段正属于此；
- **混合架构的依据**：综述明确指出纯 LLM 大规模不可行——我的设计（300 个企业里 6 个走 LLM、其余走规则）正是综述建议的"混合分层"，面试可以直接引；
- **研究问题接口**：LLM agent 比例如何影响宏观涌现（我的 ν* 相变边界问题）正是综述列的开放问题之一——既是面试叙事，也是潜在的论文延伸；
- **评估问题**：综述承认行为评估缺标准——我的 fallback 日志 + 决策理由人工抽查是务实的工程答案。

---

## 相关资源

- 同团队方法论文：[[Li2024-ACL-EconAgent：面向宏观经济活动模拟的大语言模型智能体]]
- 金融市场 LLM 多智能体综述（更聚焦交易）：*Large language model-based multi-agent systems for financial markets simulation: a survey*（《中国科学：信息科学》2026）
