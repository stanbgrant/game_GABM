"""LLM 决策模块：把"配对模仿"规则换成一次 LLM 调用，失败时回退规则。

设计要点（对应面试三问）：
1. 为什么用 Agent 而不是规则 —— 规则只能对收益差做线性响应；
   LLM 可以综合"行业风气、被抓风险、自身历史"做带理由的判断。
2. Memory —— state["my_recent_history"] 把最近几期关键事件塞进 prompt，
   让决策不每期从零开始。
3. 失败/幻觉处理 —— 解析失败、目标非法、调用超时一律回退到原规则决策，
   并在 JSONL 日志里记 fallback 原因，保证仿真永不中断。
"""
from __future__ import annotations

from dataclasses import dataclass, field
import json
import re

from .llm_client import LLMError

STRATEGY_NAMES = {0: "T", 1: "TW", 2: "N"}
NAME_TO_STRATEGY = {v: k for k, v in STRATEGY_NAMES.items()}

STRATEGY_DESC = {
    "T": "真科技（高研发成本 c，获得创新增效 g 与科技溢价 sigma，无被抓风险）",
    "TW": "科技洗白（低成本 mu 伪装科技标签，骗到溢价 sigma，但有 theta 概率被识破并损失 rho）",
    "N": "传统生产（不研发不声称，拿基准利润，无风险也无溢价）",
}

SYSTEM_PROMPT = (
    "你是一个仿真市场中的企业决策者。每期你要在三种经营策略中选一个：\n"
    + "\n".join(f"- {k}: {v}" for k, v in STRATEGY_DESC.items())
    + "\n\n只输出一行 JSON，不要输出任何其他文字："
      '{"action": "stay" 或 "switch", "target": "T" 或 "TW" 或 "N", "reason": "一句话中文理由"}'
      "。action=stay 时 target 填当前策略。"
)


def build_user_prompt(state: dict) -> str:
    """state 由引擎构造，含当前策略、各策略期望收益、检测风险、群体份额、个人历史。"""
    payload = {
        "period": state["t"],
        "my_strategy": state["my_strategy"],
        "my_strategy_name": STRATEGY_NAMES[state["my_strategy"]],
        "my_last_payoff": round(state["my_last_payoff"], 4),
        "expected_payoffs": {STRATEGY_NAMES[k]: round(v, 4) for k, v in state["expected_payoffs"].items()},
        "detection_risk_theta": round(state["detection_risk_theta"], 4),
        "population_shares": {STRATEGY_NAMES[k]: round(v, 4) for k, v in state["population_shares"].items()},
        "my_recent_history": state["my_recent_history"],
    }
    return (
        "当前市场状态如下（JSON）：\n" + json.dumps(payload, ensure_ascii=False)
        + "\n\n请做出本期策略选择。"
    )


class ParseError(ValueError):
    pass


def parse_response(text: str, current: int) -> tuple[int, str]:
    """从 LLM 输出解析目标策略；容忍多余文字，但对非法目标零容忍。"""
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        raise ParseError(f"输出中没有 JSON: {text[:120]!r}")
    try:
        obj = json.loads(m.group(0))
    except json.JSONDecodeError as e:
        raise ParseError(f"JSON 解析失败: {e}") from e
    target_raw = str(obj.get("target", "")).strip().upper()
    # 幻觉护栏：只接受三个合法策略名
    if target_raw not in NAME_TO_STRATEGY:
        raise ParseError(f"非法策略名: {target_raw!r}")
    target = NAME_TO_STRATEGY[target_raw]
    if str(obj.get("action", "")).strip().lower() == "stay":
        target = current
    reason = str(obj.get("reason", ""))[:200]
    return target, reason


@dataclass
class Decision:
    agent: int
    t: int
    source: str            # "llm" | "fallback_rule"
    old: int
    new: int
    reason: str = ""
    error: str = ""
    extra: dict = field(default_factory=dict)

    def to_jsonl(self) -> str:
        d = {"agent": self.agent, "t": self.t, "source": self.source,
             "old": STRATEGY_NAMES[self.old], "new": STRATEGY_NAMES[self.new],
             "reason": self.reason}
        if self.error:
            d["error"] = self.error
        d.update(self.extra)
        return json.dumps(d, ensure_ascii=False)


class HybridDecider:
    """对单个 agent 做一次决策：先试 LLM，失败回退到规则动作（引擎预先算好）。

    prompt_builder 把引擎状态转成 user prompt——它随模型而变（M0/M2 的状态字段不同），
    所以作为可替换参数注入；默认 build_user_prompt 是一个通用示例。
    """

    def __init__(self, client, prompt_builder=None):
        self.client = client  # LLMClient 或 MockLLMClient
        self.prompt_builder = prompt_builder or build_user_prompt

    def decide(self, agent: int, t: int, state: dict, rule_target: int) -> Decision:
        old = state["my_strategy"]
        try:
            raw = self.client.chat(SYSTEM_PROMPT, self.prompt_builder(state))
            target, reason = parse_response(raw, old)
            return Decision(agent, t, "llm", old, target, reason=reason,
                            extra={"raw": raw[:400]})
        except (LLMError, ParseError) as e:
            return Decision(agent, t, "fallback_rule", old, rule_target,
                            reason="规则回退：配对模仿", error=f"{type(e).__name__}: {e}")
