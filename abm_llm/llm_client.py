"""OpenAI 兼容的 LLM 客户端：Kimi / DeepSeek 通用，零第三方依赖（stdlib urllib）。

真实调用需要环境变量中的 API Key；没有 Key 时用 MockLLMClient 离线跑通流程。
"""
from __future__ import annotations

from dataclasses import dataclass
import json
import os
import time
import urllib.error
import urllib.request


class LLMError(RuntimeError):
    """LLM 调用最终失败（重试耗尽或参数错误）。"""


PROVIDERS = {    "kimi": {
        "base_url": "https://api.moonshot.cn/v1",
        "model": "moonshot-v1-8k",
        "key_env": "MOONSHOT_API_KEY",
    },
    "deepseek": {
        "base_url": "https://api.deepseek.com/v1",
        "model": "deepseek-chat",
        "key_env": "DEEPSEEK_API_KEY",
    },
}


@dataclass
class LLMConfig:
    provider: str = "kimi"          # kimi | deepseek
    model: str | None = None        # None 用提供商默认模型
    api_key: str | None = None      # None 从环境变量读
    base_url: str | None = None
    timeout: float = 30.0
    max_retries: int = 2            # 对 429/5xx/网络错误的重试次数
    temperature: float = 0.7


class LLMClient:
    """同步 chat 客户端，POST {base_url}/chat/completions。"""

    def __init__(self, cfg: LLMConfig):
        p = PROVIDERS[cfg.provider]
        self.model = cfg.model or p["model"]
        self.base_url = (cfg.base_url or p["base_url"]).rstrip("/")
        self.api_key = cfg.api_key or os.environ.get(p["key_env"], "")
        if not self.api_key:
            raise LLMError(f"缺少 API Key：请设置环境变量 {p['key_env']}，或使用 --mock 离线演示")
        self.timeout = cfg.timeout
        self.max_retries = cfg.max_retries
        self.temperature = cfg.temperature

    def chat(self, system: str, user: str) -> str:
        body = json.dumps({
            "model": self.model,
            "temperature": self.temperature,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.api_key}"},
            method="POST",
        )
        last_err: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                return data["choices"][0]["message"]["content"]
            except urllib.error.HTTPError as e:
                last_err = e
                # 4xx（除 429）是请求本身的问题，重试无意义
                if 400 <= e.code < 500 and e.code != 429:
                    raise LLMError(f"LLM 请求被拒绝 HTTP {e.code}: {e.read().decode('utf-8', 'ignore')[:300]}") from e
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError) as e:
                last_err = e
            if attempt < self.max_retries:
                time.sleep(2 ** attempt)  # 1s, 2s, ...
        raise LLMError(f"LLM 调用失败（重试 {self.max_retries} 次后放弃）: {last_err}")


class MockLLMClient:
    """离线假 LLM：用一句确定性启发式代替真实推理，用于无 Key 跑通全流程。"""

    NAME_ORDER = {"T": 0, "TW": 1, "N": 2}

    def __init__(self, seed: int = 0):
        self.calls = 0

    def chat(self, system: str, user: str) -> str:
        self.calls += 1
        # 从 user prompt 里解析引擎写入的 JSON 状态块
        state, _ = json.JSONDecoder().raw_decode(user[user.index("{"):])
        payoffs = state["expected_payoffs"]  # 键为 "T"/"TW"/"N"
        theta = state["detection_risk_theta"]
        target = max(payoffs, key=payoffs.get)
        if theta > 0.3 and target == "TW":  # 风险高时不装
            target = max(("T", "N"), key=lambda k: payoffs[k])
        return json.dumps({
            "action": "switch" if self.NAME_ORDER[target] != state["my_strategy"] else "stay",
            "target": target,
            "reason": f"mock: argmax payoff, theta={theta:.2f}",
        }, ensure_ascii=False)
