"""从图谱提取测试集种子候选。"""
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(__file__))
from llm_client import load_env  # noqa: E402
from tugraph_rest import TuGraphREST  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
env = load_env(os.path.join(ROOT, ".env"))
r = TuGraphREST(env.get("TUGRAPH_BASE_URL"), env.get("TUGRAPH_USER"), env.get("TUGRAPH_PASSWORD"))
r.login()

CATEGORIES = {
    "HAS_SYMPTOM": ("Symptom", "s.name"),
    "USES_DRUG": ("Drug", "m.name"),
    "REQUIRES_EXAM": ("Exam", "e.name"),
    "BELONGS_TO": ("Department", "p.name"),
    "COMPLICATES": ("Disease", "d2.name"),
}

out = open(os.path.join(ROOT, "outputs", "testset_candidates.txt"), "w", encoding="utf-8")
for rel, (label, target_alias) in CATEGORIES.items():
    rows = r.cypher("medical_2026",
                    f"MATCH (d:Disease)-[:{rel}]->(t:{label}) "
                    f"RETURN d.name, t.name LIMIT 3000")
    deg = Counter(row.get("d.name") for row in rows)
    out.write(f"\n===== {rel} 候选疾病(边数≥2,top 15)=====\n")
    for name, n in [x for x in deg.most_common() if x[1] >= 2][:15]:
        targets = [row.get("t.name") for row in rows if row.get("d.name") == name][:5]
        out.write(f"{name} (边{n}): {targets}\n")

total = r.cypher("medical_2026", "MATCH (d:Disease) RETURN COUNT(d)")
with_edge = r.cypher("medical_2026", "MATCH (d:Disease)-[]->() RETURN COUNT(DISTINCT d)")
out.write(f"\n疾病总数: {list(total[0].values())[0]},有边疾病: {list(with_edge[0].values())[0]}\n")
out.close()
print("written")
