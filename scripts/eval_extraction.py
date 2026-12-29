"""规则 vs LLM 抽取评价。"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from metrics import compute_prf  # noqa: E402
from preannotate import load_gold  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")


def _load_by_qa(path):
    with open(path, encoding="utf-8") as f:
        return {item["qa_id"]: item for item in json.load(f)}


def _ent_tuples(item):
    return [(e.get("normalized") or e["text"], e["type"]) for e in item.get("entities", [])]


def _rel_tuples(item):
    return [(r["head"], r["rel"], r["tail"]) for r in item.get("relations", [])]


def _fmt(name, r):
    return (f"{name}: P={r['P']} R={r['R']} F1={r['F1']} "
            f"(TP={r['TP']} FP={r['FP']} FN={r['FN']})")


def main():
    gold = load_gold(os.path.join(ROOT, "outputs", "gold_200_final.csv"))
    rule_ner = _load_by_qa(os.path.join(ROOT, "outputs", "rule_ner.json"))
    rule_re = _load_by_qa(os.path.join(ROOT, "outputs", "rule_re.json"))
    llm_ner = _load_by_qa(os.path.join(ROOT, "outputs", "llm_ner.json"))
    llm_re = _load_by_qa(os.path.join(ROOT, "outputs", "llm_re.json"))

    ner_lines = ["实体抽取评价(规则 vs LLM, 对比人工参考标注)\n"]
    re_lines = ["关系抽取评价(规则 vs LLM, 对比人工参考标注)\n"]
    for method, src_ner, src_re in (("规则", rule_ner, rule_re), ("LLM", llm_ner, llm_re)):
        pred_e, gold_e, pred_r, gold_r = [], [], [], []
        for qa_id, g in gold.items():
            pred_e.extend(_ent_tuples(src_ner.get(qa_id, {})))
            gold_e.extend(_ent_tuples(g))
            pred_r.extend(_rel_tuples(src_re.get(qa_id, {})))
            gold_r.extend(_rel_tuples(g))
        ner_lines.append(_fmt(method, compute_prf(pred_e, gold_e, lambda a, b: a == b)))
        re_lines.append(_fmt(method, compute_prf(pred_r, gold_r, lambda a, b: a == b)))

    out_dir = os.path.join(ROOT, "outputs")
    for name, lines in (("eval_ner.txt", ner_lines), ("eval_re.txt", re_lines)):
        path = os.path.join(out_dir, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        print(f"-> {path}")
    print("\n".join(ner_lines))
    print("\n".join(re_lines))


if __name__ == "__main__":
    main()
