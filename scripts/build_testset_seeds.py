"""Task 15 Step 1-2:测试集种子问题(手写 38 条,黄金 Cypher 实跑验证)。"""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from llm_client import load_env  # noqa: E402
from tugraph_rest import TuGraphREST  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
GRAPH = "medical_2026"


def G(q, cat, dis=None):
    """按类别生成黄金 Cypher。"""
    if cat == "symptom":
        return (f"MATCH (d:Disease {{name:'{dis}'}})-[:HAS_SYMPTOM]->(s:Symptom) "
                f"RETURN s.name AS symptom, d.name AS disease")
    if cat == "drug":
        return (f"MATCH (d:Disease {{name:'{dis}'}})-[:USES_DRUG]->(m:Drug) "
                f"RETURN m.name AS drug, d.name AS disease")
    if cat == "exam":
        return (f"MATCH (d:Disease {{name:'{dis}'}})-[:REQUIRES_EXAM]->(e:Exam) "
                f"RETURN e.name AS exam, d.name AS disease")
    if cat == "department":
        return (f"MATCH (d:Disease {{name:'{dis}'}})-[:BELONGS_TO]->(p:Department) "
                f"RETURN p.name AS department, d.name AS disease")
    if cat == "complication":
        return (f"MATCH (d:Disease {{name:'{dis}'}})-[:COMPLICATES]->(d2:Disease) "
                f"RETURN d2.name AS complication, d.name AS disease")
    if cat == "count":
        return "MATCH (d:Disease) RETURN COUNT(d) AS count"
    raise ValueError(cat)


SEEDS = [
    # 症状类(8)
    ("癫痫有哪些症状?", "symptom", "癫痫"),
    ("胃炎的症状有哪些?", "symptom", "胃炎"),
    ("肝硬化有什么症状?", "symptom", "肝硬化"),
    ("高血压会出现哪些症状?", "symptom", "高血压"),
    ("脂肪肝的症状是什么?", "symptom", "脂肪肝"),
    ("慢性胃炎有哪些症状?", "symptom", "慢性胃炎"),
    ("消化不良有什么症状?", "symptom", "消化不良"),
    ("肝炎有哪些症状?", "symptom", "肝炎"),
    # 药物类(8)
    ("高血压应该用什么药?", "drug", "高血压"),
    ("胃炎吃什么药?", "drug", "胃炎"),
    ("癫痫用什么药治疗?", "drug", "癫痫"),
    ("慢性胃炎可以用什么药?", "drug", "慢性胃炎"),
    ("脂肪肝吃什么药好?", "drug", "脂肪肝"),
    ("肝硬化用什么药物治疗?", "drug", "肝硬化"),
    ("乙肝大三阳怎么用药?", "drug", "乙肝大三阳"),
    ("胃溃疡吃什么药?", "drug", "胃溃疡"),
    # 检查类(8)
    ("乙肝小三阳可以做哪些检查?", "exam", "乙肝小三阳"),
    ("高血压需要做什么检查?", "exam", "高血压"),
    ("癫痫可以做什么检查?", "exam", "癫痫"),
    ("胃炎需要检查什么?", "exam", "胃炎"),
    ("乙肝需要做哪些检查?", "exam", "乙肝"),
    ("肝硬化要做哪些检查?", "exam", "肝硬化"),
    ("胃病需要做什么检查?", "exam", "胃病"),
    ("乙肝大三阳查什么?", "exam", "乙肝大三阳"),
    # 科室类(5)
    ("癫痫属于哪个科室?", "department", "癫痫"),
    ("胃炎属于什么科室?", "department", "胃炎"),
    ("肝硬化看什么科?", "department", "肝硬化"),
    ("高血压属于哪个科室?", "department", "高血压"),
    ("脂肪肝挂什么科?", "department", "脂肪肝"),
    # 并发症类(6)
    ("高血压有哪些并发症?", "complication", "高血压"),
    ("肝硬化有什么并发症?", "complication", "肝硬化"),
    ("脂肪肝的并发症有哪些?", "complication", "脂肪肝"),
    ("乙肝病毒携带者有哪些并发症?", "complication", "乙肝病毒携带者"),
    ("酒精性肝病有什么并发症?", "complication", "酒精性肝病"),
    ("慢性浅表性胃炎的并发症?", "complication", "慢性浅表性胃炎"),
    # 计数类(3)
    ("图中有多少种疾病?", "count", None),
    ("图中有多少个实体?", "count", None),
    ("图中有多少节点?", "count", None),
]


def main():
    env = load_env(os.path.join(ROOT, ".env"))
    r = TuGraphREST(env.get("TUGRAPH_BASE_URL"), env.get("TUGRAPH_USER"), env.get("TUGRAPH_PASSWORD"))
    r.login()

    rows, problems = [], []
    for question, cat, dis in SEEDS:
        cypher = G(question, cat, dis)
        try:
            result = r.cypher(GRAPH, cypher)
        except Exception as e:
            problems.append(f"{question}: 执行失败 {e}")
            continue
        if not result:
            problems.append(f"{question}: 结果为空")
            continue
        rows.append([question, cypher, cat])
        print(f"OK {cat:12s} {question} -> {len(result)} 行")

    print(f"\n种子 {len(rows)}/{len(SEEDS)} 条通过,问题 {len(problems)}")
    for p in problems:
        print("  ", p)

    out = os.path.join(ROOT, "outputs", "testset_seeds.csv")
    with open(out, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["question", "golden_cypher", "category"])
        w.writerows(rows)
    print(f"-> {out}")


if __name__ == "__main__":
    main()
