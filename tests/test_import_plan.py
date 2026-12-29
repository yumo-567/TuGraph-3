import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from import_graph import make_batches  # noqa: E402


def test_batches():
    assert [len(b) for b in make_batches(range(25), 10)] == [10, 10, 5]


def test_batches_empty():
    assert make_batches([], 10) == []


def test_batches_exact():
    assert [len(b) for b in make_batches(range(20), 10)] == [10, 10]
