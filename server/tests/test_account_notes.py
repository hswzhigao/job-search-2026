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


def test_note_files_roundtrip_trash_and_isolation(client, db, monkeypatch):
    from urllib.parse import quote
    from app import notes

    with account_client(db, "a") as a, account_client(db, "b") as b:
        def path(browser):
            return "/api/workspace/notes/" + browser.get("/api/account/me").json()["id"] + "/"

        note_id = str(uuid4())
        note = path(a) + note_id
        files = note + "/attachments"
        other = path(b) + note_id
        second = path(a) + str(uuid4())
        encoded = quote('笔记 + 草稿 1.pdf')
        headers = {"X-File-Name": encoded}
        data = b"%PDF-1.7\x00\xff"

        def upload(user=a, payload=data):
            return user.post(files, content=payload, headers=headers)

        assert client.get(files).status_code == 401
        assert upload().status_code == 404
        for user, target in [(a, note), (a, second), (b, other)]:
            assert user.put(target, json={"revision":0, "body":"test"}).is_success
        assert upload(b).status_code == 403
        assert upload(payload=b"").status_code == 422
        assert a.post(files, content=data, headers={"X-File-Name":"..%2Ffile"}).status_code == 422
        monkeypatch.setattr(notes, "MAX_ATTACHMENT", len(data))
        assert upload(payload=data+b"x").status_code == 413
        created = upload()
        assert created.status_code == 201
        first = created.json()
        assert first["size"] == len(data) and first["name"] == "笔记 + 草稿 1.pdf"
        assert a.get(files).json() == [first]
        assert a.get(note).json()["revision"] == 1
        assert upload(payload=b"second").json()["id"] != first["id"]
        assert len(a.get(files).json()) == 2
        url = files + "/" + first["id"]
        response = a.get(url)
        assert response.content == data
        assert response.headers["content-disposition"] == "attachment; filename*=UTF-8''" + encoded
        assert response.headers["content-type"] == "application/octet-stream"
        assert "no-store" in response.headers["cache-control"]
        assert b.get(url).status_code == 403
        for user, target in [(a, second), (b, other)]:
            wrong = target + "/attachments/" + first["id"]
            assert user.get(wrong).status_code == user.delete(wrong).status_code == 404
        assert a.put(note, json={"revision":1, "deleted":True}).is_success
        assert a.get(url).content == data
        assert upload().status_code == a.delete(url).status_code == 409
        assert a.put(note, json={"revision":2, "deleted":False}).is_success
        assert a.delete(url).status_code == 204
        assert a.get(url).status_code == 404
        assert len(a.get(files).json()) == 1

def test_note_file_parts_limits_and_previous_format(client, db, monkeypatch):
    from app import notes
    from app.models import NoteAttachment, NoteAttachmentPart

    assert notes.MAX_ATTACHMENT == 100 * 1024 * 1024
    with account_client(db, "learner") as user:
        owner = user.get("/api/account/me").json()["id"]
        path = f"/api/workspace/notes/{owner}/{uuid4()}"
        assert user.put(path, json={"revision":0}).is_success
        path += "/attachments"
        headers = {"X-File-Name":"exercise.zip"}
        def post(data):
            return user.post(path, headers=headers, content=data)

        data = bytes(range(255)) + b"\xff" * 14
        old = post(data)
        assert old.status_code == 201
        # Exercise both the declared and streamed boundary without allocating 100 MB per test.
        too_big = {**headers, "Content-Length":str(notes.MAX_ATTACHMENT + 1)}
        assert user.post(path, headers=too_big, content=b"x").status_code == 413
        monkeypatch.setattr(notes, "MAX_ATTACHMENT", len(data))
        monkeypatch.setattr(notes, "PART_SIZE", 64)
        assert post(data + b"x").status_code == 413
        assert post(iter([data, b"x"])).status_code == 413
        assert user.get(path + "/" + old.json()["id"]).content == data
        result = post(data)
        assert result.status_code == 201
        url = path + "/" + result.json()["id"]
        assert db.query(NoteAttachmentPart).count() == 5
        download = user.get(url)
        assert download.content == data
        assert int(download.headers["content-length"]) == len(data)
        assert user.delete(url).status_code == 204
        assert db.query(NoteAttachmentPart).count() == 0
        assert db.get(NoteAttachment, result.json()["id"]) is None
        assert user.get(url).status_code == 404
        assert user.get(path + "/" + old.json()["id"]).content == data
        assert user.get(path).json() == [old.json()]
