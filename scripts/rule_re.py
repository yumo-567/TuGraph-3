"""规则关系抽取:句式模式 + 科室字段。"""
import re

SENT_SPLIT = re.compile(r"[。!?！？;；\n]")

# 疾病在前,目标实体在后,两者间隔 ≤30 字
TRIGGERS = {
    "HAS_SYMPTOM": re.compile(r"(患者|病人)?(出现|伴有|有|表现为|感觉|总是|经常|发生|引起|导致)"),
    "USES_DRUG": re.compile(r"(服用|口服|吃|用|使用|可用|应用|药物|治疗药)"),
    "RECOMMENDS_EXAM": re.compile(r"(建议|需要|应该|应|可以)?(做|测量|查|检查|进行|完善)"),
    "COMPLICATES": re.compile(r"(并发|合并|伴随|并发症|同时患有)"),
}
MAX_GAP = 30


def _match_rel(text: str, d: dict, o: dict) -> str | None:
    """疾病在前、其他实体在后时,判断中间片段是否命中触发词。"""
    if o["start"] <= d["end"]:
        return None
    gap = text[d["end"]:o["start"]]
    if len(gap) > MAX_GAP:
        return None
    window = text[d["end"]:min(o["start"] + 4, len(text))]  # 多取 4 字,覆盖触发词紧贴实体的写法
    if o["type"] == "Symptom" and TRIGGERS["HAS_SYMPTOM"].search(window):
        return "HAS_SYMPTOM"
    if o["type"] == "Drug" and TRIGGERS["USES_DRUG"].search(window):
        return "USES_DRUG"
    if o["type"] == "Exam" and TRIGGERS["RECOMMENDS_EXAM"].search(window):
        return "RECOMMENDS_EXAM"
    return None


def _split_sentences(text: str) -> list[tuple[int, int]]:
    spans = []
    start = 0
    for m in SENT_SPLIT.finditer(text):
        if m.start() > start:
            spans.append((start, m.start()))
        start = m.end()
    if start < len(text):
        spans.append((start, len(text)))
    return spans


def extract_relations_rule(qa: dict, entities: list[dict]) -> list[dict]:
    """返回 list[Relation],Relation = {head, head_type, rel, tail, tail_type, evidence, scope}。"""
    rels = []
    for text in (qa.get("ask") or "", qa.get("answer") or ""):
        for s0, s1 in _split_sentences(text):
            sent_ents = [e for e in entities if e["start"] >= s0 and e["end"] <= s1]
            diseases = [e for e in sent_ents if e["type"] == "Disease"]
            others = [e for e in sent_ents if e["type"] in ("Symptom", "Drug", "Exam")]
            for d in diseases:
                for o in others:
                    rel = _match_rel(text, d, o)
                    if rel:
                        rels.append({
                            "head": d["normalized"],
                            "head_type": "Disease",
                            "rel": rel,
                            "tail": o["normalized"],
                            "tail_type": o["type"],
                            "evidence": text[s0:s1][:200],
                            "scope": "case_specific",
                        })

    # 科室字段 → BELONGS_TO
    dept = (qa.get("department") or "").strip()
    if dept:
        seen = set()
        for e in entities:
            if e["type"] == "Disease":
                key = (e["normalized"], dept)
                if key in seen:
                    continue
                seen.add(key)
                rels.append({
                    "head": e["normalized"],
                    "head_type": "Disease",
                    "rel": "BELONGS_TO",
                    "tail": dept,
                    "tail_type": "Department",
                    "evidence": f"语料科室字段: {dept}",
                    "scope": "case_specific",
                })

    # 疾病-疾病关系:同句两疾病 + 并发触发词 → COMPLICATES
    for text in (qa.get("ask") or "", qa.get("answer") or ""):
        for s0, s1 in _split_sentences(text):
            sent_diseases = [e for e in entities
                             if e["type"] == "Disease" and e["start"] >= s0 and e["end"] <= s1]
            for i, d1 in enumerate(sent_diseases):
                for d2 in sent_diseases[i + 1:]:
                    between = text[d1["end"]:d2["start"]]
                    if 0 < len(between) <= MAX_GAP and TRIGGERS["COMPLICATES"].search(between):
                        rels.append({
                            "head": d1["normalized"],
                            "head_type": "Disease",
                            "rel": "COMPLICATES",
                            "tail": d2["normalized"],
                            "tail_type": "Disease",
                            "evidence": text[s0:s1][:200],
                            "scope": "case_specific",
                        })
    return rels
