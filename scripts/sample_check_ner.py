"""规则 NER 小样本抽查。"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from data_io import load_qa_csv  # noqa: E402
from dictionary import load_dicts  # noqa: E402
from rule_ner import extract_entities_rule  # noqa: E402

BASE = os.path.dirname(__file__)
dicts = load_dicts(os.path.join(BASE, "..", "data", "dicts"))
qas = load_qa_csv(os.path.join(BASE, "..", "outputs", "qa_clean.csv"))

lines = []
for qa in qas[:20]:
    es = extract_entities_rule(qa["ask"], dicts)
    ents = ", ".join(f"{e['text']}/{e['type']}" for e in es[:8]) or "(无)"
    lines.append(f"{qa['qa_id']} [{qa['department']}] {qa['title'][:22]} -> {ents}")

out = os.path.join(BASE, "..", "outputs", "ner_rule_sample.txt")
with open(out, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print(f"抽查样本 -> {out}")
print("\n".join(lines[:8]))
