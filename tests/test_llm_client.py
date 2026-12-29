import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from llm_client import LLMClient, LLMError, load_env  # noqa: E402


class FakeResp:
    def __init__(self, status_code, text="", payload=None):
        self.status_code = status_code
        self.text = text
        self._payload = payload

    def json(self):
        return self._payload or {}


def test_chat_payload_and_header(monkeypatch):
    captured = {}

    def fake_post(url, headers=None, json=None, timeout=None):
        captured["url"] = url
        captured["headers"] = headers
        captured["json"] = json
        return FakeResp(200, payload={"choices": [{"message": {"content": "ok"}}]})

    monkeypatch.setattr("requests.post", fake_post)
    c = LLMClient("sk-test", "https://api.deepseek.com/v1", "deepseek-flash")
    out = c.chat([{"role": "user", "content": "hi"}], json_mode=True)
    assert out == "ok"
    assert captured["url"] == "https://api.deepseek.com/v1/chat/completions"
    assert captured["headers"]["Authorization"] == "Bearer sk-test"
    assert captured["json"]["response_format"] == {"type": "json_object"}
    assert captured["json"]["model"] == "deepseek-flash"


def test_chat_http_error(monkeypatch):
    def fake_post(url, *args, **kwargs):
        return FakeResp(402, text="insufficient balance")

    monkeypatch.setattr("requests.post", fake_post)
    c = LLMClient("sk-test", "https://api.deepseek.com/v1", "deepseek-flash")
    with pytest.raises(LLMError):
        c.chat([{"role": "user", "content": "hi"}])


def test_chat_retries_on_network_error(monkeypatch):
    import requests as real_requests

    calls = {"n": 0}

    def flaky_post(url, *args, **kwargs):
        calls["n"] += 1
        if calls["n"] == 1:
            raise real_requests.exceptions.ChunkedEncodingError("premature")
        return FakeResp(200, payload={"choices": [{"message": {"content": "ok"}}]})

    monkeypatch.setattr("requests.post", flaky_post)
    monkeypatch.setattr("time.sleep", lambda s: None)
    c = LLMClient("sk-test", "https://api.deepseek.com/v1", "deepseek-flash")
    assert c.chat([{"role": "user", "content": "hi"}]) == "ok"
    assert calls["n"] == 2


def test_chat_raises_after_all_retries(monkeypatch):
    import requests as real_requests

    def always_fail(url, *args, **kwargs):
        raise real_requests.exceptions.ChunkedEncodingError("premature")

    monkeypatch.setattr("requests.post", always_fail)
    monkeypatch.setattr("time.sleep", lambda s: None)
    c = LLMClient("sk-test", "https://api.deepseek.com/v1", "deepseek-flash")
    with pytest.raises(LLMError):
        c.chat([{"role": "user", "content": "hi"}])


def test_chat_malformed_body_raises_after_retries(monkeypatch):
    def fake_post(url, *args, **kwargs):
        return FakeResp(200, payload={})  # 200 但无 choices

    monkeypatch.setattr("requests.post", fake_post)
    monkeypatch.setattr("time.sleep", lambda s: None)
    c = LLMClient("sk-test", "https://api.deepseek.com/v1", "deepseek-flash")
    with pytest.raises(LLMError):
        c.chat([{"role": "user", "content": "hi"}])


def test_load_env(tmp_path):
    p = tmp_path / ".env"
    p.write_text('A=1\n# 注释\nB="带引号"\nC=\n', encoding="utf-8")
    env = load_env(str(p))
    assert env == {"A": "1", "B": "带引号", "C": ""}
