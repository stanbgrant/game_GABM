---
title: "AgentSims: An Open-Source Sandbox for Large Language Model Evaluation"
authors: "Jiaju Lin, Haoran Zhao, Aochi Zhang, Yiting Wu, Huqi Ping, Qin Chen"
year: 2023
journal: "arXiv"
doi: ""
zotero_key: "Lin2023AgentSims"
tags:
  - status/已处理
  - method/LLM智能体
  - topic/小镇沙盒
  - topic/游戏NPC
  - topic/开源框架
  - reading/概览
created: "2026-12-01"
---

# AgentSims：大语言模型评估的开源沙盒

## 元数据
- **作者**：Jiaju Lin, Haoran Zhao, Aochi Zhang 等（华东师大等）
- **年份**：2023
- **期刊/会议**：arXiv:2308.04026
- **类型**：平台论文
- **代码**：https://github.com/py499372727/AgentSims

---

## 一、核心内容

**Smallville 的开源可复现版**：图形界面的小镇沙盒，研究者可以：

- 用 GUI 拖拽添加建筑、物品、NPC，定义角色人设与日程；
- **插拔任意 LLM**（OpenAI、国产模型、本地模型）驱动 NPC；
- 设计评估任务（选举、谋杀之谜等），批量测试不同 LLM 作为 agent"大脑"的能力差异。

定位与 Generative Agents 不同：后者是"一个实验"，AgentSims 是"一个可重复的实验台"——强调**评估与复现**而非单一涌现展示。

## 二、技术要点

- 前后端分离：Web 前端 + Python 后端，LLM 调用层抽象为 provider 接口；
- NPC 的记忆/计划/对话模块各自独立可替换；
- 支持多人同时在线观察与干预仿真。

---

## 三、对我的项目的启示

- **"可插拔 LLM"的接口设计**：我的 `LLMClient`（Kimi/DeepSeek/Mock 三实现）已是这个思想的最小版；AgentSims 展示了这层抽象在产品级代码里怎么组织；
- **阶段三参考**：如果想给最终作品加图形界面，AgentSims 是"小镇可视化"最省力的参考（不必用 Phaser 从头写）；
- **评估视角**：它把"LLM 当 NPC 大脑"当成被测对象设计 benchmark——提醒我保留不同模型对照的实验数据（Kimi vs DeepSeek 的决策质量），这可能成为面试加分项。

**精读建议**：不必精读论文，直接看仓库 README 的架构图和 `agent/` 目录即可。
