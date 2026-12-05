---
title: "Voyager: An Open-Ended Embodied Agent with Large Language Models"
authors: "Guanzhi Wang, Yuqi Xie, Yunfan Jiang, Ajay Mandlekar, Chaowei Xiao, Yuke Zhu, Linxi Fan, Anima Anandkumar"
year: 2023
journal: "arXiv（后刊于 TMLR）"
doi: ""
zotero_key: "Wang2023Voyager"
tags:
  - status/已处理
  - method/具身智能体
  - topic/游戏Agent
  - topic/技能库
  - topic/Minecraft
  - reading/概览
created: "2026-12-01"
---

# Voyager：基于大语言模型的开放式具身智能体

## 元数据
- **作者**：Guanzhi Wang, Linxi Fan, Anima Anandkumar 等（NVIDIA + 多所高校）
- **年份**：2023
- **期刊/会议**：arXiv:2305.16291（后刊于 TMLR）
- **类型**：系统论文
- **代码**：https://github.com/MineDojo/Voyager

---

## 一、核心思想

**第一个在 Minecraft 里纯靠 LLM 驱动的终身学习 agent**——不用任何梯度训练，自主探索世界、解锁科技树、发现新物品。三个组件：

1. **自动课程**（automatic curriculum）：根据当前能力和世界状态不断提出"下一个合适的目标"（先砍树→做木镐→挖石头→……），开放式探索由课程驱动而非随机游荡；
2. **技能库**（skill library）：每次学会的技能被存成**可执行代码**（带描述的 JS 函数）入库，之后按检索复用、组合出更复杂行为——这是"程序记忆"的经典实现；
3. **迭代提示机制**（iterative prompting）：代码执行失败→把环境反馈/报错喂回 LLM→自我修正→再试，直到成功或放弃。

## 二、关键结果

- 获得的独特物品数、旅行距离、科技树解锁速度均大幅超过此前 SOTA（AutoGPT 式 baseline 和 RL 方法）；
- 零样本泛化：把技能库迁移到新地图，直接解决未见任务。

---

## 三、对我的项目的启示

- **游戏语境的直接样板**：这是"LLM 玩真游戏"最有影响力的工作，米哈游语境下提起 Voyager 是常识级引用；
- **技能库思想**：阶段三里 NPC 的"工具调用能力"可以借鉴——把验证过的有效策略（如"θ>0.25 时撤退"）沉淀为代码技能，LLM 负责何时调用而非每次重新发明；
- **迭代提示=我的 fallback 的升级版**：现在失败回退规则；Voyager 展示了"失败→带着报错重试"的中间档，成本允许时值得加。

**精读建议**：读 Figure 1（三组件图）+ 代码库 `voyager/agents/`（curriculum.py、skill_manager.py、action_agent.py 三个文件对应三组件，结构清晰）。
