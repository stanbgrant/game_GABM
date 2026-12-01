---
title: "EconAgent: Large Language Model-Empowered Agents for Simulating Macroeconomic Activities"
authors: "Nian Li, Chen Gao, Mingyu Li, Yong Li, Qingmin Liao"
year: 2024
journal: "ACL 2024（杰出论文奖）"
doi: "10.18653/v1/2024.acl-long.829"
zotero_key: "Li2024EconAgent"
tags:
  - status/已处理
  - method/LLM智能体
  - method/ABM
  - topic/宏观仿真
  - topic/LLM与ABM结合
  - reading/精读
created: "2026-12-01"
---

# EconAgent：面向宏观经济活动模拟的大语言模型智能体

## 元数据
- **作者**：Nian Li, Chen Gao（通讯）, Mingyu Li, Yong Li（清华大学），Qingmin Liao（清华深研院）
- **年份**：2024
- **期刊/会议**：ACL 2024 Long Paper，**Outstanding Paper Award**
- **类型**：方法 + 仿真实验
- **代码**：https://github.com/tsinghua-fib-lab/ACL24-EconAgent
- **arXiv**：https://arxiv.org/abs/2310.10436

---

## 一、论文定位与核心论点

**与我的项目（game_GABM）结构上最同构的论文**：把宏观 ABM 中规则/学习驱动的家庭决策换成 LLM，回答的问题和我相同——"LLM 决策相比规则决策，在宏观涌现层面带来什么差异"。

核心论点：传统 ABM 的规则主体难以建模**异质性**和**多期市场动态对决策的影响**；LLM 主体通过感知-记忆-行动三模块，能在不设显式决策方程的情况下做出更合理的决策，并涌现出更真实的宏观规律。

---

## 二、三模块架构

### 2.1 Perception（感知模块）
- 给每个 agent 生成**异质人设**：姓名、年龄（按美国 2018 人口分布）、职业（对应工资分位数）；
- 把经济环境（物价、失业率、政策变化）翻译成自然语言描述喂给 LLM——异质性通过**画像差异**而非参数差异实现。

### 2.2 Memory（记忆模块）
- 保存过去每个月的环境与自身决策（对话历史形式）；
- **季度反思**：每季度让 agent 回顾过去的市场动态，显式生成"趋势如何影响我未来决策"的文字反思——反思参与后续决策。

### 2.3 Action（行动模块）
- LLM 直接输出两个 0–1 倾向值：**工作倾向** 和 **消费倾向**（占财富比）；
- 无任何显式决策规则/方程——LLM 综合生活成本、未来预期、宏观趋势自行权衡。

### 仿真环境
四个市场：劳动市场（决定工作→工资）、消费市场（购买必需品）、金融市场（储蓄利率）、政府部门（累进税+再分配）。约 100–240 个 agent。

---

## 三、关键实验结果

- LLM agent 的仿真涌现出更合理的宏观现象：消费市场通胀、劳动市场失业动态；
- **只有 LLM 版本复现了正确的菲利普斯曲线**（失业率与通胀负相关）——规则 ABM（Gatti et al. 2011; Lengnick 2013）和 RL 方法（Zheng et al. 2022）都做不到；
- 案例研究：疫情冲击、加息等外生事件下 agent 决策方向符合经济学直觉。

---

## 四、与我的 M2-LLM 工作的对照（最重要的启示）

| EconAgent | 我的 game_GABM | 差异/待补 |
|---|---|---|
| 画像异质性（人设文字） | M2 的异质成本 `cost`（数值） | 我可以在 prompt 里把 cost 翻译成"禀赋人设" |
| 对话历史 memory | `my_profit_history`（8 期数值） | 缺**文字化事件记忆**（"第 3 期被识破"） |
| 季度反思 | 无 | **第二阶段最该抄的机制**：定期让 LLM 总结历史为策略倾向 |
| 输出连续倾向值（0–1） | 输出离散策略（T/TW/N） | 我的更简单，护栏也更容易 |
| vs 规则 ABM 对照 | 同种子规则基线对照 | **已具备**，这是我的实验设计优势 |
| 涌现检验：菲利普斯曲线 | 可检验：LLM 群体是否移动 ν* 相变边界 | 我的"宏观规律检验"对应物 |

**精读建议**：先读论文 §3（三模块），再看代码里 prompt 模板和 memory 的组织方式；它的仿真规模（~100 agent × 数十月）正是 API 成本可控的参照系。

---

## 相关资源

- 代码：https://github.com/tsinghua-fib-lab/ACL24-EconAgent
- ACL Anthology（含奖项标注）：https://aclanthology.org/2024.acl-long.829/
