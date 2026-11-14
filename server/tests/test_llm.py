import httpx
import pytest

from app import llm

PROVIDER = {"name": "mock", "base_url": "http://mock.local", "api_key": "k", "model": "m"}


class FakeResp:
    def __init__(self, payload=None, status_code=200, text=""):
        self._p, self.status_code, self._t = payload, status_code, text

    def json(self):
        if self._p is None:
            raise ValueError("no json")
        return self._p

    @property
    def text(self):
        return self._t

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("err", request=None, response=None)


def ok_resp(content: str) -> FakeResp:
    return FakeResp({"choices": [{"message": {"content": content}}]})


def test_chat_success(monkeypatch):
    calls = []

    def fake_post(url, json=None, headers=None, timeout=None):
        calls.append(url)
        assert url.endswith("/chat/completions")
        assert headers["Authorization"] == "Bearer k"
        return ok_resp("hello")

    monkeypatch.setattr(llm.httpx, "post", fake_post)
    assert llm.chat(PROVIDER, "sys", "user") == "hello"
    assert len(calls) == 1


def test_chat_retry_on_500(monkeypatch):
    n = {"i": 0}

    def fake_post(*a, **kw):
        n["i"] += 1
        return FakeResp(status_code=500, text="boom") if n["i"] == 1 else ok_resp("ok")

    monkeypatch.setattr(llm.httpx, "post", fake_post)
    assert llm.chat(PROVIDER, "s", "u") == "ok"
    assert n["i"] == 2


def test_chat_fails_after_two(monkeypatch):
    monkeypatch.setattr(llm.httpx, "post", lambda *a, **kw: FakeResp(status_code=500, text="boom"))
    with pytest.raises(llm.LLMError):
        llm.chat(PROVIDER, "s", "u")


def test_extract_json_fenced():
    assert llm.extract_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert llm.extract_json('{"a": 2}') == {"a": 2}
    with pytest.raises(llm.LLMError):
        llm.extract_json("不是 JSON")


def test_review_answer(monkeypatch):
    monkeypatch.setattr(
        llm, "chat", lambda *a, **kw: '{"score": 4, "missed": ["扩容"], "suggestions": "补齐扩容"}'
    )
    data = llm.review_answer(PROVIDER, "HashMap", "要点", "我的回答")
    assert data == {"score": 4, "missed": ["扩容"], "suggestions": "补齐扩容"}


def test_review_answer_retry_on_bad_json(monkeypatch):
    outs = ["我不会输出 JSON", '{"score": 2, "missed": [], "suggestions": "x"}']
    monkeypatch.setattr(llm, "chat", lambda *a, **kw: outs.pop(0))
    data = llm.review_answer(PROVIDER, "T", "", "A")
    assert data["score"] == 2


def test_summarize_round(monkeypatch):
    raw = '{"weak_points":"JVM","focus_next":"GC\\nJMM","compare_prev":"进步"}'
    monkeypatch.setattr(llm, "chat", lambda *a, **kw: raw)
    data = llm.summarize_round(
        PROVIDER, [{"title": "JVM 内存区域", "self_grade": "fuzzy", "ai_score": 3}], None
    )
    assert data["focus_next"].startswith("GC")
