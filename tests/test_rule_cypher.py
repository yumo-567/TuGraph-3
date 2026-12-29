import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from dictionary import load_dicts  # noqa: E402
from rule_cypher import generate_cypher  # noqa: E402

DICTDIR = os.path.join(os.path.dirname(__file__), "..", "data", "dicts")
dicts = load_dicts(DICTDIR)


def test_template_symptom():
    c = generate_cypher("糖尿病有哪些症状?", dicts)
    assert c and "HAS_SYMPTOM" in c and "'糖尿病'" in c


def test_template_exam():
    c = generate_cypher("癫痫可以做哪些检查?", dicts)
    assert c and "REQUIRES_EXAM" in c and "'癫痫'" in c


def test_template_drug():
    c = generate_cypher("高血压应该用什么药?", dicts)
    assert c and "USES_DRUG" in c and "'高血压'" in c


def test_template_department():
    c = generate_cypher("癫痫属于哪个科室?", dicts)
    assert c and "BELONGS_TO" in c and "'癫痫'" in c


def test_template_complication():
    c = generate_cypher("高血压有哪些并发症?", dicts)
    assert c and "COMPLICATES" in c and "'高血压'" in c


def test_template_count():
    c = generate_cypher("图中有多少种疾病?", dicts)
    assert c and "COUNT" in c


def test_unknown_disease_none():
    assert generate_cypher("阿巴阿巴有什么症状?", dicts) is None


def test_unknown_pattern_none():
    assert generate_cypher("今天天气怎么样?", dicts) is None


def test_suffix_patient_stripped():
    c = generate_cypher("糖尿病患者可以做哪些检查?", dicts)
    assert c and "REQUIRES_EXAM" in c and "'糖尿病'" in c


def test_synonym_surface_matches():
    c = generate_cypher("血压高有什么症状?", dicts)
    assert c and "HAS_SYMPTOM" in c and "'高血压'" in c
