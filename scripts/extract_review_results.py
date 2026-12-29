"""提取复核结果,落盘成功与缺失条目。"""
import json
import os

ROOT = r"C:\Users\20536\tugraph-local\exp3"
OUT_FILE = r"C:\Users\20536\AppData\Local\Temp\claude\f14e383c856c5c5c\6d372f24-f5ab-4b76-a064-637a2d07f778\tasks\w5g3g21tr.output"

with open(OUT_FILE, encoding="utf-8") as f:
    blob = json.load(f)

result = blob.get("result") or []
all_corrected = []
for part in result:
    if isinstance(part, dict) and isinstance(part.get("corrected"), list):
        all_corrected.extend(part["corrected"])

done_ids = {c["qa_id"] for c in all_corrected}
print(f"成功代理产出: {len(all_corrected)} 条,覆盖 {len(done_ids)} 个 qa_id")

with open(os.path.join(ROOT, "outputs", "gold_review_done.json"), "w", encoding="utf-8") as f:
    json.dump(all_corrected, f, ensure_ascii=False, indent=1)

with open(os.path.join(ROOT, "outputs", "gold_review_input.json"), encoding="utf-8") as f:
    items = json.load(f)
missing = [it for it in items if it["qa_id"] not in done_ids]
print(f"缺失: {len(missing)} 条")
with open(os.path.join(ROOT, "outputs", "gold_review_missing.json"), "w", encoding="utf-8") as f:
    json.dump(missing, f, ensure_ascii=False, indent=1)
