"""LLM 抽取入口(可续跑):--limit N 控制条数;每批完成即落盘,中断后重跑自动跳过已完成 QA。"""
import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(__file__))
from data_io import load_qa_csv  # noqa: E402
from llm_client import make_client_from_env  # noqa: E402
from llm_extract import run_ner_batch, run_re_batch  # noqa: E402

BASE = os.path.dirname(__file__)
ROOT = os.path.join(BASE, "..")


def _load_existing(path: str) -> dict[str, dict]:
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError:
            return {}
    return {item["qa_id"]: item for item in data}


def _save(path: str, items: dict[str, dict]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(list(items.values()), f, ensure_ascii=False, indent=1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=0, help="0=全量")
    ap.add_argument("--n-per-call", type=int, default=12)
    ap.add_argument("--workers", type=int, default=3, help="并发批数(1=串行)")
    args = ap.parse_args()

    qas = load_qa_csv(os.path.join(ROOT, "outputs", "qa_clean.csv"))
    if args.limit:
        qas = qas[:args.limit]
    client = make_client_from_env(os.path.join(ROOT, ".env"))
    print(f"模型 {client.model} | 目标 {len(qas)} 条 | 每批 {args.n_per_call} 条", flush=True)

    out_dir = os.path.join(ROOT, "outputs")
    ner_path = os.path.join(out_dir, "llm_ner.json")
    re_path = os.path.join(out_dir, "llm_re.json")

    # ---- NER ----
    ner_done = _load_existing(ner_path)
    pending_ner = [(i, q) for i, q in enumerate(qas) if q["qa_id"] not in ner_done]
    shown_total = len(qas)
    shown_done = min(len(ner_done), shown_total)
    print(f"NER 已完成 {shown_done}/{shown_total},待处理 {len(pending_ner)}", flush=True)

    def _ner_task(chunk):
        chunk_qas = [q for _, q in chunk]
        results, d, failed = run_ner_batch(chunk_qas, client, n_per_call=args.n_per_call)
        return chunk, results, d, failed

    dropped = []
    failed_all = set()
    batches = [pending_ner[i:i + args.n_per_call]
               for i in range(0, len(pending_ner), args.n_per_call)]
    if args.workers > 1 and batches:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            for chunk, results, d, failed in pool.map(_ner_task, batches):
                dropped.extend(d)
                failed_all.update(failed)
                for (idx, qa), ents in zip(chunk, results):
                    if qa["qa_id"] in failed:
                        continue  # 失败不落盘,续跑重试
                    ner_done[qa["qa_id"]] = {"qa_id": qa["qa_id"],
                                             "department": qa["department"],
                                             "entities": ents}
                _save(ner_path, ner_done)
                print(f"NER {len(ner_done)}/{len(qas)}", flush=True)
    else:
        for chunk in batches:
            chunk, results, d, failed = _ner_task(chunk)
            dropped.extend(d)
            failed_all.update(failed)
            for (idx, qa), ents in zip(chunk, results):
                if qa["qa_id"] in failed:
                    continue
                ner_done[qa["qa_id"]] = {"qa_id": qa["qa_id"],
                                         "department": qa["department"],
                                         "entities": ents}
            _save(ner_path, ner_done)
            print(f"NER {len(ner_done)}/{len(qas)}", flush=True)
    print(f"NER 完成,共 {len(ner_done)} 条,失败批次 {len(dropped)}", flush=True)

    # ---- RE ----
    re_done = _load_existing(re_path)
    # 实体按 qas 顺序对齐
    entities_per_qa = [ner_done.get(q["qa_id"], {}).get("entities", []) for q in qas]
    pending_re = [(i, q) for i, q in enumerate(qas) if q["qa_id"] not in re_done]
    print(f"RE 已完成 {min(len(re_done), len(qas))}/{len(qas)},待处理 {len(pending_re)}", flush=True)

    def _re_task(chunk):
        chunk_qas = [q for _, q in chunk]
        chunk_ents = [entities_per_qa[i] for i, _ in chunk]
        results, d, failed = run_re_batch(chunk_qas, chunk_ents, client, n_per_call=args.n_per_call)
        return chunk, results, d, failed

    re_batches = [pending_re[i:i + args.n_per_call]
                  for i in range(0, len(pending_re), args.n_per_call)]
    if args.workers > 1 and re_batches:
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            for chunk, results, d, failed in pool.map(_re_task, re_batches):
                dropped.extend(d)
                failed_all.update(failed)
                for (idx, qa), rels in zip(chunk, results):
                    if qa["qa_id"] in failed:
                        continue
                    re_done[qa["qa_id"]] = {"qa_id": qa["qa_id"], "relations": rels}
                _save(re_path, re_done)
                print(f"RE {len(re_done)}/{len(qas)}", flush=True)
    else:
        for chunk in re_batches:
            chunk, results, d, failed = _re_task(chunk)
            dropped.extend(d)
            failed_all.update(failed)
            for (idx, qa), rels in zip(chunk, results):
                if qa["qa_id"] in failed:
                    continue
                re_done[qa["qa_id"]] = {"qa_id": qa["qa_id"], "relations": rels}
            _save(re_path, re_done)
            print(f"RE {len(re_done)}/{len(qas)}", flush=True)
    print(f"RE 完成,共 {len(re_done)} 条", flush=True)

    with open(os.path.join(out_dir, "llm_dropped.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(dropped))
        if failed_all:
            f.write("\n未完成 qa_ids(可续跑重试): " + ",".join(sorted(failed_all)) + "\n")

    n_ent = sum(len(v["entities"]) for v in ner_done.values())
    n_rel = sum(len(v["relations"]) for v in re_done.values())
    print(f"实体 {n_ent} 个 / 关系 {n_rel} 条 / 失败批次 {len(dropped)} / 未完成 {len(failed_all)} 条", flush=True)

    print("\n--- 前 5 条抽查 ---")
    for q in qas[:5]:
        ents = ner_done.get(q["qa_id"], {}).get("entities", [])
        rels = re_done.get(q["qa_id"], {}).get("relations", [])
        es = ", ".join(f"{e['text']}/{e['type']}" for e in ents) or "(无)"
        rs = ", ".join(f"{r['head']}-{r['rel']}->{r['tail']}" for r in rels) or "(无)"
        print(f"{q['qa_id']} {q['title'][:20]}\n  实体: {es}\n  关系: {rs}")


if __name__ == "__main__":
    main()
