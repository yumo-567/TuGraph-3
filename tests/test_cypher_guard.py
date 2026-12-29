import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from cypher_guard import is_readonly  # noqa: E402


def test_readonly_cases():
    assert is_readonly("MATCH (d:Disease) RETURN d.name")
    assert is_readonly("match (d) return d limit 5")
    assert not is_readonly("MATCH (d) SET d.name='x'")
    assert not is_readonly("CREATE (:X)")
    assert not is_readonly("MATCH (d) DELETE d")
    assert not is_readonly("MATCH (d) // 注释\nRETURN d")
    assert not is_readonly("MATCH (d) RETURN d; MATCH (e) SET e.x=1")


def test_readonly_with_procedures():
    assert is_readonly("CALL db.vertexLabels()")
    assert not is_readonly("CALL db.createVertexLabel('X','y','y','string',false)")


def test_write_procedures_blocked():
    assert not is_readonly("CALL db.alterLabelMod('Disease')")
    assert not is_readonly("CALL db.addIndex('Disease', 'name', false)")
    assert not is_readonly("CALL dbms.changePassword('a', 'b')")


def test_string_literal_comment_markers():
    # 字面量里的 // 也会被拒,属安全方向
    assert not is_readonly("MATCH (n) WHERE n.name = 'a//b' RETURN n")
