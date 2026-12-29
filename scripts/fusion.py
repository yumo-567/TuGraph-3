"""实体/关系 → 节点/边:规范化、去重、证据保留。"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from dictionary import TYPES, load_dicts, normalize  # noqa: E402

REL_MAP = {"RECOMMENDS_EXAM": "REQUIRES_EXAM"}

# 过泛实体名,融合时丢弃
GENERIC_BLOCK = {"检查", "医学检查", "医院", "医生", "患者", "病人", "症状", "疾病",
                 "药物", "药品", "治疗", "手术", "复查", "体检", "就诊", "咨询",
                 "并发症", "后遗症"}


def _canon(name: str, typ: str, dicts: dict) -> str:
    if typ in TYPES:
        return normalize(name, typ, dicts)
    return name


def _canon_exam(name: str, dicts: dict) -> str:
    """检查类收敛:核磁家族归一,去'检查'后缀。"""
    if "磁共振" in name or "核磁" in name:
        return "核磁共振"
    if name.endswith("检查") and name[:-2] in dicts.get("Exam", {}):
        return name[:-2]
    return name


def fuse(entities_per_qa: list[list[dict]], relations_per_qa: list[list[dict]],
         qas: list[dict], dicts: dict | None = None) -> tuple[list[dict], list[dict]]:
    """返回 (nodes, edges)。"""
    if dicts is None:
        dicts = load_dicts(os.path.join(os.path.dirname(__file__), "..", "data", "dicts"))

    node_map: dict[tuple, dict] = {}
    edge_map: dict[tuple, dict] = {}

    def add_node(label, name, qa_id, evidence=""):
        key = (label, name)
        if key not in node_map:
            node_map[key] = {"label": label, "name": name, "description": "",
                             "qa_ids": [], "evidence": []}
        n = node_map[key]
        if qa_id and qa_id not in n["qa_ids"]:
            n["qa_ids"].append(qa_id)
        if evidence and evidence not in n["evidence"]:
            n["evidence"].append(evidence[:200])

    def add_edge(src_label, src_name, rel, dst_label, dst_name, qa_id, evidence, scope):
        rel = REL_MAP.get(rel, rel)
        key = (src_label, src_name, rel, dst_label, dst_name)
        if key not in edge_map:
            edge_map[key] = {"src_label": src_label, "src_name": src_name, "rel": rel,
                             "dst_label": dst_label, "dst_name": dst_name,
                             "qa_ids": [], "evidence": [], "scope": scope}
        e = edge_map[key]
        if qa_id and qa_id not in e["qa_ids"]:
            e["qa_ids"].append(qa_id)
        if evidence and evidence not in e["evidence"]:
            e["evidence"].append(evidence[:200])

    for qa, ents in zip(qas, entities_per_qa):
        for ent in ents:
            label = ent["type"]
            name = _canon(ent.get("normalized") or ent["text"], label, dicts)
            if label == "Exam":
                name = _canon_exam(name, dicts)
            if name in GENERIC_BLOCK:
                continue
            add_node(label, name, qa["qa_id"])
        dept = (qa.get("department") or "").strip()
        if dept:
            add_node("Department", dept, qa["qa_id"])

    for qa, rels in zip(qas, relations_per_qa):
        for r in rels:
            head = _canon(r.get("head") or "", r.get("head_type") or "Disease", dicts)
            tail = _canon(r.get("tail") or "", r.get("tail_type") or "", dicts)
            if (r.get("tail_type") or "") == "Exam":
                tail = _canon_exam(tail, dicts)
            if not head or not tail:
                continue
            if head in GENERIC_BLOCK or tail in GENERIC_BLOCK:
                continue
            add_edge(r.get("head_type") or "Disease", head, r["rel"],
                     r.get("tail_type") or "", tail, qa["qa_id"],
                     r.get("evidence") or "", r.get("scope") or "case_specific")

    return list(node_map.values()), list(edge_map.values())


def write_nodes_edges(nodes: list[dict], edges: list[dict], out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "nodes.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["label", "name", "description", "qa_ids", "evidence"])
        for n in nodes:
            desc = n["description"] or f"提及于 {len(n['qa_ids'])} 条问答"
            w.writerow([n["label"], n["name"], desc,
                        json.dumps(n["qa_ids"], ensure_ascii=False),
                        json.dumps(n["evidence"], ensure_ascii=False)])
    with open(os.path.join(out_dir, "edges.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["src_label", "src_name", "rel", "dst_label", "dst_name",
                    "qa_ids", "evidence", "scope"])
        for e in edges:
            w.writerow([e["src_label"], e["src_name"], e["rel"],
                        e["dst_label"], e["dst_name"],
                        json.dumps(e["qa_ids"], ensure_ascii=False),
                        json.dumps(e["evidence"], ensure_ascii=False),
                        e["scope"]])
