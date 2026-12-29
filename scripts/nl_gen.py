"""查询结果转自然语言回答。"""
from llm_client import LLMClient

NL_SYSTEM = """你是医疗问答助手。根据查询结果,把用户的提问转化为简洁自然的中文回答。
硬性规则:
1. 忠实于查询结果,不得编造结果中不存在的信息;
2. 如果查询结果为空,回答"当前图谱无法回答该问题";
3. 回答末尾附注:课堂参考,未经医学核验。"""


def results_to_nl(question: str, cypher: str, results: list[dict], client: LLMClient) -> str:
    if not results:
        return "当前图谱无法回答该问题(图谱中没有对应的实体或关系)。课堂参考,未经医学核验。"
    brief = "\n".join(str(r) for r in results[:10])
    messages = [
        {"role": "system", "content": NL_SYSTEM},
        {"role": "user", "content": f"问题:{question}\nCypher:{cypher}\n查询结果:\n{brief}"},
    ]
    try:
        return client.chat(messages, temperature=0.2).strip()
    except Exception as e:
        return f"(自然语言生成失败: {e})\n原始结果: {brief}"
