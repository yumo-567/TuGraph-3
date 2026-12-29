"""规则抽取全量入口:产物 outputs/rule_ner.json、rule_re.json(与 LLM 产物同构)。"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from data_io import load_qa_csv  # noqa: E402
from dictionary import load_dicts  # noqa: E402
from rule_ner import extract_entities_rule  # noqa: E402
from rule_re import extract_relations_rule  # noqa: E402

BASE = os.path.dirname(__file__)
ROOT = os.path.join(BASE, "..")

# 与 LLM 抽取口径一致:实体从 ask+answer 合并文本抽取
def _full_text(qa):
    return f"{qa['ask']}\n{qa['answer']}"


def main():
    qas = load_qa_csv(os.path.join(ROOT, "outputs", "qa_clean.csv"))
    dicts = load_dicts(os.path.join(ROOT, "data", "dicts"))

    ner_payload, re_payload = [], []
    for qa in qas:
        ents = extract_entities_rule(_full_text(qa), dicts)
        rels = extract_relations_rule(qa, ents)
        ner_payload.append({"qa_id": qa["qa_id"], "department": qa["department"],
                            "entities": ents})
        re_payload.append({"qa_id": qa["qa_id"], "relations": rels})

    out_dir = os.path.join(ROOT, "outputs")
    with open(os.path.join(out_dir, "rule_ner.json"), "w", encoding="utf-8") as f:
        json.dump(ner_payload, f, ensure_ascii=False, indent=1)
    with open(os.path.join(out_dir, "rule_re.json"), "w", encoding="utf-8") as f:
        json.dump(re_payload, f, ensure_ascii=False, indent=1)

    n_ent = sum(len(p["entities"]) for p in ner_payload)
    n_rel = sum(len(p["relations"]) for p in re_payload)
    print(f"规则抽取: {len(qas)} 条 → 实体 {n_ent} 个 / 关系 {n_rel} 条")


if __name__ == "__main__":
    main()
