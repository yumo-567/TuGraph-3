import json
import os

TYPES = ["Disease", "Symptom", "Drug", "Exam"]


def load_dicts(dict_dir: str) -> dict[str, dict[str, str]]:
    """读取 disease/symptom/drug/exam.txt(每行一词)与 synonyms.json。"""
    dicts = {}
    for t in TYPES:
        path = os.path.join(dict_dir, f"{t.lower()}.txt")
        entries = {}
        with open(path, encoding="utf-8") as f:
            for line in f:
                w = line.strip()
                if w:
                    entries[w] = w
        dicts[t] = entries

    syn_path = os.path.join(dict_dir, "synonyms.json")
    with open(syn_path, encoding="utf-8") as f:
        syn = json.load(f)
    for t in TYPES:
        for surface, canonical in syn.get(t, {}).items():
            dicts[t][surface] = canonical
    return dicts


def normalize(text: str, entity_type: str, dicts: dict[str, dict[str, str]]) -> str:
    if text in dicts.get(entity_type, {}):
        return dicts[entity_type][text]
    return text
