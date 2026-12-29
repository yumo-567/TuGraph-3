import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from prompt_builder import build_schema_text, build_t2c_messages  # noqa: E402


def test_schema_text_contains_labels():
    t = build_schema_text(["Disease", "Symptom"], ["HAS_SYMPTOM"])
    assert "Disease" in t and "Symptom" in t and "HAS_SYMPTOM" in t
    assert "name" in t


def test_schema_rel_labels_include_complicates():
    from prompt_builder import REL_LABELS
    assert "COMPLICATES" in REL_LABELS


def test_t2c_messages_structure():
    msgs = build_t2c_messages("癫痫可以做哪些检查?", "SCHEMA 文本")
    assert msgs[0]["role"] == "system"
    assert "SCHEMA 文本" in msgs[0]["content"]
    assert msgs[1]["role"] == "user"
    assert "癫痫可以做哪些检查?" in msgs[1]["content"]
