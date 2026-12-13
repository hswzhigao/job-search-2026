from uuid import uuid4

from app import llm
from .test_workspace import account_client


def test_profile_and_personal_notes(client, db, monkeypatch):
    with account_client(db, "alice") as alice, account_client(db, "bob") as bob:
        user = alice.get("/api/account/me").json()
        profile = dict(account_id=user["id"], username="alice2", display_name="小林", email="alice@example.org")
        assert alice.post("/api/account/profile", json=profile).json()["display_name"] == "小林"
        assert alice.post("/api/account/profile", json={**profile, "username":"bob"}).status_code == 409
        assert alice.get("/api/account/me").json()["username"] == "alice2"
        assert bob.post("/api/account/profile", json=profile).status_code == 409
        root = "/api/workspace/notes/" + user["id"]
        other = "/api/workspace/notes/" + bob.get("/api/account/me").json()["id"]
        key = "/" + str(uuid4())
        assert client.get(root).status_code == 401
        note = {"body":"private", "revision":0}
        assert alice.put(root + key, json=note).status_code == 200
        # A repeated export is safe, including after the user changes the note.
        assert alice.put(root + key, json=note).json()["revision"] == 1
        assert alice.put(root + key, json={**note, "body":"different"}).status_code == 409
        assert alice.get(root + key).json()["body"] == "private"
        assert bob.get(root).status_code == 403
        assert bob.get(other).json() == []
        assert bob.put(other + key, json={**note, "revision":1}).status_code == 404
        assert bob.put(other + key, json={**note, "body":"mine"}).status_code == 200
        assert alice.put(root + key, json={**note, "revision":1, "deleted":True}).status_code == 200
        assert bob.get(other + key).json()["body"] == "mine"
        assert alice.get(root).json() == []
        assert client.get("/api/tech-notes").json() == []
        monkeypatch.setattr(llm, "chat", lambda provider, prompt, text, timeout: "译文")
        result = alice.post(root + "/translate", json={"provider":"mock", "text":"Hello", "target":"简体中文"})
        assert result.json() == {"text":"译文"}
