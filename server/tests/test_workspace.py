import hashlib
import secrets
from datetime import timedelta
from uuid import uuid4

from fastapi.testclient import TestClient

from app.accounts import UserAccount, UserSession, utcnow
from app.main import app

ORIGIN = "https://testserver"
WORKSPACE_INTERVIEWS = "/api/workspace/interviews"
MATERIALS = {"title": "Mock interview", "jd": "Backend engineer", "mode": "assistant", "provider": "mock"}


def account_client(db, username):
    user_id = str(uuid4())
    token = secrets.token_urlsafe(32)
    db.add(UserAccount(id=user_id, username=username))
    db.flush()
    db.add(UserSession(
        digest=hashlib.sha256(token.encode()).hexdigest(),
        user_id=user_id,
        expires_at=utcnow() + timedelta(minutes=5),
    ))
    db.commit()
    browser = TestClient(app, base_url=ORIGIN, headers={"Origin": ORIGIN, "X-Account-Request": "1"})
    browser.cookies.set("__Host-jobsearch_session", token)
    return browser


def test_workspace_scopes_interviews_and_rejects_legacy_credentials(db, client):
    assert client.get("/api/workspace/verify").status_code == 401
    assert client.get("/api/workspace/home").status_code == 401
    legacy = client.post("/api/interviews", json=MATERIALS)
    assert legacy.status_code == 201
    legacy_id = legacy.json()["id"]

    with account_client(db, "alice") as alice, account_client(db, "bob") as bob:
        assert alice.get("/api/workspace/verify").status_code == 204
        assert alice.get("/api/interviews").status_code == 401
        assert alice.post(WORKSPACE_INTERVIEWS, json=MATERIALS,
                          headers={"Origin": "https://elsewhere.test"}).status_code == 403
        created = alice.post(WORKSPACE_INTERVIEWS, json=MATERIALS)
        assert created.status_code == 201
        alice_id = created.json()["id"]
        assert alice.get(f"{WORKSPACE_INTERVIEWS}/{alice_id}").status_code == 200
        assert [row["id"] for row in alice.get(WORKSPACE_INTERVIEWS).json()] == [alice_id]
        assert [row["id"] for row in client.get("/api/interviews").json()] == [legacy_id]
        assert client.get(f"/api/interviews/{alice_id}").status_code == 404
        assert alice.get(f"{WORKSPACE_INTERVIEWS}/{legacy_id}").status_code == 404

        home = alice.get("/api/workspace/home").json()
        assert home["user"]["username"] == "alice"
        assert home["interview_count"] == 1
        assert [row["id"] for row in home["recent_interviews"]] == [alice_id]
        assert bob.get("/api/workspace/home").json()["interview_count"] == 0
        assert bob.get(WORKSPACE_INTERVIEWS).json() == []
        assert bob.get(f"{WORKSPACE_INTERVIEWS}/{alice_id}").status_code == 404
        for action in ("ask", "answer", "skip", "finish", "report"):
            response = bob.post(
                f"{WORKSPACE_INTERVIEWS}/{alice_id}/{action}",
                json={"revision": 1, "question": "Why?", "answer": "Trade-offs"},
            )
            assert response.status_code == 404, action


def test_home_resume_summaries_and_navigation_are_scoped(db, client):
    with account_client(db, "candidate") as candidate, account_client(db, "other") as other:
        response = candidate.post("/api/workspace/resumes", json={"title":"Java", "text":"private body"})
        assert response.status_code == 201
        home = candidate.get("/api/workspace/home").json()
        assert home["recent_resumes"][0]["title"] == "Java"
        assert "text" not in home["recent_resumes"][0]
        assert other.get("/api/workspace/home").json()["recent_resumes"] == []
        navigation = candidate.get("/api/workspace/navigation").json()
        assert navigation == {"user":home["user"], "modules":home["modules"]}
        assert client.get("/api/workspace/navigation").status_code == 401
