import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from dictionary import load_dicts  # noqa: E402
from rule_ner import extract_entities_rule  # noqa: E402
from rule_re import extract_relations_rule  # noqa: E402

DICTDIR = os.path.join(os.path.dirname(__file__), "..", "data", "dicts")
dicts = load_dicts(DICTDIR)


def _qa(ask):
    return dict(qa_id="QX", department="心血管科", title="", ask=ask, answer="")


def test_ppt_patterns():
    qa = _qa("高血压患者出现头晕，医生建议测量血压。")
    ents = extract_entities_rule(qa["ask"], dicts)
    rels = extract_relations_rule(qa, ents)
    triples = {(r["head"], r["rel"], r["tail"]) for r in rels}
    assert ("高血压", "HAS_SYMPTOM", "头晕") in triples
    assert ("高血压", "RECOMMENDS_EXAM", "血压测定") in triples


def test_drug_pattern():
    qa = _qa("糖尿病患者可以服用二甲双胍控制血糖。")
    ents = extract_entities_rule(qa["ask"], dicts)
    rels = extract_relations_rule(qa, ents)
    assert any(r["rel"] == "USES_DRUG" and r["tail"] == "二甲双胍" for r in rels)


def test_belongs_to_from_department():
    qa = dict(qa_id="QX", department="神经科", title="", ask="癫痫发作应该怎么办?", answer="")
    ents = extract_entities_rule(qa["ask"], dicts)
    rels = extract_relations_rule(qa, ents)
    assert any(r["rel"] == "BELONGS_TO" and r["tail"] == "神经科" and r["head"] == "癫痫"
               for r in rels)


def test_evidence_retained():
    qa = _qa("高血压患者出现头晕。")
    ents = extract_entities_rule(qa["ask"], dicts)
    rels = extract_relations_rule(qa, ents)
    for r in rels:
        assert r["evidence"] and r["scope"] == "case_specific"


def test_complicates_pattern():
    qa = _qa("高血压患者并发糖尿病，需要注意什么?")
    ents = extract_entities_rule(qa["ask"], dicts)
    rels = extract_relations_rule(qa, ents)
    assert any(r["rel"] == "COMPLICATES" and r["head"] == "高血压" and r["tail"] == "糖尿病"
               for r in rels)
