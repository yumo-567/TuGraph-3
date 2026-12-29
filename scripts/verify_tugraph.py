"""TuGraph 连通性验证。"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from llm_client import load_env  # noqa: E402
from tugraph_rest import TuGraphREST  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
env = load_env(os.path.join(ROOT, ".env"))

r = TuGraphREST(env.get("TUGRAPH_BASE_URL", "http://127.0.0.1:7070"),
                env.get("TUGRAPH_USER", "admin"),
                env.get("TUGRAPH_PASSWORD", ""))
token = r.login()
print(f"登录成功, token 长度 {len(token)}")

r.create_graph("medical_2026")
print("图 medical_2026 就绪")

# 标签已存在时报错,忽略即可
def try_cypher(script, label=""):
    try:
        r.cypher("medical_2026", script)
        print(f"OK: {label or script[:40]}")
    except Exception as e:
        print(f"跳过/失败: {label or script[:40]} -> {e}")

try_cypher("CALL db.createVertexLabel('Disease', 'name', 'name', 'string', false, 'description', 'string', true)", "VertexLabel Disease")
try_cypher("CALL db.createVertexLabel('Symptom', 'name', 'name', 'string', false, 'description', 'string', true)", "VertexLabel Symptom")
try_cypher("CALL db.createEdgeLabel('HAS_SYMPTOM', '[]', 'evidence', 'string', true)", "EdgeLabel HAS_SYMPTOM")

r.cypher("medical_2026",
         "CREATE (d:Disease {name:'连接测试疾病', description:'连通性验证用'})")
r.cypher("medical_2026",
         "CREATE (s:Symptom {name:'连接测试症状', description:'连通性验证用'})")
print("写入 2 节点")
r.cypher("medical_2026",
         "MATCH (d:Disease {name:'连接测试疾病'}), (s:Symptom {name:'连接测试症状'}) "
         "CREATE (d)-[:HAS_SYMPTOM {evidence:'连通性验证'}]->(s)")
print("写入 1 边")

rows = r.cypher("medical_2026",
                "MATCH (d:Disease {name:'连接测试疾病'})-[:HAS_SYMPTOM]->(s:Symptom) "
                "RETURN d.name, s.name")
print(f"Cypher 读回: {rows}")
assert rows and rows[0].get("s.name") == "连接测试症状"
print("VERIFY OK")
