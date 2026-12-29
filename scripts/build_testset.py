"""测试集扩写(LLM 150 条)与校验。"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from cypher_guard import is_readonly  # noqa: E402
from llm_client import make_client_from_env  # noqa: E402
from tugraph_rest import TuGraphREST  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
GRAPH = "medical_2026"
OUT = os.path.join(ROOT, "outputs", "testset_150.csv")

# 候选疾病(边数≥2)
CANDIDATES = {
    "symptom": ["癫痫", "胃炎", "肝硬化", "慢性胃炎", "高血压", "脂肪肝", "肝病", "酒精性肝病",
                "消化不良", "胃病", "肝炎", "乙肝大三阳", "慢性肝炎", "丙型肝炎"],
    "drug": ["高血压", "胃炎", "慢性胃炎", "癫痫", "慢性浅表性胃炎", "糜烂性胃炎", "胃病",
             "脂肪肝", "肝硬化", "乙肝大三阳", "胃溃疡", "幽门螺杆菌感染", "乙型肝炎"],
    "exam": ["乙肝小三阳", "高血压", "乙肝大三阳", "乙型肝炎", "癫痫", "胃炎", "乙肝",
             "乙肝病毒携带者", "丙型病毒性肝炎", "乙型病毒性肝炎", "胃病", "肝硬化"],
    "department": ["癫痫", "胃炎", "肝硬化", "高血压", "脂肪肝", "脑出血", "脑梗", "贫血",
                   "颈椎病", "上消化道出血", "乙肝小三阳", "糖尿病", "感冒", "神经衰弱"],
    "complication": ["高血压", "肝硬化", "脂肪肝", "癫痫", "乙肝病毒携带者", "酒精性肝病",
                     "慢性浅表性胃炎", "乙型肝炎", "乙肝大三阳", "胃病"],
    "count": [],
}

SYSTEM = """你是 Text2Cypher 测试集构建助手。任务:为每条种子问题生成 3 条扩展问题,用于测试自然语言转 Cypher 系统。
规则:
1. 前 2 条为同义改写:保留同一实体,换问法(如"X有哪些症状?"→"X的症状表现有哪些?"),查询意图不变;
2. 第 3 条为换实体:同一查询类别,从给定候选疾病列表选另一个疾病,保留查询意图;
3. 每条扩展给出黄金 Cypher,与种子模板同构,实体名用 name 属性精确匹配,例如:
   MATCH (d:Disease {name:'癫痫'})-[:HAS_SYMPTOM]->(s:Symptom) RETURN s.name AS symptom, d.name AS disease
4. 输出 JSON 对象,格式 {"results": [{"seed_index": 0, "expansions": [{"question": "...", "golden_cypher": "...", "category": "..."}, ...]}, ...]},
   results 与输入种子一一对应。
