"""DeepSeek(OpenAI 兼容格式)LLM 客户端与最小 .env 读取。"""
import os
import time

import requests

from json_utils import robust_parse

RETRYABLE_STATUS = {429, 500, 502, 503}


class LLMError(Exception):
    pass


def load_env(path=".env"):
    """最小 .env 读取器,不引入 python-dotenv。"""
    env = {}
    if not os.path.exists(path):
        return env
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    return env


class LLMClient:
    """OpenAI 兼容 chat/completions 客户端。"""

    def __init__(self, api_key: str, base_url: str, model: str):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model

    def chat(self, messages: list[dict], json_mode: bool = False, temperature: float = 0.2) -> str:
        payload = {"model": self.model, "messages": messages, "temperature": temperature}
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        last_error = None
        for attempt in range(3):
            try:
                r = requests.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                    timeout=300,
                )
                if r.status_code in RETRYABLE_STATUS:
                    last_error = LLMError(f"HTTP {r.status_code}")
                    time.sleep(3 * (attempt + 1))
                    continue
                if r.status_code != 200:
                    raise LLMError(f"HTTP {r.status_code}: {r.text[:300]}")
                data = r.json()
                if not isinstance(data, dict):
                    last_error = LLMError("响应体非 JSON 对象")
                    time.sleep(3 * (attempt + 1))
                    continue
                content = ((data.get("choices") or [{}])[0].get("message") or {}).get("content")
                if not content:
                    # 200 但响应体畸形/为空:按可重试处理
                    last_error = LLMError("响应体缺 choices/content")
                    time.sleep(3 * (attempt + 1))
                    continue
                return content
            except requests.exceptions.RequestException as e:
                last_error = e
                time.sleep(3 * (attempt + 1))
                continue
        raise LLMError(f"重试 3 次仍失败: {last_error}")

    def batch_chat(self, items: list[dict], n_per_call: int = 10) -> list[str]:
        """把 items 按 n_per_call 拼成一条请求,返回每批请求的原始回复文本。"""
        outs = []
        for i in range(0, len(items), n_per_call):
            chunk = items[i:i + n_per_call]
            body = "\n\n".join(f"[{j + 1}] {it}" for j, it in enumerate(chunk))
            messages = [
                {"role": "system",
                 "content": "你是批量信息抽取助手。对每条编号内容分别处理,严格按用户要求返回 JSON。"},
                {"role": "user", "content": body},
            ]
            outs.append(self.chat(messages, json_mode=True))
        return outs


def make_client_from_env(env_path=".env") -> LLMClient:
    env = load_env(env_path)
    return LLMClient(
        api_key=env["DEEPSEEK_API_KEY"],
        base_url=env.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1"),
        model=env.get("DEEPSEEK_MODEL", "deepseek-flash"),
    )
