import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from dictionary import load_dicts, normalize  # noqa: E402

DICTDIR = os.path.join(os.path.dirname(__file__), "..", "data", "dicts")


def test_load_dicts():
    d = load_dicts(DICTDIR)
    assert "高血压" in d["Disease"] and len(d["Disease"]) >= 60
    assert len(d["Symptom"]) >= 80
    assert len(d["Drug"]) >= 40
    assert len(d["Exam"]) >= 20


def test_normalize_exam():
    d = load_dicts(DICTDIR)
    assert normalize("测量血压", "Exam", d) == "血压测定"


def test_normalize_disease_synonym():
    d = load_dicts(DICTDIR)
    assert normalize("血压高", "Disease", d) == "高血压"


def test_normalize_unknown_fallback():
    d = load_dicts(DICTDIR)
    assert normalize("罕见怪病X", "Disease", d) == "罕见怪病X"
