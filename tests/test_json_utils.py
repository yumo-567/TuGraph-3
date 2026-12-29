import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from json_utils import robust_parse  # noqa: E402


def test_robust_parse_fenced():
    assert robust_parse('```json\n{"a": 1}\n```') == {"a": 1}


def test_robust_parse_broken_tail():
    assert robust_parse('前缀{"a": [1,2]}后缀杂散') == {"a": [1, 2]}


def test_robust_parse_none():
    assert robust_parse("完全不是json") is None


def test_robust_parse_list():
    assert robust_parse('[{"x": 1}]') == [{"x": 1}]
