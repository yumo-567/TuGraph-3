"""LLM 生成 Cypher。"""
from llm_client import LLMClient
from prompt_builder import build_t2c_messages


def generate_cypher_llm(question: str, schema_text: str, client: LLMClient) -> str:
    """返回模型生成的 Cypher 文本(未清洗);失败抛 LLMError。"""
    messages = build_t2c_messages(question, schema_text)
    return client.chat(messages, temperature=0.1).strip()
