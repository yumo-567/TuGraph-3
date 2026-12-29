"""图谱质量检查:计数一致性、分类统计、示例查询、多维度质量评分。"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from llm_client import load_env  # noqa: E402
from tugraph_rest import TuGraphREST  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
GRAPH = "medical_2026"
NODE_LABELS = ["Disease", "Symptom", "Drug", "Exam", "Department"]
REL_LABELS = ["HAS_SYMPTOM", "USES_DRUG", "REQUIRES_EXAM", "BELONGS_TO", "COMPLICATES"]


def _count(r, cypher):
    rows = r.cypher(GRAPH, cypher)
    return int(list(rows[0].values())[0]) if rows else 0


def main():
    env = load_env(os.path.join(ROOT, ".env"))
    r = TuGraphREST(env.get("TUGRAPH_BASE_URL", "http://127.0.0.1:7070"),
                    env.get("TUGRAPH_USER", "admin"),
                    env.get("TUGRAPH_PASSWORD", ""))
    r.login()

    with open(os.path.join(ROOT, "outputs", "nodes.csv"), encoding="utf-8", newline="") as f:
        csv_nodes = sum(1 for _ in f) - 1
    with open(os.path.join(ROOT, "outputs", "edges.csv"), encoding="utf-8", newline="") as f:
        csv_edges = sum(1 for _ in f) - 1

    db_nodes = _count(r, "MATCH (n) RETURN COUNT(n)")
    db_edges = _count(r, "MATCH ()-[e]->() RETURN COUNT(e)")

    # 预期边数 = CSV 边数 − 约束过滤数(与 import_graph 同口径)
    import csv as _csv
    constraint_map = {("Disease", "HAS_SYMPTOM", "Symptom"),
                      ("Disease", "USES_DRUG", "Drug"),
                      ("Disease", "REQUIRES_EXAM", "Exam"),
                      ("Disease", "BELONGS_TO", "Department"),
                      ("Disease", "COMPLICATES", "Disease")}
    csv_rows = []
    with open(os.path.join(ROOT, "outputs", "edges.csv"), encoding="utf-8", newline="") as f:
        csv_rows = list(_csv.DictReader(f))
    node_set = set()
    with open(os.path.join(ROOT, "outputs", "nodes.csv"), encoding="utf-8", newline="") as f:
        for row in _csv.DictReader(f):
            node_set.add((row["label"], row["name"]))
    filtered = sum(1 for e in csv_rows
                   if (e["src_label"], e["rel"], e["dst_label"]) not in constraint_map
                   or (e["src_label"], e["src_name"]) not in node_set
                   or (e["dst_label"], e["dst_name"]) not in node_set)
    expected_edges = csv_edges - filtered

    lines = [f"节点: CSV {csv_nodes} / 库 {db_nodes} {'一致' if csv_nodes == db_nodes else '不一致!'}",
             f"边:   CSV {csv_edges} / 库 {db_edges} "
             f"({'一致' if csv_edges - filtered == db_edges else '不一致!'};"
             f" 约束过滤 {filtered} 条, 预期 {expected_edges})"]
    for label in NODE_LABELS:
        n = _count(r, f"MATCH (n:{label}) RETURN COUNT(n)")
        lines.append(f"节点 {label}: {n}")
    for rel in REL_LABELS:
        n = _count(r, f"MATCH ()-[e:{rel}]->() RETURN COUNT(e)")
        lines.append(f"关系 {rel}: {n}")

    # 示例查询(动态挑一个有 HAS_SYMPTOM 边的疾病展示)
    demo_src = r.cypher(GRAPH, "MATCH (d:Disease)-[:HAS_SYMPTOM]->(s:Symptom) "
                                "RETURN d.name LIMIT 1")
    if demo_src:
        demo_name = list(demo_src[0].values())[0]
        demo = r.cypher(GRAPH, f"MATCH (d:Disease {{name:'{demo_name}'}})"
                               f"-[:HAS_SYMPTOM]->(s:Symptom) RETURN s.name LIMIT 10")
        lines.append(f"示例查询 {demo_name}→症状: {[row.get('s.name') for row in demo]}")
    else:
        lines.append("示例查询: 无 HAS_SYMPTOM 边")

    # 孤立疾病(CSV 口径:无任何出/入边的 Disease)
    edge_src = set()
    edge_dst = set()
    import csv as _csv
    with open(os.path.join(ROOT, "outputs", "edges.csv"), encoding="utf-8", newline="") as f:
        for row in _csv.DictReader(f):
            edge_src.add((row["src_label"], row["src_name"]))
            edge_dst.add((row["dst_label"], row["dst_name"]))
    node_names = set()
    with open(os.path.join(ROOT, "outputs", "nodes.csv"), encoding="utf-8", newline="") as f:
        for row in _csv.DictReader(f):
            node_names.add((row["label"], row["name"]))
    orphan = sum(1 for n in node_names
                 if n[0] == "Disease" and n not in edge_src and n not in edge_dst)
    lines.append(f"孤立 Disease: {orphan}")

    # 证据保留率(CSV 口径:evidence 非空的边占比)
    with_ev = 0
    with open(os.path.join(ROOT, "outputs", "edges.csv"), encoding="utf-8", newline="") as f:
        for row in _csv.DictReader(f):
            if row["evidence"] and row["evidence"] not in ("[]",):
                with_ev += 1
    ev_rate = with_ev / csv_edges if csv_edges else 0
    lines.append(f"证据保留率: {ev_rate:.1%} ({with_ev}/{csv_edges})")

    # 规范化残留检测(CSV 口径)
    pattern_pairs = [("测量血压", "血压测定"), ("核磁", "核磁共振")]
    node_set = {n[1] for n in node_names}
    for a, b in pattern_pairs:
        ca = sum(1 for n in node_set if n.startswith(a) and n != b)
        cb = sum(1 for n in node_set if n == b)
        lines.append(f"规范化残留 {a}({ca}) vs {b}({cb}): {'需处理!' if ca > 0 and cb > 0 else '正常'}")

    # 节点属性缺失率(CSV 口径:description 为空)
    no_desc = 0
    with open(os.path.join(ROOT, "outputs", "nodes.csv"), encoding="utf-8", newline="") as f:
        for row in _csv.DictReader(f):
            if not row["description"]:
                no_desc += 1
    lines.append(f"description 缺失率: {no_desc / csv_nodes if csv_nodes else 0:.1%} ({no_desc}/{csv_nodes})")

    out = os.path.join(ROOT, "outputs", "graph_stats.txt")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"-> {out}")


if __name__ == "__main__":
    main()
