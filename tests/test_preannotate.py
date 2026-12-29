import csv
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from preannotate import load_gold, verify_gold  # noqa: E402

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "gold_fixture.csv")


def test_load_gold_tolerates_bom_and_spaces():
    gold = load_gold(FIXTURE)
    assert "Q0001" in gold
    assert gold["Q0001"]["entities"][0]["text"] == "高血压"
    assert gold["Q0002"]["relations"][0]["rel"] == "HAS_SYMPTOM"


def test_verify_gold_flags_broken_json(tmp_path):
    p = tmp_path / "bad_gold.csv"
    rows = [["qa_id", "department", "ask", "entities_json", "relations_json", "人工修改备注"],
            ["Q1", "心血管科", "x", "{bad json", "[]", ""],
            ["Q2", "神经科", "y", "[]", "[]", ""]]
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerows(rows)
    n, problems = verify_gold(str(p))
    assert n == 2
    assert any("Q1" in prob for prob in problems)