5. 不得编造疾病名;换实体必须从候选列表中选。"""


def main():
    env = None
    from llm_client import load_env, LLMClient  # noqa: F401
    from json_utils import robust_parse  # noqa: F401
    env = load_env(os.path.join(ROOT, ".env"))
    client = make_client_from_env(os.path.join(ROOT, ".env"))
    r = TuGraphREST(env.get("TUGRAPH_BASE_URL"), env.get("TUGRAPH_USER"), env.get("TUGRAPH_PASSWORD"))
    r.login()

    with open(os.path.join(ROOT, "outputs", "testset_seeds.csv"), encoding="utf-8-sig", newline="") as f:
        seeds = list(csv.DictReader(f))

    expansions = []  # (question, golden, category, source_seed)
    raw_path = os.path.join(ROOT, "outputs", "testset_expansions_raw.json")
    done_chunks = set()
    if os.path.exists(raw_path):
        with open(raw_path, encoding="utf-8") as f:
            try:
                saved = json.load(f)
                expansions = [tuple(x) for x in saved.get("expansions", [])]
                done_chunks = set(saved.get("done_chunks", []))
                print(f"续跑:已加载 {len(expansions)} 条扩写,已完成批次 {sorted(done_chunks)}", flush=True)
            except json.JSONDecodeError:
                pass

    def _save_raw():
        with open(raw_path, "w", encoding="utf-8") as f:
            json.dump({"expansions": [list(x) for x in expansions],
                       "done_chunks": sorted(done_chunks)}, f, ensure_ascii=False)

    chunks = [seeds[i:i + 5] for i in range(0, len(seeds), 5)]
    for ci, chunk in enumerate(chunks):
        if ci in done_chunks:
            continue
        body_parts = []
        for si, s in enumerate(chunk):
            cands = CANDIDATES.get(s["category"], [])
            body_parts.append(
                f"[{si}] 种子问题:{s['question']}\n类别:{s['category']}\n"
                f"种子黄金Cypher:{s['golden_cypher']}\n候选疾病:{','.join(cands)}")
        body = "\n\n".join(body_parts)
        from llm_client import LLMClient
        messages = [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"请处理以下种子,每个生成 3 条扩展:\n\n{body}"},
        ]
        raw = client.chat(messages, json_mode=True)
        obj = robust_parse(raw)
        print(f"批次 {ci + 1}/{len(chunks)} 解析{'OK' if isinstance(obj, dict) else '失败'}", flush=True)
        if not isinstance(obj, dict) or not isinstance(obj.get("results"), list):
            continue
        for si, res in enumerate(obj["results"]):
            if not isinstance(res, dict):
                continue
            seed = chunk[si] if si < len(chunk) else None
            for ex in res.get("expansions", []):
                if isinstance(ex, dict) and ex.get("question") and ex.get("golden_cypher"):
                    expansions.append((ex["question"].strip(), ex["golden_cypher"].strip(),
                                       ex.get("category") or (seed or {}).get("category", ""), seed))
        done_chunks.add(ci)
        _save_raw()

    print(f"扩写共 {len(expansions)} 条,开始校验", flush=True)
    valid = []
    problems = 0
    for q, cypher, cat, seed in expansions:
        if not is_readonly(cypher):
            problems += 1
            continue
        try:
            rows = r.cypher(GRAPH, cypher)
        except Exception:
            problems += 1
            continue
        if not rows:
            problems += 1
            continue
        valid.append((q, cypher, cat))

    final = [(s["question"], s["golden_cypher"], s["category"]) for s in seeds] + valid
    seen = set()
    deduped = []
    for q, cypher, cat in final:
        if q in seen:
            continue
        seen.add(q)
        deduped.append((q, cypher, cat))
    final = deduped

    if len(final) < 150:
        print(f"去重后 {len(final)} 条 <150,启动补写", flush=True)
        # 有效扩写不足 3 条的种子再补 4 条
        from collections import Counter as _Counter
        valid_qs = {q for q, _, _ in valid}
        per_seed = _Counter()
        for q, _cy, _cat, seed in expansions:
            if seed is not None and q in valid_qs:
                per_seed[seed["question"]] += 1
        thin_seeds = [s for s in seeds if per_seed[s["question"]] < 3][:8]
        body_parts = []
        for si, s in enumerate(thin_seeds):
            cands = CANDIDATES.get(s["category"], [])
            body_parts.append(
                f"[{si}] 种子问题:{s['question']}\n类别:{s['category']}\n"
                f"种子黄金Cypher:{s['golden_cypher']}\n候选疾病:{','.join(cands)}")
        body = "\n\n".join(body_parts)
        messages = [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"为以下种子各生成 4 条全新的扩展问题(与已有问法不得重复):\n\n{body}"},
        ]
        raw = client.chat(messages, json_mode=True)
        obj = robust_parse(raw)
        extra = []
        if isinstance(obj, dict) and isinstance(obj.get("results"), list):
            for si, res in enumerate(obj["results"]):
                seed = thin_seeds[si] if si < len(thin_seeds) else None
                if not isinstance(res, dict):
                    continue
                for ex in res.get("expansions", []):
                    if isinstance(ex, dict) and ex.get("question") and ex.get("golden_cypher"):
                        extra.append((ex["question"].strip(), ex["golden_cypher"].strip(),
                                      ex.get("category") or (seed or {}).get("category", "")))
        for q, cypher, cat in extra:
            if q in seen:
                continue
            if not is_readonly(cypher):
                continue
            try:
                if not r.cypher(GRAPH, cypher):
                    continue
            except Exception:
                continue
            seen.add(q)
            final.append((q, cypher, cat))

    final = final[:150]

    with open(OUT, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["question", "golden_cypher", "category"])
        w.writerows(final)
    from collections import Counter
    cats = Counter(c for _, _, c in final)
    print(f"无效扩写 {problems} 条;最终测试集 {len(final)} 条 -> {OUT}")
    print(f"类别分布: {dict(cats)}")


if __name__ == "__main__":
    main()
