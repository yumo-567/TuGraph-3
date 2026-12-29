"""清理 llm_ner/llm_re 中的空条目。"""
import json
import os

ROOT = os.path.join(os.path.dirname(__file__), "..", "outputs")

for name in ("llm_ner.json", "llm_re.json"):
    path = os.path.join(ROOT, name)
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    key = "entities" if name.startswith("llm_ner") else "relations"
    empty_ids = [item["qa_id"] for item in data if not item.get(key)]
    kept = [item for item in data if item.get(key)]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(kept, f, ensure_ascii=False, indent=1)
    print(f"{name}: 移除 {len(empty_ids)} 条空条目 -> {empty_ids[:10]}")
