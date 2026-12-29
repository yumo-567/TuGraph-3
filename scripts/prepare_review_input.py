"""把 gold 预标注与 QA 文本合并成一个复核工作文件。"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from data_io import load_qa_csv  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")

qas = {q["qa_id"]: q for q in load_qa_csv(os.path.join(ROOT, "outputs", "qa_clean.csv"))}

items = []
with open(os.path.join(ROOT, "outputs", "gold_200.csv"), encoding="utf-8-sig", newline="") as f:
    for row in csv.DictReader(f):
        q = qas[row["qa_id"]]
        items.append({
            "qa_id": row["qa_id"],
            "department": row["department"],
            "title": q["title"],
            "ask": q["ask"],
            "answer": q["answer"],
            "pre_entities": json.loads(row["entities_json"]),
            "pre_relations": json.loads(row["relations_json"]),
        })

out = os.path.join(ROOT, "outputs", "gold_review_input.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(items, f, ensure_ascii=False, indent=1)
print(f"{len(items)} 条 -> {out}")
