"""Schema 文本与 Text2Cypher Prompt 构造。"""

NODE_LABELS = ["Disease", "Symptom", "Drug", "Exam", "Department"]
REL_LABELS = ["HAS_SYMPTOM", "USES_DRUG", "REQUIRES_EXAM", "BELONGS_TO", "COMPLICATES"]

T2C_SYSTEM_TEMPLATE = """你是医疗知识图谱查询助手。根据给定的图数据库 Schema,把用户的中文问题转换为一条 Cypher 查询语句。
硬性规则:
1. 只输出一条 Cypher 语句,不要输出任何解释、注释或代码块标记;
2. 只能使用 MATCH/OPTIONAL MATCH/RETURN/WHERE/LIMIT/ORDER BY 等只读查询子句,禁止任何写操作;
3. 实体名称使用 name 属性精确匹配(如 {{name:'高血压'}});
4. 若问题涉及的知识图谱中没有对应实体或关系,输出:NOT_ANSWERABLE。

图数据库 Schema:
{schema}"""


def build_schema_text(nodes: list[str], rels: list[str]) -> str:
    node_lines = "\n".join(f"- 节点标签 {n}(属性:name 名称、description 描述)" for n in nodes)
    rel_lines = "\n".join(f"- 关系类型 {r}" for r in rels)
    return f"节点:\n{node_lines}\n关系:\n{rel_lines}"


def build_t2c_messages(question: str, schema_text: str) -> list[dict]:
    system = T2C_SYSTEM_TEMPLATE.format(schema=schema_text)
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": f"问题:{question}"},
    ]
