"""数据读写与清洗(UTF-8)。"""
import csv


def load_qa_csv(path: str) -> list[dict]:
    """读取 QA CSV(department,title,ask,answer),按行序生成 qa_id(Q0001...)。"""
    qas = []
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader, 1):
            qas.append({
                "qa_id": f"Q{i:04d}",
                "department": (row.get("department") or "").strip(),
                "title": (row.get("title") or "").strip(),
                "ask": (row.get("ask") or "").strip(),
                "answer": (row.get("answer") or "").strip(),
            })
    return qas


def clean_qa(qa: dict) -> dict | None:
    """strip 四字段;ask/answer 长度 <10 丢弃;返回 None 表示该条不合格。"""
    out = {k: (qa.get(k) or "").strip() for k in ("qa_id", "department", "title", "ask", "answer")}
    if len(out["ask"]) < 10 or len(out["answer"]) < 10:
        return None
    return out


def dedupe(qas: list[dict]) -> list[dict]:
    """四字段完全重复的行只保留首条。"""
    seen, out = set(), []
    for qa in qas:
        key = (qa["department"], qa["title"], qa["ask"], qa["answer"])
        if key in seen:
            continue
        seen.add(key)
        out.append(qa)
    return out


def write_csv(path: str, header: list[str], rows: list[list[str]]) -> None:
    import os
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
