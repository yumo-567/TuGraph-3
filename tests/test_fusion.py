import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from fusion import fuse  # noqa: E402

QAS = [dict(qa_id="Q1", department="心血管科", title="", ask="", answer=""),
       dict(qa_id="Q2", department="心血管科", title="", ask="", answer="")]


def _ent(text, type_, norm=None):
    return {"text": text, "type": type_, "normalized": norm or text,
            "start": 0, "end": len(text)}


def test_merge_same_entity():
    nodes, _ = fuse(
        [[_ent("高血压", "Disease")], [_ent("高血压", "Disease")]],
        [[], []], QAS)
    diseases = [n for n in nodes if n["label"] == "Disease"]
    assert len(diseases) == 1
    assert set(diseases[0]["qa_ids"]) == {"Q1", "Q2"}


def test_department_node_created():
    nodes, _ = fuse([[], []], [[], []], QAS)
    depts = [n for n in nodes if n["label"] == "Department"]
    assert len(depts) == 1 and depts[0]["name"] == "心血管科"


def test_recommends_mapped():
    r = {"head": "高血压", "head_type": "Disease", "rel": "RECOMMENDS_EXAM",
         "tail": "血压测定", "tail_type": "Exam", "evidence": "医生建议测量血压",
         "scope": "case_specific"}
    _, edges = fuse([], [[r]], QAS)
    assert edges[0]["rel"] == "REQUIRES_EXAM"
    assert edges[0]["qa_ids"] == ["Q1"]


def test_synonym_normalization_in_fusion():
    e = _ent("测量血压", "Exam", "测量血压")
    nodes, _ = fuse([[e]], [[]], QAS[:1])
    exams = [n for n in nodes if n["label"] == "Exam"]
    assert exams[0]["name"] == "血压测定"
