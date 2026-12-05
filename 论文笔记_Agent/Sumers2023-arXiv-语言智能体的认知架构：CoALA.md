---
title: "Cognitive Architectures for Language Agents"
authors: "Theodore Sumers, Shunyu Yao, Karthik Narasimhan, Thomas L. Griffiths"
year: 2023
journal: "arXiv（后刊于 TMLR）"
doi: ""
zotero_key: "Sumers2023CoALA"
tags:
  - status/已处理
  - method/认知架构
  - topic/记忆分类
  - topic/Agent工程基础
  - reading/概览
created: "2026-12-01"
---

# 语言智能体的认知架构（CoALA）

## 元数据
- **作者**：Theodore Sumers, Shunyu Yao, Karthik Narasimhan, Thomas L. Griffiths（普林斯顿）
- **年份**：2023
- **期刊/会议**：arXiv:2309.02427（后刊于 TMLR）
- **类型**：概念框架论文（无代码）

---

## 一、核心贡献

把 40 年认知科学（Soar、ACT-R 等认知架构）整理成 LLM Agent 的统一框架 **CoALA**（Cognitive Architectures for Language Agents），回答"一个 agent 到底由哪几块组成"。

### 记忆的四种类型（最常被引用的分类法）

| 记忆类型 | 存什么 | 典型实现 |
|---|---|---|
| **工作记忆**（working） | 当前任务上下文 | LLM context window 本身 |
| **情景记忆**（episodic） | 过去任务的具体经历 | Reflexion 的反思记录、历史轨迹 |
| **语义记忆**（semantic） | 抽象事实/知识 | RAG 知识库、用户画像 |
| **程序记忆**（procedural） | 怎么做事/技能 | 工具定义、代码、技能库 |

### 决策循环
感知（把环境写入工作记忆）→ 检索（从长期记忆取相关内容）→ 提议与评估候选动作 → 执行 → 学习（把结果写回长期记忆）。

## 二、价值与用法

- **检查表**：设计 agent 时对照四层记忆问"缺了哪层"。我的 M2-LLM 现状：工作记忆=prompt 状态块，情景记忆=`profit_history`+事件，语义记忆=**缺**（游戏设定/领域知识→RAG 的位置），程序记忆=**缺**（工具/技能→ReAct 的位置）；
- **统一术语**：面试时用这套词汇描述系统，比自创名词专业得多；
- 论文还用 CoALA 重新组织了 100+ 篇 agent 工作，可按需查引文。

---

## 三、对我的项目的启示

- 阶段二的三个任务（ReAct / Memory / RAG）正好对应 CoALA 的**程序记忆 / 情景记忆 / 语义记忆**——可以把阶段二计划直接讲成"补齐 CoALA 的另外三层"；
- "RAG 在 agent 里的位置"的答案就在这篇里：RAG = 语义记忆的检索接口，不是独立组件。

**精读建议**：读 §2-3（框架与记忆分类）+ Figure 2 即可，其余是文献梳理。
