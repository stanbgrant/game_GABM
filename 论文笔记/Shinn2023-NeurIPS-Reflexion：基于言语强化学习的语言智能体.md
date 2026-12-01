---
title: "Reflexion: Language Agents with Verbal Reinforcement Learning"
authors: "Noah Shinn, Federico Cassano, Ashwin Gopinath, Karthik Narasimhan, Shunyu Yao"
year: 2023
journal: "NeurIPS 2023"
doi: ""
zotero_key: "Shinn2023Reflexion"
tags:
  - status/已处理
  - method/反思机制
  - topic/情景记忆
  - topic/Agent工程基础
  - reading/概览
created: "2026-12-01"
---

# Reflexion：基于言语强化学习的语言智能体

## 元数据
- **作者**：Noah Shinn 等（普林斯顿 + Northeastern，与 ReAct 团队高度重合）
- **年份**：2023
- **期刊/会议**：NeurIPS 2023
- **类型**：方法论文
- **代码**：https://github.com/noahshinn/reflexion
- **arXiv**：https://arxiv.org/abs/2303.11366

---

## 一、核心思想

**不用梯度更新权重，用"自然语言反思"更新行为**。Agent 任务失败后：

1. 用环境反馈（成败信号、错误信息）生成一段**言语反思**（"我上次错在没先查 X 就行动"）；
2. 反思存入**情景记忆**（ episodic memory ）；
3. 下次尝试时把反思放进上下文——同一个 LLM、同样的权重，行为却"学到"了教训。

形式上对应强化学习（评估→反思→改进），但"参数更新"被替换为"往记忆里追加文字"。

## 二、关键结果

- HumanEval 代码生成：pass@1 达 91%（GPT-4 + Reflexion，2023 年 SOTA）；
- ALFWorld 决策：22/12 次迭代内成功率从 ~75% 提到 97%；
- 反思质量取决于**反馈信号质量**——二值成败弱，具体错误信息强。

---

## 三、对我的项目的启示

- **阶段二 Memory 的第二个来源**：Generative Agents 解决"记得什么"，Reflexion 解决"失败后怎么长记性"——M2 企业被识破（TW 被抓）后生成一句反思（"θ 高时不该伪装"）存入记忆，就是 Reflexion 的最小实现；
- **反馈信号设计**：M2 环境反馈是数值（收益、是否被抓），转成自然语言事件（`第3期被识破受罚`）才可供反思——我在 notebook 的 memory 事件字符串正是这个转换层；
- 与 EconAgent 的"季度反思"是同一思想在仿真场景的应用。

**精读建议**：读 §2（框架图）和 ALFWorld 实验的失败-反思-成功案例轨迹，比读理论公式有用。
