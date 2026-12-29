"""LLM 实体与关系抽取(批量)+ 输出校验。"""
import json

from json_utils import robust_parse
from llm_client import LLMClient
from prompts_extract import (
    ENTITY_TYPES,
    NER_SYSTEM,
    RE_SYSTEM,
    build_ner_batch_user,
    build_re_batch_user,
)

ALLOWED_REL = {"HAS_SYMPTOM", "USES_DRUG", "RECOMMENDS_EXAM", "BELONGS_TO", "COMPLICATES"}


def qa_text(qa: dict) -> str:
    return f"问:{qa['ask']}\n答:{qa['answer']}"


def parse_entity_output(obj, text: str) -> list[dict]:
    """兼容 {"entities": [...]} 形式;type 白名单 + 原文出现校验;补 start/end。"""
    if not isinstance(obj, dict):
        return []
    ents = obj.get("entities")
    if not isinstance(ents, list):
        return []
    out = []
    for it in ents:
        if not isinstance(it, dict):
            continue
        t = (it.get("text") or "").strip()
        typ = it.get("type") or ""
        norm = (it.get("normalized") or t).strip() or t
        if not t or typ not in ENTITY_TYPES:
            continue
        idx = text.find(t)
        if idx == -1:
            continue
        out.append({"text": t, "type": typ, "normalized": norm,
                    "start": idx, "end": idx + len(t)})
    return out


def parse_relation_output(obj, entities: list[dict], text: str) -> list[dict]:
    """兼容 {"relations": [...]} 形式;白名单过滤,头/尾实体须已知(BELONGS_TO 的尾除外),证据非空。"""
    if not isinstance(obj, dict):
        return []
    rels = obj.get("relations")
    if not isinstance(rels, list):
        return []
    ent_by_name = {e["normalized"]: e for e in entities}
    out = []
    for it in rels:
        if not isinstance(it, dict):
            continue
        head = (it.get("head") or "").strip()
        rel = it.get("rel") or ""
        tail = (it.get("tail") or "").strip()
        ev = (it.get("evidence") or "").strip()
        if rel not in ALLOWED_REL or not ev:
            continue
        head_ent = ent_by_name.get(head)
        if head_ent is None or head_ent["type"] != "Disease":
            continue
        if rel != "BELONGS_TO" and tail not in ent_by_name:
            continue
        out.append({
            "head": head,
            "head_type": "Disease",
            "rel": rel,
            "tail": tail,
            "tail_type": it.get("tail_type") or "",
            "evidence": ev[:200],
            "scope": it.get("scope") or "case_specific",
        })
    return out


def run_ner_batch(qas: list[dict], client: LLMClient, n_per_call: int = 10):
    """批量 NER,返回 (results, dropped, failed_qids)。"""
    texts = [qa_text(q) for q in qas]
    results = [[] for _ in qas]
    dropped = []
    failed_qids = set()
    for i in range(0, len(qas), n_per_call):
        chunk_qas = qas[i:i + n_per_call]
        chunk_texts = texts[i:i + n_per_call]
        messages = [
            {"role": "system", "content": NER_SYSTEM},
            {"role": "user", "content": build_ner_batch_user(chunk_texts)},
        ]
        raw = client.chat(messages, json_mode=True)
        obj = robust_parse(raw)
        if not isinstance(obj, dict) or not isinstance(obj.get("results"), list):
            # 解析失败,重试一次
            raw = client.chat(messages[:-1] + [
                {"role": "user", "content": build_ner_batch_user(chunk_texts)
                 + "\n\n注意:只输出 JSON 对象,不要任何其他文字。"}], json_mode=True)
            obj = robust_parse(raw)
        if not isinstance(obj, dict) or not isinstance(obj.get("results"), list):
            qids = ",".join(q["qa_id"] for q in chunk_qas)
            dropped.append(f"ner batch {i}: 解析失败 qa_ids={qids}")
            failed_qids.update(q["qa_id"] for q in chunk_qas)
            continue
        for j, arr in enumerate(obj["results"]):
            if i + j >= len(qas) or not isinstance(arr, list):
                continue
            results[i + j] = parse_entity_output({"entities": arr}, chunk_texts[j])
    return results, dropped, failed_qids


def run_re_batch(qas: list[dict], entities_per_qa: list[list[dict]],
                 client: LLMClient, n_per_call: int = 10):
    """批量 RE,返回 (results, dropped, failed_qids)。语义同 run_ner_batch。"""
    items = []
    for qa, ents in zip(qas, entities_per_qa):
        ent_brief = json.dumps(
            [{"text": e["text"], "type": e["type"], "normalized": e["normalized"]} for e in ents],
            ensure_ascii=False)
        items.append(
            f"科室:{qa['department']}\n问答文本:\n{qa_text(qa)}\n已识别实体:\n{ent_brief}")

    results = [[] for _ in qas]
    dropped = []
    failed_qids = set()
    for i in range(0, len(qas), n_per_call):
        chunk_qas = qas[i:i + n_per_call]
        chunk_items = items[i:i + n_per_call]
        messages = [
            {"role": "system", "content": RE_SYSTEM},
            {"role": "user", "content": build_re_batch_user(chunk_items)},
        ]
        raw = client.chat(messages, json_mode=True)
        obj = robust_parse(raw)
        if not isinstance(obj, dict) or not isinstance(obj.get("results"), list):
            raw = client.chat(messages[:-1] + [
                {"role": "user", "content": build_re_batch_user(chunk_items)
                 + "\n\n注意:只输出 JSON 对象,不要任何其他文字。"}], json_mode=True)
            obj = robust_parse(raw)
        if not isinstance(obj, dict) or not isinstance(obj.get("results"), list):
            qids = ",".join(q["qa_id"] for q in chunk_qas)
            dropped.append(f"re batch {i}: 解析失败 qa_ids={qids}")
            failed_qids.update(q["qa_id"] for q in chunk_qas)
            continue
        for j, arr in enumerate(obj["results"]):
            if i + j >= len(qas) or not isinstance(arr, list):
                continue
            results[i + j] = parse_relation_output(
                {"relations": arr}, entities_per_qa[i + j], items[i + j])
    return results, dropped, failed_qids
