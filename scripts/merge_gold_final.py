"""合并两批复核为 gold_200_final.csv。"""
import csv
import json
import os

ROOT = os.path.dirname(__file__)
OUT_DIR = os.path.join(ROOT, "..", "outputs")

with open(os.path.join(OUT_DIR, "gold_review_done.json"), encoding="utf-8") as f:
    done = json.load(f)
with open(os.path.join(OUT_DIR, "gold_review_missing_corrected.json"), encoding="utf-8") as f:
    missing = json.load(f)

merged = {c["qa_id"]: c for c in done + missing}
print(f"合并 {len(merged)} 条")

from data_io import load_qa_csv  # noqa: E402
qas = {q["qa_id"]: q for q in load_qa_csv(os.path.join(OUT_DIR, "qa_clean.csv"))}

ENT_TYPES = {"Disease", "Symptom", "Drug", "Exam"}
REL_TYPES = {"HAS_SYMPTOM", "USES_DRUG", "RECOMMENDS_EXAM", "BELONGS_TO", "COMPLICATES"}
problems = []
for qa_id, c in merged.items():
    names = {e["normalized"] for e in c["entities"]}
    for e in c["entities"]:
        if e["type"] not in ENT_TYPES or not e["text"]:
            problems.append(f"{qa_id} 实体类型错: {e}")
    for r in c["relations"]:
        if r["rel"] not in REL_TYPES:
            problems.append(f"{qa_id} 关系类型错: {r}")
            continue
        if r["head"] not in names:
            problems.append(f"{qa_id} 关系头不在实体: {r}")
        if r["rel"] != "BELONGS_TO" and r["tail"] not in names:
            problems.append(f"{qa_id} 关系尾不在实体: {r}")
print(f"校验问题: {len(problems)}")
for p in problems[:10]:
    print(" ", p)

rows = []
for qa_id in sorted(merged):
    c = merged[qa_id]
    q = qas[qa_id]
    rows.append([qa_id, q["department"], q["ask"],
                 json.dumps(c["entities"], ensure_ascii=False),
                 json.dumps(c["relations"], ensure_ascii=False), ""])

out = os.path.join(OUT_DIR, "gold_200_final.csv")
with open(out, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["qa_id", "department", "ask", "entities_json", "relations_json", "人工修改备注"])
    w.writerows(rows)
print(f"-> {out}")

from collections import Counter
types = Counter(e["type"] for c in merged.values() for e in c["entities"])
rels = Counter(r["rel"] for c in merged.values() for r in c["relations"])
print(f"实体类型: {dict(types)}")
print(f"关系类型: {dict(rels)}")
