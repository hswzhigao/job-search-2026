from app.models import Attempt, Question, QuestionSet, Round


def seed_questions(db):
    s = QuestionSet(code="java", name="Java 核心", source_file="01.md")
    db.add(s)
    db.flush()
    for n, t in [(1, "HashMap 底层结构？"), (2, "ConcurrentHashMap 怎么加锁？")]:
        db.add(Question(set_id=s.id, order_no=n, title=t))
    db.commit()


def test_health_no_auth(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json() == {"ok": True}


def test_token_required(client, db):
    seed_questions(db)
    assert client.get("/api/questions", headers={"X-Token": "wrong"}).status_code == 401
    assert client.get("/api/questions", headers={"X-Token": ""}).status_code == 401
    assert client.post("/api/rounds", headers={"X-Token": "wrong"}).status_code == 401


def test_list_questions(client, db):
    seed_questions(db)
    rows = client.get("/api/questions").json()
    assert [r["key"] for r in rows] == ["java:1", "java:2"]
    assert rows[0]["setName"] == "Java 核心"


def test_round_flow(client, db):
    seed_questions(db)
    r = client.post("/api/rounds").json()
    assert r["no"] == 1
    r2 = client.post("/api/rounds").json()
    assert r2["no"] == 2
    resp = client.post(f"/api/rounds/{r['id']}/attempts/bulk",
                       json={"items": [{"key": "java:1", "self_grade": "clear"},
                                       {"key": "java:2", "self_grade": "unknown"}]})
    assert resp.status_code == 200 and resp.json()["updated"] == 2
    detail = client.get(f"/api/rounds/{r['id']}").json()
    grades = {a["key"]: a["selfGrade"] for a in detail["attempts"]}
    assert grades == {"java:1": "clear", "java:2": "unknown"}
    # 重复提交为更新；clear=true 清除
    client.post(f"/api/rounds/{r['id']}/attempts/bulk",
                json={"items": [{"key": "java:1", "clear": True}]})
    detail = client.get(f"/api/rounds/{r['id']}").json()
    g = {a["key"]: a["selfGrade"] for a in detail["attempts"]}
    assert g["java:1"] is None and g["java:2"] == "unknown"
    # 非法 grade / 未知 key
    assert client.post(f"/api/rounds/{r['id']}/attempts/bulk",
                       json={"items": [{"key": "java:1", "self_grade": "ok"}]}).status_code == 422
    assert client.post(f"/api/rounds/{r['id']}/attempts/bulk",
                       json={"items": [{"key": "java:99", "self_grade": "clear"}]}).status_code == 404


def test_custom_question(client, db):
    seed_questions(db)
    r = client.post("/api/questions", json={"set_code": "java", "section": "补充",
                                            "title": "自定义题", "points_md": "要点"})
    assert r.status_code == 200
    keys = [q["key"] for q in client.get("/api/questions").json()]
    assert "java:3" in keys and any(q["isCustom"] for q in client.get("/api/questions").json())


def test_round_404(client):
    assert client.get("/api/rounds/999").status_code == 404


def test_review_saves_answer_and_score(client, db, monkeypatch):
    from app import llm as llm_mod

    seed_questions(db)
    r = client.post("/api/rounds").json()

    def fake_review(provider, title, points_md, answer_text):
        assert "HashMap" in title and "我的口述" in answer_text
        return {"score": 4, "missed": ["扩容"], "suggestions": "ok"}

    monkeypatch.setattr(llm_mod, "review_answer", fake_review)
    resp = client.post("/api/review", json={"roundId": r["id"], "key": "java:1",
                                            "answerText": "我的口述", "provider": "mock"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["score"] == 4 and data["error"] is None and data["saved"] is True
    detail = client.get(f"/api/rounds/{r['id']}").json()
    a = detail["attempts"][0]
    assert a["aiScore"] == 4 and a["aiFeedback"] == "ok"

    # LLM 失败 -> error 有值，但作答已保存
    def boom(*a, **kw):
        raise llm_mod.LLMError("x")

    monkeypatch.setattr(llm_mod, "review_answer", boom)
    resp = client.post("/api/review", json={"roundId": r["id"], "key": "java:2",
                                            "answerText": "要点B", "provider": "mock"})
    assert resp.json()["error"] == "x"
    detail = client.get(f"/api/rounds/{r['id']}").json()
    a2 = [a for a in detail["attempts"] if a["key"] == "java:2"][0]
    assert a2["aiFeedback"] == "" and a2["aiScore"] is None
    assert a2["answeredAt"] is not None  # 作答已落库


def test_summary_route(client, db, monkeypatch):
    from app import llm as llm_mod

    seed_questions(db)
    r = client.post("/api/rounds").json()
    client.post(f"/api/rounds/{r['id']}/attempts/bulk",
                json={"items": [{"key": "java:1", "self_grade": "fuzzy"}]})
    monkeypatch.setattr(llm_mod, "summarize_round",
                        lambda p, rows, prev: {"weak_points": "集合", "focus_next": "HashMap\nJVM", "compare_prev": "首轮"})
    s = client.post(f"/api/rounds/{r['id']}/summary", json={"provider": "mock"}).json()
    assert s["weakPoints"] == "集合" and s["roundNo"] == 1
    got = client.get(f"/api/rounds/{r['id']}/summary").json()
    assert got["weakPoints"] == "集合"
    # 无记录的轮次 400
    r2 = client.post("/api/rounds").json()
    assert client.post(f"/api/rounds/{r2['id']}/summary", json={"provider": "mock"}).status_code == 400


def test_recommend_weights(client, db):
    seed_questions(db)
    # 无任何记录：全部未测，weight 相同
    items = client.get("/api/recommend").json()
    assert len(items) == 2 and all(i["reason"] == "未测过" for i in items)
    r = client.post("/api/rounds").json()
    client.post(f"/api/rounds/{r['id']}/attempts/bulk",
                json={"items": [{"key": "java:1", "self_grade": "unknown"},
                                {"key": "java:2", "self_grade": "clear"}]})
    items = client.get("/api/recommend").json()
    assert items[0]["key"] == "java:1" and items[0]["weight"] == 5
    assert [i["key"] for i in items] == ["java:1", "java:2"]  # unknown(5) > clear(1)


def test_review_graceful_when_no_provider(client, db, monkeypatch):
    from app.config import settings as cfg

    seed_questions(db)
    r = client.post("/api/rounds").json()
    monkeypatch.setattr(cfg, "llm_providers", [])
    resp = client.post("/api/review", json={"roundId": r["id"], "key": "java:1",
                                            "answerText": "我的要点"})
    data = resp.json()
    assert resp.status_code == 200 and data["error"] and data["saved"] is True
    detail = client.get(f"/api/rounds/{r['id']}").json()
    a = [a for a in detail["attempts"] if a["key"] == "java:1"][0]
    assert a["answeredAt"] is not None  # 作答仍已落库
