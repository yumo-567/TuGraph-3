"""生成 30 条人工抽验单。"""
import csv
import json
import os
import random

ROOT = os.path.dirname(__file__)
OUT_DIR = os.path.join(ROOT, "..", "outputs")

with open(os.path.join(OUT_DIR, "gold_200_final.csv"), encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

random.seed(7)
sample = random.sample(rows, 30)

TYPE_CN = {"Disease": "疾病", "Symptom": "症状", "Drug": "药物", "Exam": "检查"}
REL_CN = {"HAS_SYMPTOM": "有症状", "USES_DRUG": "用药物", "RECOMMENDS_EXAM": "建议检查",
          "BELONGS_TO": "属科室", "COMPLICATES": "并发"}

lines = []
lines.append("人工抽验单(gold_200_final 中随机 30 条)")
lines.append("方法:逐条核对——实体/关系是否与问答原文相符;错的划掉,漏的补上。")
lines.append("确认无误后,整列标 ✔;有修改请在行尾写修改内容。")
lines.append("=" * 60)
for i, row in enumerate(sample, 1):
    ents = json.loads(row["entities_json"])
    rels = json.loads(row["relations_json"])
    lines.append(f"\n[{i}] {row['qa_id']} [{row['department']}]")
    lines.append(f"问: {row['ask'][:90]}")
    lines.append(f"实体({len(ents)}): " + " | ".join(
        f"{e['text']}={e['normalized']}({TYPE_CN.get(e['type'], e['type'])})" for e in ents))
    lines.append(f"关系({len(rels)}): " + " | ".join(
        f"{r['head']}→{REL_CN.get(r['rel'], r['rel'])}→{r['tail']}" for r in rels))
    lines.append("✔ / 修改: ")

out = os.path.join(OUT_DIR, "spotcheck_30.txt")
with open(out, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print(f"抽验单 -> {out}")
