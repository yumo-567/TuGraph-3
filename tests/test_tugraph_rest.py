import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from tugraph_rest import TuGraphREST  # noqa: E402


class FakeResp:
    def __init__(self, status_code, payload=None, text=""):
        self.status_code = status_code
        self.text = text
        self._payload = payload

    def json(self):
        return self._payload if self._payload is not None else {}


def test_login_stores_token(monkeypatch):
    def fake_post(url, **kwargs):
        return FakeResp(200, payload={"jwt": "token123"})

    monkeypatch.setattr("requests.post", fake_post)
    r = TuGraphREST("http://x:7070", "admin", "pwd")
    assert r.login() == "token123"


def test_create_graph_payload(monkeypatch):
    recorded = {}

    def fake_post(url, headers=None, json=None, timeout=None):
        recorded["url"] = url
        recorded["json"] = json
        return FakeResp(200)

    monkeypatch.setattr("requests.post", fake_post)
    r = TuGraphREST("http://x:7070", "admin", "pwd")
    r._token = "token123"
    r.create_graph("medical_2026")
    assert recorded["url"] == "http://x:7070/db"
    assert recorded["json"]["name"] == "medical_2026"


def test_create_graph_exists_tolerated(monkeypatch):
    def fake_post(url, **kwargs):
        return FakeResp(400, text='{"error_message":"graph already exists"}')

    monkeypatch.setattr("requests.post", fake_post)
    r = TuGraphREST("http://x:7070", "admin", "pwd")
    r._token = "token123"
    r.create_graph("medical_2026")


def test_cypher_returns_rows(monkeypatch):
    recorded = {}

    def fake_post(url, headers=None, json=None, timeout=None):
        recorded["url"] = url
        recorded["json"] = json
        return FakeResp(200, payload={
            "elapsed": 0.01,
            "header": [{"name": "d.name"}],
            "result": [["高血压"], ["糖尿病"]],
        })

    monkeypatch.setattr("requests.post", fake_post)
    r = TuGraphREST("http://x:7070", "admin", "pwd")
    r._token = "token123"
    rows = r.cypher("g", "MATCH (d:Disease) RETURN d.name")
    assert rows == [{"d.name": "高血压"}, {"d.name": "糖尿病"}]
    assert recorded["url"] == "http://x:7070/cypher"
    assert recorded["json"]["graph"] == "g"
