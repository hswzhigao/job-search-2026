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
