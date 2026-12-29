"""图谱导入:Cypher 路线(建 Schema → 分批写节点 → 分批写边,线程池+重试)。"""
import csv
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(__file__))
from llm_client import load_env  # noqa: E402
from tugraph_rest import TuGraphREST  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
GRAPH = "medical_2026"

NODE_LABELS = ["Disease", "Symptom", "Drug", "Exam", "Department"]
EDGE_DEFS = [
    ("HAS_SYMPTOM", "Disease", "Symptom"),
    ("USES_DRUG", "Disease", "Drug"),
    ("REQUIRES_EXAM", "Disease", "Exam"),
    ("BELONGS_TO", "Disease", "Department"),
    ("COMPLICATES", "Disease", "Disease"),
]
NODE_BATCH = 50
EDGE_BATCH = 20
WORKERS = 8
RETRIES = 2


def make_batches(items, size):
    return [items[i:i + size] for i in range(0, len(items), size)]


def _label_sql(label):
    """Cypher 字符串字面量转义(单引号加倍)。"""
    return label.replace("'", "''")


def build_node_statement(batch):
    """一批节点 → 一条 CREATE 语句。"""
    parts = []
    for n in batch:
        name = _label_sql(n["name"])
        desc = _label_sql(n["description"] or "")
        parts.append(f"(:{n['label']} {{name:'{name}', description:'{desc}'}})")
    return "CREATE " + ",".join(parts)


def build_edge_statement(e):
    """单条边 → 一条语句(本版本不支持多 MATCH 串接)。"""
    s = _label_sql(e["src_name"])
    d = _label_sql(e["dst_name"])
    ev = _label_sql("; ".join(json.loads(e["evidence"])[:3]) if e["evidence"] else "")
    return (f"MATCH (a:{e['src_label']} {{name:'{s}'}}), (b:{e['dst_label']} {{name:'{d}'}}) "
            f"CREATE (a)-[:{e['rel']} {{evidence:'{ev}'}}]->(b)")


def _run_with_retry(r, script, errors, what):
    for attempt in range(RETRIES + 1):
        try:
            r.cypher(GRAPH, script)
            return
        except Exception as e:
            if attempt == RETRIES:
                errors.append(f"{what}: {e}\n{script[:120]}")
            else:
                import time
                time.sleep(2 * (attempt + 1))


def main():
    env = load_env(os.path.join(ROOT, ".env"))
    r = TuGraphREST(env.get("TUGRAPH_BASE_URL", "http://127.0.0.1:7070"),
                    env.get("TUGRAPH_USER", "admin"),
                    env.get("TUGRAPH_PASSWORD", ""))
    r.login()
    r.create_graph(GRAPH, "实验3-医疗知识图谱对话系统")

    # 建 Schema(已存在则跳过)
    for label in NODE_LABELS:
        sql = (f"CALL db.createVertexLabel('{label}', 'name', "
               f"'name', 'string', false, 'description', 'string', true)")
        try:
            r.cypher(GRAPH, sql)
            print(f"Schema: VertexLabel {label} 就绪")
        except Exception:
            print(f"Schema: VertexLabel {label} 已存在")
    for rel, src, dst in EDGE_DEFS:
        sql = (f"CALL db.createEdgeLabel('{rel}', '[[\"{src}\",\"{dst}\"]]', "
               f"'evidence', 'string', true)")
        try:
            r.cypher(GRAPH, sql)
            print(f"Schema: EdgeLabel {rel} 就绪")
        except Exception:
            print(f"Schema: EdgeLabel {rel} 已存在")

    # 清空旧数据(重跑幂等)
    try:
        r.cypher(GRAPH, "MATCH (n) DETACH DELETE n")
        print("已清空图数据")
    except Exception as e:
        print(f"清空跳过: {e}")

    nodes, edges = [], []
    with open(os.path.join(ROOT, "outputs", "nodes.csv"), encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            nodes.append(row)
    with open(os.path.join(ROOT, "outputs", "edges.csv"), encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            edges.append(row)
    print(f"待导入: 节点 {len(nodes)} / 边 {len(edges)}")

    errors = []
    node_batches = make_batches(nodes, NODE_BATCH)
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        list(pool.map(lambda b: _run_with_retry(r, build_node_statement(b), errors, f"节点批{b[0]['label']}"), node_batches))
    print(f"节点导入完成,失败 {len(errors)}")

    # 预过滤违规边(报告口径:过滤,非错误)
    constraint_map = {(src, rel, dst) for rel, src, dst in EDGE_DEFS}
    node_names = {(n["label"], n["name"]) for n in nodes}
    conform, filtered, endpoint_missing = [], 0, 0
    for e in edges:
        if (e["src_label"], e["rel"], e["dst_label"]) not in constraint_map:
            filtered += 1
            continue
        if ((e["src_label"], e["src_name"]) not in node_names
                or (e["dst_label"], e["dst_name"]) not in node_names):
            endpoint_missing += 1
            continue
        conform.append(e)
    print(f"边约束过滤 {filtered} 条,端点缺失 {endpoint_missing} 条(剩余 {len(conform)})")
    edges = conform

    edge_statements = [build_edge_statement(e) for e in edges]
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        list(pool.map(lambda st: _run_with_retry(r, st, errors, f"边{st[:50]}"), edge_statements))
    print(f"边导入完成,失败 {len(errors)}")

    with open(os.path.join(ROOT, "outputs", "import_errors.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(errors))


if __name__ == "__main__":
    main()
