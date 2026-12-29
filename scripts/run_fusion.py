"""融合入口:LLM 抽取(主图数据)+ 规则结果备用 → outputs/nodes.csv、edges.csv。"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from data_io import load_qa_csv  # noqa: E402
from fusion import fuse, write_nodes_edges  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")


def _load_by_qa(path):
    with open(path, encoding="utf-8") as f:
        return {item["qa_id"]: item for item in json.load(f)}


def main(source: str = "llm"):
    qas = load_qa_csv(os.path.join(ROOT, "outputs", "qa_clean.csv"))
    ner = _load_by_qa(os.path.join(ROOT, "outputs", f"{source}_ner.json"))
    re_ = _load_by_qa(os.path.join(ROOT, "outputs", f"{source}_re.json"))

    entities_per_qa = [ner.get(q["qa_id"], {}).get("entities", []) for q in qas]
    relations_per_qa = [re_.get(q["qa_id"], {}).get("relations", []) for q in qas]

    # 科室关系由语料字段确定性生成,头实体取自 LLM 实体(与节点名同源,避免端点失配)
    n_belongs = 0
    for i, q in enumerate(qas):
        seen = set()
        belongs = []
        for e in entities_per_qa[i]:
            if e["type"] != "Disease":
                continue
            name = e.get("normalized") or e["text"]
            if name in seen:
                continue
            seen.add(name)
            belongs.append({
                "head": name, "head_type": "Disease", "rel": "BELONGS_TO",
                "tail": q["department"], "tail_type": "Department",
                "evidence": f"语料科室字段: {q['department']}",
                "scope": "case_specific",
            })
        relations_per_qa[i] = relations_per_qa[i] + belongs
        n_belongs += len(belongs)
    print(f"生成 BELONGS_TO {n_belongs} 条")

    nodes, edges = fuse(entities_per_qa, relations_per_qa, qas)
    write_nodes_edges(nodes, edges, os.path.join(ROOT, "outputs"))

    from collections import Counter
    labels = Counter(n["label"] for n in nodes)
    rels = Counter(e["rel"] for e in edges)
    print(f"来源 {source}: 节点 {len(nodes)} / 边 {len(edges)}")
    print(f"节点类型: {dict(labels)}")
    print(f"关系类型: {dict(rels)}")


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "llm"
    main(src)
