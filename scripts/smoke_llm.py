"""LLM 连通性验证。"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from llm_client import LLMClient, load_env  # noqa: E402

BASE = os.path.dirname(__file__)
env = load_env(os.path.join(BASE, "..", ".env"))
client = LLMClient(
    api_key=env["DEEPSEEK_API_KEY"],
    base_url=env.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1"),
    model=env.get("DEEPSEEK_MODEL", "deepseek-flash"),
)

print(f"模型: {client.model} | 端点: {client.base_url}")
out = client.chat([{"role": "user", "content": "只回复两个字:收到"}])
print(f"回复: {out.strip()}")
assert out.strip(), "返回为空"
print("SMOKE OK")
