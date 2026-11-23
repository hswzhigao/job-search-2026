import json

from app import llm

PATH = "/api/interviews"
QUESTION = {"topic": "数据库", "knowledge_point": "事务", "text": "并发审批时，你会怎样避免重复审批？"}
FOLLOW_UP = {"topic": "数据库", "knowledge_point": "写冲突", "text": "条件更新影响零行时，接口应该如何响应？"}
OTHER_TOPIC = {"topic": "Java", "knowledge_point": "线程池", "text": "你会何时选择有界队列？"}
FEEDBACK = {
    "score": 4.5,
    "correct_points": ["考虑了事务"],
    "missing_points": ["没有防止并发覆盖"],
    "explanation": "事务边界内仍可能发生并发写入。",
    "reference_answer": "使用带状态谓词的条件更新。",
    "spoken_feedback": "你考虑了事务，但还需要防止并发覆盖。",
}
REPORT = {
    "overview": "回答考虑了事务边界，可以进一步验证并发写入。",
    "strengths": ["能识别事务边界"],
    "gaps": ["缺少并发写冲突分析"],
    "practice": ["用两个事务验证条件更新的影响行数。"],
}


def configure_model(monkeypatch, outputs, requests=None):
    seen = []
    responses = iter(outputs)

    def chat(provider, system, user):
        assert provider["name"] == "mock"
        assert "JSON" in system
        request = json.JSONDecoder().raw_decode(user)[0]
        if requests is not None:
            requests.append(request)
        seen.append(request["context"])
        result = next(responses)
        return json.dumps(result, ensure_ascii=False)

    monkeypatch.setattr(llm, "chat", chat)
    return seen


def start(client, **options):
    result = client.post(PATH, json={
        "title": "Java 后端",
        "jd": "熟悉 Java 和 MySQL",
        "resume": "负责采购审批项目",
        "provider": "mock",
        **options,
    })
    assert result.status_code == 201, result.text
    data = result.json()
    return f"{PATH}/{data['id']}", data


def test_mock_feedback_is_hidden_until_finish_and_report_is_persisted(client, monkeypatch):
    seen = configure_model(monkeypatch, [
        {"topics": ["数据库", "Java"], "question": QUESTION},
        {"feedback": FEEDBACK, "next_action": "FOLLOW_UP", "next_question": FOLLOW_UP},
        REPORT,
    ])
    path, session = start(client, mode="mock")
    assert session["current_question"] == QUESTION
    assert seen[0]["resume"] == "负责采购审批项目"
    assert client.get(path, headers={"X-Token": ""}).status_code == 401

    body = {"revision": session["revision"], "answer": "加入事务"}
    reply = client.post(path + "/answer", json=body).json()
    assert reply["current_question"] == FOLLOW_UP
    assert reply["turns"][0]["feedback"] is None
    assert client.get(path).json() == reply
    assert seen[1]["answer"] == "加入事务"
    assert client.post(path + "/answer", json=body).status_code == 409
    assert client.post(path + "/report").status_code == 409

    done = client.post(path + "/finish", json={"revision": reply["revision"]}).json()
    assert done["current_question"] is None
    assert done["turns"][0]["feedback"] == FEEDBACK
    assert client.post(path + "/report").json()["report"] == REPORT
    assert client.post(path + "/report").json()["report"] == REPORT
    assert client.get(path).json()["report"] == REPORT
    assert client.get(PATH).json()[0]["finished_at"]


def test_opening_retries_with_topic_validation_feedback(client, monkeypatch):
    requests = []
    configure_model(monkeypatch, [
        {"topics": ["数据库", "Java"], "question": {**QUESTION, "topic": "数据库并发"}},
        {"topics": ["数据库", "Java"], "question": QUESTION},
    ], requests=requests)
    _, session = start(client)
    assert session["current_question"] == QUESTION
    assert "逐字相同" in requests[1]["retry_instruction"]


def test_invalid_next_question_can_retry_and_skip_changes_topic(client, monkeypatch):
    invalid = {"feedback": FEEDBACK, "next_action": "FOLLOW_UP", "next_question": QUESTION}
    configure_model(monkeypatch, [
        {"topics": ["数据库", "Java"], "question": QUESTION},
        invalid, invalid,
        OTHER_TOPIC,
        {"feedback": FEEDBACK, "next_action": None, "next_question": None},
    ])
    path, session = start(client, max_turns=2)
    revision = {"revision": session["revision"]}
    result = client.post(path + "/answer", json={**revision, "answer": "加入事务"})
    assert result.status_code == 502
    assert client.get(path).json() == session

    result = client.post(path + "/skip", json=revision).json()
    assert result["current_question"] == OTHER_TOPIC
    assert result["turns"][0]["skipped"]
    assert result["turns"][0]["feedback"] is None
    done = client.post(path + "/answer", json={
        "revision": result["revision"], "answer": "这题我不会。",
    }).json()
    assert done["finished_at"]
    assert done["current_question"] is None
    assert done["turns"][1]["feedback"] == FEEDBACK
