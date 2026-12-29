from dictionary import TYPES

TYPE_PRIORITY = {"Disease": 0, "Symptom": 1, "Drug": 2, "Exam": 3}


def extract_entities_rule(text: str, dicts: dict) -> list[dict]:
    """返回 list[Entity],Entity = {text, type, normalized, start, end}。"""
    if not text:
        return []

    matches = []
    for t in TYPES:
        for word, canonical in dicts.get(t, {}).items():
            start = 0
            while True:
                idx = text.find(word, start)
                if idx == -1:
                    break
                matches.append((idx, idx + len(word), t, word, canonical))
                start = idx + 1

    # 按起点升序、长度降序、类型优先级排序;贪婪选取不重叠者
    matches.sort(key=lambda m: (m[0], -(m[1] - m[0]), TYPE_PRIORITY[m[2]]))
    picked = []
    last_end = -1
    for start, end, t, word, canonical in matches:
        if start >= last_end:
            picked.append({
                "text": word,
                "type": t,
                "normalized": canonical,
                "start": start,
                "end": end,
            })
            last_end = end
    return picked
