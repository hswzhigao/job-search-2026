from app import practice
from .test_workspace import account_client

ROOT = "/api/workspace/practice/"


def test_labs_are_bounded_and_use_real_components(db, client, monkeypatch):
    assert client.post(ROOT+"run", json={"lesson":1, "case":0}).status_code == 401
    monkeypatch.setattr(practice.search, "embed", lambda xs, **kw: [[1.,0.]]*len(xs))
    practice.retrieval_lab.cache_clear()
    with account_client(db, "learner") as user:
        assert user.post(ROOT+"run", json={"lesson":0,"case":1}).status_code == 422
        def run(n, variant):
            return dict(user.post(ROOT+"run",json={"lesson":n,"case":variant}).json()["rows"])
        assert "string_too_short" in run(1,0)["MatchInput"]
        assert "通过" in run(1,1)["MatchInput"]
        assert run(2,0)["各段长度"] == "420"
        assert run(2,1)["各段长度"] == "420 / 71"
        assert run(3,0)["词项覆盖排序"] == "E1"
        assert run(3,1)["词项覆盖排序"] == "没有相同词项"
        assert run(4,0)["RRF 排名"] == "E1 → E2"
        assert run(4,1)["RRF 排名"].startswith("E2")
        assert run(5,0)["过滤结果"] == "甲 / A / 0.80"
        assert run(5,1)["过滤结果"] == "没有命中"
        assert run(6,0)["引用保留数"] == "1 → 1"
        assert run(6,1)["引用保留数"] == "1 → 0"
        assert run(7,0)["第 2 步 · read"] == "成功"
        assert run(7,1)["第 3 步 · handoff"] == "转人工"
    practice.retrieval_lab.cache_clear()


def test_coach_feedback_and_bad_reply(client, db, monkeypatch):
    body = dict(lesson=6, answer="引用校验不会重新打分", provider="mock", response="查原文")
    assert client.post(ROOT+"coach",json=body).status_code == 401
    with account_client(db, "learner") as user:
        def respond(profile, system, payload, **kwargs):
            assert "verify_citations" in payload and "查原文" in payload
            return '{"accurate":"对","correction":"举例","question":"分数呢？"}'
        monkeypatch.setattr(practice.llm,"chat",respond)
        assert user.post(ROOT+"coach",json=body).json()["question"] == "分数呢？"
        monkeypatch.setattr(practice.llm,"chat",lambda *args, **kwargs: "{}")
        assert user.post(ROOT+"coach",json=body).status_code == 502


def test_tutor_is_scoped_and_bounded(client, db, monkeypatch):
    path = ROOT + "tutor"
    body = dict(lesson=2, stage="python", provider="mock", material="windows 切片",
                question="为什么第二段长 71？", history=[dict(question="上一步", reply="先看步长")])
    assert client.post(path, json=body).status_code == 401
    with account_client(db, "student") as user:
        for data in ({"question":"  "}, {"lesson":8}, {"stage":"other"}, {"history":body["history"]*4}):
            assert user.post(path, json={**body, **data}).status_code == 422

        def answer(profile, system, payload, **kwargs):
            assert "环境" in system and "420" in payload and "步长" in payload and "71" in payload
            assert "windows" in payload
            return "重新算一次步长。"
        monkeypatch.setattr(practice.llm, "chat", answer)
        assert user.post(path, json=body).json()["reply"] == "重新算一次步长。"
        monkeypatch.setattr(practice.llm, "chat", lambda *a, **k: "")
        assert user.post(path, json=body).status_code == 502
