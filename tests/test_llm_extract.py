import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from json_utils import robust_parse  # noqa: E402
from llm_extract import (  # noqa: E402
    parse_entity_output,
    parse_relation_output,
    run_ner_batch,
)

TEXT = "高血压患者出现头晕，医生建议测量血压。"


class FakeClient:
    """按调用顺序返回预置回复的假客户端。"""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def chat(self, messages, json_mode=False, temperature=0.2):
        self.calls.append(messages)
        return self.responses.pop(0)


def test_parse_entity_output_broken():
    ents = parse_entity_output(robust_parse('{"entities": [{"text":"高血压","type":"Disease"}]}') or {}, TEXT)
    assert ents and ents[0]["type"] == "Disease"
    assert parse_entity_output(None, TEXT) == []
    assert parse_entity_output({"unexpected": 1}, TEXT) == []


def test_parse_entity_validates_type_and_text():
    obj = {"entities": [
        {"text": "高血压", "type": "Disease"},
        {"text": "不存在的词", "type": "Disease"},
        {"text": "头晕", "type": "奇怪类型"},
    ]}
    ents = parse_entity_output(obj, TEXT)
    assert len(ents) == 1 and ents[0]["text"] == "高血压"
    assert ents[0]["start"] == 0 and ents[0]["end"] == 3


def test_run_ner_batch_aligns():
    qas = [dict(qa_id="Q1", department="心血管科", title="", ask="高血压患者出现头晕。", answer=""),
           dict(qa_id="Q2", department="神经科", title="", ask="癫痫发作怎么办?", answer="")]
    client = FakeClient([
        '{"results": [[{"text":"高血压","type":"Disease"}],'
        ' [{"text":"癫痫","type":"Disease"},{"text":"癫痫x","type":"Disease"}]]}',
    ])
    results, dropped, failed = run_ner_batch(qas, client, n_per_call=10)
    assert len(results) == 2
    assert results[0][0]["text"] == "高血压"
    assert [e["text"] for e in results[1]] == ["癫痫"]
    assert dropped == [] and failed == set()


def test_run_ner_batch_retries_parse_failure():
    qas = [dict(qa_id="Q1", department="心血管科", title="", ask="高血压患者出现头晕。", answer="")]
    client = FakeClient([
        "这不是JSON",
        '{"results": [[{"text":"高血压","type":"Disease"}]]}',
    ])
    results, dropped, failed = run_ner_batch(qas, client, n_per_call=10)
    assert len(results[0]) == 1
    assert dropped == [] and failed == set()


def test_run_ner_batch_failed_qa_ids_recorded():
    qas = [dict(qa_id="Q1", department="心血管科", title="", ask="高血压患者出现头晕。", answer=""),
           dict(qa_id="Q2", department="神经科", title="", ask="癫痫发作怎么办?", answer="")]
    client = FakeClient(["垃圾响应", "还是垃圾"])
    results, dropped, failed = run_ner_batch(qas, client, n_per_call=10)
    assert failed == {"Q1", "Q2"}
    assert any("Q1" in d and "Q2" in d for d in dropped)
    assert results == [[], []]


def test_parse_relation_output_filters():
    entities = [
        {"text": "高血压", "type": "Disease", "normalized": "高血压", "start": 0, "end": 3},
        {"text": "头晕", "type": "Symptom", "normalized": "头晕", "start": 7, "end": 9},
    ]
    obj = {"relations": [
        {"head": "高血压", "head_type": "Disease", "rel": "HAS_SYMPTOM",
         "tail": "头晕", "tail_type": "Symptom", "evidence": "高血压患者出现头晕", "scope": "case_specific"},
        {"head": "未知实体", "head_type": "Disease", "rel": "HAS_SYMPTOM",
         "tail": "头晕", "tail_type": "Symptom", "evidence": "x", "scope": "case_specific"},
        {"head": "高血压", "head_type": "Disease", "rel": "CURES_ALL",
         "tail": "头晕", "tail_type": "Symptom", "evidence": "x", "scope": "case_specific"},
        {"head": "高血压", "head_type": "Disease", "rel": "HAS_SYMPTOM",
         "tail": "头晕", "tail_type": "Symptom", "evidence": "", "scope": "case_specific"},
    ]}
    rels = parse_relation_output(obj, entities, TEXT)
    assert len(rels) == 1 and rels[0]["rel"] == "HAS_SYMPTOM"


def test_parse_relation_head_must_be_disease():
    entities = [{"text": "胃胀", "type": "Symptom", "normalized": "胃胀", "start": 0, "end": 2}]
    obj = {"relations": [
        {"head": "胃胀", "head_type": "Symptom", "rel": "RECOMMENDS_EXAM",
         "tail": "胃镜", "tail_type": "Exam", "evidence": "建议做胃镜", "scope": "case_specific"},
    ]}
    assert parse_relation_output(obj, entities, TEXT) == []


def test_parse_relation_tail_must_exist():
    entities = [{"text": "乙肝", "type": "Disease", "normalized": "乙肝", "start": 0, "end": 2}]
    obj = {"relations": [
        {"head": "乙肝", "head_type": "Disease", "rel": "USES_DRUG",
         "tail": "HBIG", "tail_type": "Drug", "evidence": "可用HBIG", "scope": "case_specific"},
    ]}
    assert parse_relation_output(obj, entities, TEXT) == []
