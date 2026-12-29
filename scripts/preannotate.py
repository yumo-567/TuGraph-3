"""人工参考标注(gold):规则∪LLM 预标注 CSV 生成与读回。"""
import csv
import json
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
from data_io import load_qa_csv  # noqa: E402

ENTITY_TYPES = {"Disease", "Symptom", "Drug", "Exam"}
ALLOWED_REL = {"HAS_SYMPTOM", "USES_DRUG", "RECOMMENDS_EXAM", "BELONGS_TO", "COMPLICATES"}

BASE = os.path.dirname(__file__)
ROOT = os.path.join(BASE, "..")
GOLD_N = 200
GOLD_SEED = 42
CSV_COLUMNS = ["qa_id", "department", "ask", "entities_json", "relations_json", "人工修改备注"]


def _load_json_by_qa(path: str) -> dict[str, dict]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return {item["qa_id"]: item for item in data}


def _union_entities(rule_ents: list[dict], llm_ents: list[dict]) -> list[dict]:
    """按 (normalized, type) 并集合并。"""
    merged = {}
    for e in rule_ents + llm_ents:
        key = (e.get("normalized") or e["text"], e["type"])
        if key not in merged:
            merged[key] = {"text": e["text"], "type": e["type"],
                           "normalized": e.get("normalized") or e["text"]}
    return list(merged.values())


def _union_relations(rule_rels: list[dict], llm_rels: list[dict]) -> list[dict]:
    merged = {}
    for r in rule_rels + llm_rels:
        key = (r["head"], r["rel"], r["tail"])
        if key not in merged:
            merged[key] = {
                "head": r["head"], "head_type": r.get("head_type") or "Disease",
                "rel": r["rel"], "tail": r["tail"],
                "tail_type": r.get("tail_type") or "",
            }
    return list(merged.values())


def build_gold_csv(qa_clean_path: str, rule_dir: str, llm_dir: str,
                   out_path: str, n: int = GOLD_N, seed: int = GOLD_SEED) -> list[str]:
    """抽样 n 条 QA,规则∪LLM 预标注,写 CSV;返回被抽中的 qa_id 列表。"""
    qas = load_qa_csv(qa_clean_path)
    random.seed(seed)
    sampled = random.sample(qas, min(n, len(qas)))

    rule_ner = _load_json_by_qa(os.path.join(rule_dir, "rule_ner.json"))
    rule_re = _load_json_by_qa(os.path.join(rule_dir, "rule_re.json"))
    llm_ner = _load_json_by_qa(os.path.join(llm_dir, "llm_ner.json"))
    llm_re = _load_json_by_qa(os.path.join(llm_dir, "llm_re.json"))

    rows = []
    for qa in sampled:
        ents = _union_entities(
            rule_ner.get(qa["qa_id"], {}).get("entities", []),
            llm_ner.get(qa["qa_id"], {}).get("entities", []))
        rels = _union_relations(
            rule_re.get(qa["qa_id"], {}).get("relations", []),
            llm_re.get(qa["qa_id"], {}).get("relations", []))
        rows.append([
            qa["qa_id"], qa["department"], qa["ask"],
            json.dumps(ents, ensure_ascii=False),
            json.dumps(rels, ensure_ascii=False),
            "",
        ])

    with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(CSV_COLUMNS)
        w.writerows(rows)
    return [qa["qa_id"] for qa in sampled]


def load_gold(path: str) -> dict[str, dict]:
    """读回 gold CSV(容忍 BOM、列名首尾空格、引号内换行)。"""
    gold = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fieldmap = {k.strip(): k for k in (reader.fieldnames or [])}
        for row in reader:
            qa_id = (row.get(fieldmap.get("qa_id", "")) or "").strip()
            if not qa_id:
                continue
            entities, relations = [], []
            try:
                entities = json.loads(row.get(fieldmap.get("entities_json", "")) or "[]")
            except json.JSONDecodeError:
                pass
            try:
                relations = json.loads(row.get(fieldmap.get("relations_json", "")) or "[]")
            except json.JSONDecodeError:
                pass
            gold[qa_id] = {
                "qa_id": qa_id,
                "department": (row.get(fieldmap.get("department", "")) or "").strip(),
                "ask": (row.get(fieldmap.get("ask", "")) or "").strip(),
                "entities": entities,
                "relations": relations,
            }
    return gold


def verify_gold(path: str) -> tuple[int, list[str]]:
    """校验:JSON 可解析、类型白名单、行数完整;返回 (条数, 问题列表)。"""
    gold = load_gold(path)
    problems = []

    # 原始单元格级校验:非空但 JSON 不可解析 → 报错
    with open(path, encoding="utf-8-sig", newline="") as f:
        raw_rows = list(csv.DictReader(f))
    for row in raw_rows:
        qa_id = (row.get("qa_id") or "").strip()
        if not qa_id:
            problems.append("存在空 qa_id 的行")
            continue
        for col in ("entities_json", "relations_json"):
            cell = (row.get(col) or "").strip()
            if cell and cell != "[]":
                try:
                    json.loads(cell)
                except json.JSONDecodeError as e:
                    problems.append(f"{qa_id}: {col} 非合法 JSON({e})")
                    break

    for qa_id, g in gold.items():
        for e in g["entities"]:
            if not isinstance(e, dict) or e.get("type") not in ENTITY_TYPES or not e.get("text"):
                problems.append(f"{qa_id}: 实体格式/类型错误 {e}")
        for r in g["relations"]:
            if not isinstance(r, dict) or r.get("rel") not in ALLOWED_REL:
                problems.append(f"{qa_id}: 关系类型错误 {r}")
    return len(gold), problems


if __name__ == "__main__":
    out = os.path.join(ROOT, "outputs", "gold_200.csv")
    ids = build_gold_csv(os.path.join(ROOT, "outputs", "qa_clean.csv"),
                         os.path.join(ROOT, "outputs"),
                         os.path.join(ROOT, "outputs"), out)
    n, problems = verify_gold(out)
    from collections import Counter
    types = Counter(e["type"] for g in load_gold(out).values() for e in g["entities"])
    print(f"抽中 {len(ids)} 条 -> {out}")
    print(f"校验: {n} 条, 问题 {len(problems)}")
    print(f"实体类型分布: {dict(types)}")
