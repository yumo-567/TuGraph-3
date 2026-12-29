import csv
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..")

with open(os.path.join(ROOT, "outputs", "testset_150.csv"), encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

# 已知疾病名以图谱节点为准
diseases = set()
with open(os.path.join(ROOT, "outputs", "nodes.csv"), encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f):
        if row["label"] == "Disease":
            diseases.add(row["name"])
diseases = sorted(diseases, key=len, reverse=True)

problems = []
seen_q = set()
for r in rows:
    if r["question"] in seen_q:
        problems.append(f"重复问题: {r['question']}")
    seen_q.add(r["question"])
    if r["category"] == "count":
        continue
    # 问题中的疾病名应出现在黄金 Cypher 中
    q_diseases = [d for d in diseases if d in r["question"]]
    if not q_diseases:
        problems.append(f"问题无已知疾病名: {r['question'][:40]}")
        continue
    for d in q_diseases:
        if d not in r["golden_cypher"]:
            problems.append(f"黄金未含疾病 '{d}': {r['question'][:40]}")

print(f"检查 {len(rows)} 条,问题 {len(problems)} 条")
for p in problems[:12]:
    print(" ", p)

from collections import defaultdict
by_cat = defaultdict(list)
for r in rows:
    by_cat[r["category"]].append(r)
out = []
for cat, items in by_cat.items():
    out.append(f"\n===== {cat} =====")
    for r in items[:3]:
        out.append(f"问: {r['question']}")
        out.append(f"黄金: {r['golden_cypher'][:100]}")
path = os.path.join(ROOT, "outputs", "testset_sample.txt")
with open(path, "w", encoding="utf-8") as f:
    f.write("\n".join(out) + "\n")
print(f"抽样 -> {path}")
