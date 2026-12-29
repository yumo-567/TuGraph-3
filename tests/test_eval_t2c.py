import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from eval_t2c import evaluate, result_key  # noqa: E402

TSET_2 = [
    dict(question="糖尿病有哪些症状?", golden_cypher="GOLD1", category="symptom"),
    dict(question="癫痫做什么检查?", golden_cypher="GOLD2", category="exam"),
]


class FakeTugraph:
    def __init__(self, answers):
        self.answers = answers
        self.calls = []

    def cypher(self, graph, script):
        self.calls.append(script)
        return self.answers.get(script, [])


def test_evaluate_counts():
    tg = FakeTugraph({"GOLD1": [{"v": "多饮"}], "GOLD2": [{"v": "脑电图"}]})
    r = evaluate(lambda q: {"糖尿病有哪些症状?": "GOLD1", "癫痫做什么检查?": "GOLD2"}[q],
                 TSET_2, tg)
    assert r["executable_rate"] == 1.0 and r["correct_rate"] == 1.0
    assert len(r["per_question"]) == 2


def test_evaluate_wrong_result():
    tg = FakeTugraph({"GOLD1": [{"v": "多饮"}], "WRONG": [{"v": "别的"}]})
    r = evaluate(lambda q: "WRONG", TSET_2, tg)
    assert r["executable_rate"] == 1.0
    assert r["correct_rate"] == 0.0


def test_evaluate_none_generation():
    tg = FakeTugraph({})
    r = evaluate(lambda q: None, TSET_2, tg)
    assert r["executable_rate"] == 0.0 and r["correct_rate"] == 0.0


def test_result_key_ignores_column_names():
    assert result_key([{"a": 1, "b": "x"}]) == result_key([{"c": 1, "d": "x"}])


def test_constant_subject_column_dropped():
    # 黄金多一列常量,生成查询没有该列,应判相等
    golden = [{"symptom": "抽动", "disease": "癫痫"}, {"symptom": "晕厥", "disease": "癫痫"}]
    gen = [{"s.name": "抽动"}, {"s.name": "晕厥"}]
    q = "癫痫有哪些症状?"
    assert result_key(golden, q) == result_key(gen, q)


def test_count_value_still_compared():
    q = "图中有多少种疾病?"
    assert result_key([{"count": 709}], q) == result_key([{"count(d)": 709}], q)
    assert result_key([{"count": 709}], q) != result_key([{"count": 500}], q)


def test_gen_llm_batch_aligns_across_chunks():
    """跨批次对齐:第二批的结果必须映射到 questions[10:] 而不是 chunk[i+j]。"""
    from run_experiments import gen_llm_batch

    class FakeClient:
        def __init__(self):
            self.n = 0

        def chat(self, messages, json_mode=False):
            self.n += 1
            return json.dumps({"results": [f"C{self.n}-{j}" for j in range(10)]})

    qs = [f"Q{i}" for i in range(20)]
    out = gen_llm_batch(qs, "SCHEMA", FakeClient(), n_per_call=10)
    assert len(out) == 20
    assert out["Q0"] == "C1-0" and out["Q9"] == "C1-9"
    assert out["Q10"] == "C2-0" and out["Q19"] == "C2-9"
