"""规则 Text2Cypher:问题句式 → 查询模板映射。"""
import re

# (正则, 模板函数);正则用命名组 (?P<dis>...) 捕获疾病名
TEMPLATES = [
    (re.compile(r"(?P<dis>.+?)(?:有哪些症状|有什么症状|的症状|的什么症状)"),
     lambda dis: f"MATCH (d:Disease {{name:'{dis}'}})-[:HAS_SYMPTOM]->(s:Symptom) "
                 f"RETURN s.name AS symptom, d.name AS disease"),
    (re.compile(r"(?P<dis>.+?)(?:可以做|需要做|做什么|哪些|检查什么|查什么).{0,2}检查"),
     lambda dis: f"MATCH (d:Disease {{name:'{dis}'}})-[:REQUIRES_EXAM]->(e:Exam) "
                 f"RETURN e.name AS exam, d.name AS disease"),
    (re.compile(r"(?P<dis>.+?)(?:应该|可以|需要)?(?:吃什么药|用什么药|怎么用药|药物治疗|服药)"),
     lambda dis: f"MATCH (d:Disease {{name:'{dis}'}})-[:USES_DRUG]->(m:Drug) "
                 f"RETURN m.name AS drug, d.name AS disease"),
    (re.compile(r"(?P<dis>.+?)(?:属于|看|挂|去).{0,2}(?:哪个科室|什么科室|什么科)"),
     lambda dis: f"MATCH (d:Disease {{name:'{dis}'}})-[:BELONGS_TO]->(p:Department) "
                 f"RETURN p.name AS department, d.name AS disease"),
    (re.compile(r"(?P<dis>.+?)(?:有哪些|有什么|的)?(?:并发症|伴随疾病)"),
     lambda dis: f"MATCH (d:Disease {{name:'{dis}'}})-[:COMPLICATES]->(d2:Disease) "
                 f"RETURN d2.name AS complication, d.name AS disease"),
    (re.compile(r"图中有多少(?:种|个)?(?:疾病|实体|节点)"),
     lambda dis: "MATCH (d:Disease) RETURN COUNT(d) AS count"),
]


def generate_cypher(question: str, dicts: dict) -> str | None:
    """按句式模板生成 Cypher;命中模板但疾病名不在词典 → None。"""
    if not question:
        return None
    disease_names = set(dicts.get("Disease", {}).keys()) | set(dicts.get("Disease", {}).values())
    for pattern, build in TEMPLATES:
        m = pattern.search(question)
        if not m:
            continue
        if "dis" in (m.groupdict() or {}):
            dis = m.group("dis").strip()
            # 剥称呼后缀
            dis_stripped = re.sub(r"(患者|病人|者)+$", "", dis)
            if dis_stripped in disease_names:
                return build(dicts["Disease"].get(dis_stripped, dis_stripped))
            if dis in disease_names:
                return build(dicts["Disease"].get(dis, dis))
            return None
        return build("")
    return None
