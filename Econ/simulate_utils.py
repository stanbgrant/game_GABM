import sys
import os
import numpy as np
import matplotlib.pyplot as plt
import yaml
import pandas as pd
import seaborn as sns
import re
import multiprocessing
import scipy

save_path = './'

brackets = list(np.array([0, 97, 394.75, 842, 1607.25, 2041, 5103])*100/12)
quantiles = [0, 0.25, 0.5, 0.75, 1.0]

from datetime import datetime
world_start_time = datetime.strptime('2001.01', '%Y.%m')

# 兼容旧 OpenAI（gpt-3.5-turbo）的计价，单位：美元 / 1k tokens
prompt_cost_1k, completion_cost_1k = 0.001, 0.002

# 通过环境变量切换模型后端，默认使用 DeepSeek
LLM_PROVIDER = os.environ.get('LLM_PROVIDER', 'deepseek')
LLM_PROVIDERS = {
    'deepseek': {
        'base_url': 'https://api.deepseek.com',
        'model': 'deepseek-flash',# DeepSeek-V4.1-Flash-1017
        'key_env': 'DEEPSEEK_API_KEY',
        'pricing': (2.0, 8.0),  # 元 / 1M tokens（输入, 输出），高峰价
        # 思考模式下 temperature 被忽略，且推理会吃掉大量输出 token
        'thinking': os.environ.get('DEEPSEEK_THINKING', '1') == '1',
        'max_tokens': 8000,
    },
    'kimi': {
        'base_url': 'https://api.moonshot.cn/v1',
        'model': 'moonshot-v1-8k',
        'key_env': 'MOONSHOT_API_KEY',
        'pricing': (12.0, 12.0),
    },
    'openai': {
        'base_url': 'https://api.openai.com/v1',
        'model': 'gpt-4o-mini',
        'key_env': 'OPENAI_API_KEY',
        'pricing': (0.15, 0.6),  # 美元 / 1M tokens
    },
}

_client = None

# 密钥文件搜索路径：仓库根目录的 secrets/，以及当前工作目录向上查找
_SECRETS_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'secrets')

def _read_key(cfg):
    """优先从 secrets/<key_env>.key 读取，读不到再回退到环境变量。"""
    path = os.path.join(_SECRETS_DIR, f"{cfg['key_env']}.key")
    if os.path.isfile(path):
        with open(path, 'r', encoding='utf-8') as f:
            key = f.read().strip()
        if key:
            return key
    return os.environ.get(cfg['key_env'])

def get_client():
    global _client
    if _client is None:
        from openai import OpenAI
        cfg = LLM_PROVIDERS[LLM_PROVIDER]
        api_key = _read_key(cfg)
        if not api_key:
            raise RuntimeError(
                f'缺少 API Key：请把密钥写入 {os.path.join(_SECRETS_DIR, cfg["key_env"] + ".key")}，'
                f'或设置环境变量 {cfg["key_env"]}'
            )
        _client = OpenAI(api_key=api_key, base_url=cfg['base_url'], timeout=60, max_retries=0)
    return _client

def prettify_document(document: str) -> str:
    # Remove sequences of whitespace characters (including newlines)
    cleaned = re.sub(r'\s+', ' ', document).strip()
    return cleaned


def get_multiple_completion(dialogs, num_cpus=15, temperature=0, max_tokens=None):
    from functools import partial
    if max_tokens is None:
        max_tokens = LLM_PROVIDERS[LLM_PROVIDER].get('max_tokens', 100)
    get_completion_partial = partial(get_completion, temperature=temperature, max_tokens=max_tokens)
    # 客户端持有连接池，不能 fork 给子进程，改为每个进程首次调用时自行创建
    global _client
    _client = None
    with multiprocessing.Pool(processes=num_cpus) as pool:
        results = pool.map(get_completion_partial, dialogs)
    total_cost = sum(cost for _, cost in results)
    return [response for response, _ in results], total_cost

def get_completion(dialogs, temperature=0, max_tokens=100):
    import time
    cfg = LLM_PROVIDERS[LLM_PROVIDER]
    client = get_client()

    extra_body = None
    if LLM_PROVIDER == 'deepseek':
        # 思考模式能显著改善决策分化，但推理会占用大量输出 token，需配合大 max_tokens
        mode = 'enabled' if cfg.get('thinking') else 'disabled'
        extra_body = {'thinking': {'type': mode}}

    max_retries = 20
    for i in range(max_retries):
        try:
            response = client.chat.completions.create(
                model=cfg['model'],
                messages=dialogs,
                temperature=temperature,
                max_tokens=max_tokens,
                extra_body=extra_body,
            )
            prompt_tokens = response.usage.prompt_tokens or 0
            completion_tokens = response.usage.completion_tokens or 0
            in_price, out_price = cfg['pricing']
            this_cost = (prompt_tokens*in_price + completion_tokens*out_price) / 1e6
            return response.choices[0].message.content or '', this_cost
        except Exception as e:
            if i < max_retries - 1:
                time.sleep(6)
            else:
                print(f"An error of type {type(e).__name__} occurred: {e}")
                return "Error"

def format_numbers(numbers):
    return '[' + ', '.join('{:.2f}'.format(num) for num in numbers) + ']'

def format_percentages(numbers):
    return '[' + ', '.join('{:.2%}'.format(num) for num in numbers) + ']'
