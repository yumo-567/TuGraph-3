import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from dictionary import load_dicts  # noqa: E402
from rule_ner import extract_entities_rule  # noqa: E402

DICTDIR = os.path.join(os.path.dirname(__file__), "..", "data", "dicts")
dicts = load_dicts(DICTDIR)


def test_longest_match_no_overlap():
    es = extract_entities_rule("高血压患者出现头晕", dicts)
    texts = {e["text"] for e in es}
    assert "高血压" in texts and "头晕" in texts
    assert {e["type"] for e in es if e["text"] == "高血压"} == {"Disease"}


def test_real_overlap_longest_wins():
    # "脑电图"与"脑电图检查"重叠,取最长
    es = extract_entities_rule("医生建议做脑电图检查", dicts)
    texts = {e["text"] for e in es}
    assert "脑电图检查" in texts and "脑电图" not in texts


def test_normalized_in_output():
    es = extract_entities_rule("医生建议测量血压", dicts)
    assert any(e["text"] == "测量血压" and e["normalized"] == "血压测定" for e in es)
    assert all("start" in e and "end" in e for e in es)


def test_empty_text():
    assert extract_entities_rule("", dicts) == []
