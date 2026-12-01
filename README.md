# 游戏 Agent 项目说明

> 创建日期：2026-11-30
> 本文件夹（`D:\aa复杂系统\mihoyo`）是**游戏 Agent 正式项目**的根目录。
> 既有 ABM 科研（tech-washing 模型）在 `D:\AAresearch\ABM\llle`，本项目把它作为**参考与改造素材**，论文工作仍在原处推进，两边不混。

---

## 一、项目定位

终点目标：做出一个**可展示的游戏 Agent 项目**（面向米哈游语境的求职叙事）——一个 LLM 驱动的游戏 NPC / 智能体，在简化环境中进行多轮决策，带基础的记忆与工具调用能力。

面试时要能讲清三件事：

1. **为什么用 Agent 架构而不是规则？**
2. **Memory 设计解决了什么问题？**
3. **LLM 调用失败或幻觉时怎么处理？**

项目不需要复杂，但叙事必须完整。

---

## 二、三阶段路线（倒推）

### 第一阶段：ABM 的"AI 化改造"（约 1–2 个月）

- 不另起炉灶：以 `D:\AAresearch\ABM\llle\2_ABM` 的现有模型为底，把一部分**规则驱动的 Agent 决策模块替换为一次 LLM API 调用**（Kimi 或 DeepSeek API，成本极低）。
- 具体做法：让仿真主体根据当前"游戏状态"（ABM 环境变量），通过 Prompt 生成下一步行动选择。
- LLM 版本的代码放在**本文件夹**，通过 import 或复制最小必要模块的方式引用 ABM 代码，不动原科研仓库。
- 叙事价值：从"复杂系统建模"自然过渡到"**游戏场景下的 LLM Agent 行为建模**"。

### 第二阶段：补齐 Agent 工程最小必要知识（约 2–3 个月）

不系统学强化学习，只聚焦三件事：

1. **跑通一个 ReAct Agent**：用 LangChain 或 LangGraph，做"思考—调用工具—观察—再思考"循环；工具可以是查询 ABM 仿真状态、计算某个指标。
2. **加入最简单的 Memory**：让 Agent 记住前几轮对话或仿真中的关键事件，而不是每次从零开始。
3. **理解 RAG 在 Agent 里的位置**：不用深入向量数据库原理，但要知道 Agent 需要检索游戏设定或历史交互时 RAG 如何被调用。

GitHub 上有现成的"从零到 Agent"实战教程，跟着跑通即可。

### 第三阶段：产出"米哈游语境"下的作品（约 1–2 个月）

- 把前两阶段合成最终作品：LLM 驱动的游戏 NPC，在简化环境中多轮决策，带记忆与工具调用。
- 配套准备面试叙事（对应第一节的三个问题）。

---

## 三、硬件分工

| 机器 | 用途 |
|---|---|
| 台式机（5070Ti + 32GB） | 跑 ABM 仿真、本地小模型推理（7B 级别）、Agent 项目的本地环境 |
| M5 Air 16GB | 写代码、读文档、远程连回台式机调试 |

**不要在 Air 上本地跑任何需要加载模型的实验。**

---

## 四、时间线总览

```
2026-12 ──────── 2027-01 ──────── 2027-03 ──────── 2027-05
│ 第一阶段：ABM 的 LLM 化改造     │                  │
│                │ 第二阶段：ReAct / Memory / RAG  │
│                                 │ 第三阶段：游戏 NPC 作品 + 面试叙事
```

（tech-washing 论文并行推进，进度见 `D:\AAresearch\ABM\llle\4\项目进度.md`。）

---

## 五、当前代码结构

| 路径 | 内容 |
|---|---|
| `notebooks/阶段1_把LLM接进M2主模型.ipynb` | **第一阶段主学习材料**：在真实 M2 主模型（异质成本 + 局部网络 + 8 期记忆）上把规则决策替换为 LLM 决策，逐格讲解，离线可跑 |
| `abm_llm/decision.py` | LLM 决策协议：system prompt、JSON 解析、幻觉护栏、失败回退（`HybridDecider`），prompt 构造可随模型注入 |
| `abm_llm/llm_client.py` | OpenAI 兼容客户端（Kimi / DeepSeek，stdlib 零依赖，429/5xx 退避重试）+ 离线 Mock 客户端 |
| `logs/` | 每步汇总 + 每条 LLM 决策的 JSONL 日志（含 fallback 原因） |
| `vendor/llle/` | ABM 科研仓库的最小只读快照（约 1 MB，台式机克隆即可跑，详见 `vendor/README.md`） |
| `requirements.txt` | 依赖清单（numpy / pandas / mesa），台式机 `pip install -r requirements.txt` |

引擎路径解析顺序：环境变量 `ABM_ROOT` → 本机科研仓库（`D:\AAresearch\ABM\llle`）→ `vendor/llle` 快照。笔记本上跑用真仓库，台式机上自动落到快照。

## 六、参考资源

| 资源 | 位置 |
|---|---|
| ABM 模型代码（规则版，第一阶段改造对象） | `D:\AAresearch\ABM\llle\2_ABM` |
| tech-washing 模型改造方案（模型原理与参数） | `D:\AAresearch\ABM\llle\tech-washing改造方案.md` |
| 原论文（Ille & Sanchez Carrera 2025） | `D:\AAresearch\ABM\llle\IIIe2025_greenwash.pdf` |
