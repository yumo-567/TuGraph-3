import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from metrics import compute_prf  # noqa: E402


def test_prf_exact():
    r = compute_prf([("高血压", "Disease")], [("高血压", "Disease")], lambda a, b: a == b)
    assert r["P"] == 1.0 and r["R"] == 1.0 and r["F1"] == 1.0


def test_prf_fp_fn():
    r = compute_prf([("高血压", "Disease"), ("发炎", "Symptom")],
                    [("高血压", "Disease")], lambda a, b: a == b)
    assert r["TP"] == 1 and r["FP"] == 1 and r["FN"] == 0
    assert r["P"] == 0.5 and r["R"] == 1.0


def test_prf_empty_gold():
    r = compute_prf([("高血压", "Disease")], [], lambda a, b: a == b)
    assert r["P"] == 0.0 and r["F1"] == 0.0
