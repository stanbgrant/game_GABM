---
title: "ReAct: Synergizing Reasoning and Acting in Language Models"
authors: "Shunyu Yao, Jeffrey Zhao, Dian Yu, Nan Du, Izhak Shafran, Karthik Narasimhan, Yuan Cao"
year: 2023
journal: "ICLR 2023"
doi: ""
zotero_key: "Yao2023ReAct"
tags:
  - status/已处理
  - method/ReAct
  - method/提示工程
  - topic/工具调用
  - topic/Agent工程基础
  - reading/精读
created: "2026-12-01"
---

# ReAct：语言模型中推理与行动的协同

## 元数据
- **作者**：Shunyu Yao, Karthik Narasimhan（普林斯顿），Jeffrey Zhao, Dian Yu, Nan Du, Izhak Shafran, Yuan Cao（Google Brain）
- **年份**：2023
- **期刊/会议**：ICLR 2023
- **类型**：方法论文
- **代码**：https://github.com/ysymyth/ReAct
- **arXiv**：https://arxiv.org/abs/2210.03629

---

## 一、论文定位与核心论点

**"思考-调用工具-观察-再思考"循环的原始出处**，是今天 LangChain/LangGraph 里一切 tool-using agent 的学术源头。

核心论点：让 LLM **交替生成**两类内容——

- **Thought（推理轨迹）**：分析当前状态、拆解任务、决定下一步；
- **Action（行动）**：调用外部环境（搜索、查字典、API、仿真器），得到 **Observation（观察）**，再进入下一轮 Thought。

推理帮助行动有依据（减少瞎试），行动帮助推理接地气（减少幻觉）——二者协同，而非 Chain-of-Thought 那样"闭门空想"。

## 二、机制（一个最小例子）

```
Question: 2023 年诺贝尔物理学奖得主的博士母校是哪所？
Thought 1: 我需要先查 2023 年诺贝尔物理学奖得主是谁。
Action 1: Search[2023 Nobel Prize in Physics]
Observation 1: Pierre Agostini, Ferenc Krausz, Anne L'Huillier ...
Thought 2: 查 Anne L'Huillier 的教育背景。
Action 2: Lookup[Anne L'Huillier education]
Observation 2: ... PhD from Pierre and Marie Curie University ...
Answer: Pierre and Marie Curie University
```

实现上**不需要训练**：few-shot 提示（给 3–6 个人工写的 Thought/Action/Observation 样例），LLM 即学会按格式生成；每次 Action 被代码拦截执行，结果拼回上下文。

## 三、实验结论

- 知识问答（HotpotQA、FEVER）：比纯 CoT 幻觉更少，答案更可追溯；
- 决策任务（ALFWorld 家务、WebShop 购物）：成功率绝对提升 10%+，优于模仿/强化学习基线；
- 失败模式：推理漂移、重复无效 Action——需要外部 guardrail。

---

## 四、对我的项目的启示

- **阶段二的"ReAct Agent"就是实现这个循环**：我的场景里 Action = `查询M2仿真状态`、`计算某策略期望收益`，Thought = LLM 的决策理由——现有 `reason` 字段已是 Thought 的雏形；
- **工具定义要小而准**：先给 2–3 个只读工具，不要一开始给写权限；
- **失败处理同源**：ReAct 的"推理漂移"对应我 `HybridDecider` 里的解析失败回退——guardrail 思想一脉相承。

**精读建议**：读论文 Figure 1（四种 prompting 范式对比）和 §2；代码库很小，`hotpotqa.ipynb` 能直接看出 prompt 组织方式。
