import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from data_io import clean_qa, load_qa_csv  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "..", "data", "qa_sample_1500.csv")


def test_load_gbk_and_ids():
    qas = load_qa_csv(DATA)
    assert len(qas) == 1500
    assert qas[0]["qa_id"] == "Q0001"
    assert qas[1499]["qa_id"] == "Q1500"
    assert set(qas[0]) == {"qa_id", "department", "title", "ask", "answer"}


def test_clean_drops_short():
    qa = dict(qa_id="Qx", department="内科", title="t", ask="高血压", answer="是")
    assert clean_qa(qa) is None


def test_clean_keeps_normal():
    qa = dict(qa_id="Qx", department="内科", title="高血压用药",
              ask="高血压患者应该怎么用药?", answer="建议规律服用降压药。")
    out = clean_qa(qa)
    assert out is not None
    assert out["ask"] == qa["ask"]
