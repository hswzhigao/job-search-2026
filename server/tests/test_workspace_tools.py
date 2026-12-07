import socket

import httpx
from cryptography.fernet import Fernet

from app import listening, model_profiles, resumes
from app.model_profiles import ModelProfile
from .test_workspace import account_client

ROOT = "/api/workspace"


def test_personal_provider_encryption_selection_and_connection(db, client, monkeypatch):
    monkeypatch.setenv("MODEL_PROFILE_ENCRYPTION_KEY", Fernet.generate_key().decode())
    def resolver(host, *_args, **_kwargs):
        address = "10.0.0.2" if host == "private.example" else "8.8.8.8"
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (address, 443))]
    monkeypatch.setattr(model_profiles.socket, "getaddrinfo", resolver)
    sent = []
    def post(url, payload, headers, timeout):
        sent.append((url, payload, headers))
        return httpx.Response(200, request=httpx.Request("POST", url),
                              json={"choices":[{"message":{"content":"OK"}}]})
    monkeypatch.setattr(model_profiles, "post_to_personal_model", post)
    with account_client(db, "alice") as alice, account_client(db, "bob") as bob:
        body = {"base_url":"https://public.example/v1", "api_key":"my-api-key", "model":"my-model"}
        private = alice.put(ROOT+"/model",json={**body,"base_url":"https://private.example/v1"})
        assert private.status_code == 422
        saved = alice.put(ROOT+"/model",json=body)
        assert saved.json() == {"base_url":body["base_url"],"model":"my-model","has_api_key":True}
        assert "my-api-key" not in saved.text
        assert db.query(ModelProfile).one().encrypted_key != "my-api-key"
        assert bob.get(ROOT+"/model").json() is None
        assert alice.get(ROOT+"/providers").json()[0]["name"] == "personal-model"
        assert bob.get(ROOT+"/providers").json()[0]["name"] == "mock"
        assert alice.post(ROOT+"/model/test").json() == {"connected":True}
        assert sent[-1][2]["Authorization"] == "Bearer my-api-key"
        assert alice.put(ROOT+"/model",json={"base_url":body["base_url"],"model":"updated"}).is_success
        assert alice.put(ROOT+"/model",json={"base_url":"https://other.example/v1","model":"updated"}).status_code == 422
        assert alice.delete(ROOT+"/model").status_code == 204
        assert alice.get(ROOT+"/model").json() is None


def test_resume_upload_versions_rewrite_and_interview_link(db, client, monkeypatch):
    monkeypatch.setattr(resumes.llm, "chat", lambda *args, **kwargs: "## 改写后的简历")
    with account_client(db, "alice") as alice, account_client(db, "bob") as bob:
        assert alice.get(ROOT+"/resume-quota").json() == {"maximum":20,"used":0}
        assert alice.put(ROOT+"/resume-quota",json={"maximum":1}).is_success
        uploaded = alice.post(ROOT+"/resumes/upload", content="示例简历".encode(), headers={
            "Content-Type":"text/plain", "X-Resume-Filename":"demo.txt",
        })
        assert uploaded.status_code == 201, uploaded.text
        url = ROOT+"/resumes/"+uploaded.json()["id"]
        assert bob.get(url).status_code == 404
        assert bob.delete(url).status_code == 404
        assert bob.get(url+"/source").status_code == 404
        assert alice.get(url+"/source").text == "示例简历"
        assert alice.post(ROOT+"/resumes",json={"title":"another","text":"test"}).status_code == 409
        assert alice.get(url).json()["text"] == "示例简历"
        rewritten = alice.post(url+"/rewrite",json={"provider":"mock","revision":1,"text":"示例简历","instruction":"突出关键词"})
        assert rewritten.json() == {"draft":"## 改写后的简历","revision":1}
        assert alice.get(url).json()["revision"] == 1
        changed = alice.put(url,json={"title":"新版","text":rewritten.json()["draft"],"revision":1})
        assert changed.json()["revision"] == 2
        assert alice.put(url,json={"title":"旧版","text":"不会覆盖","revision":1}).status_code == 409
        assert alice.get(url+"?revision=1").json()["text"] == "示例简历"
        assert alice.get(url).json()["text"] == "## 改写后的简历"

        interview = {"title":"后端面试","jd":"Java","resume":"已上传文字","mode":"assistant","provider":"mock","save_resume":True}
        assert alice.post(ROOT+"/interviews",json=interview).status_code == 409
        assert alice.get(ROOT+"/interviews").json() == []
        assert alice.delete(url).status_code == 204
        assert alice.post(ROOT+"/interviews",json=interview).status_code == 201
        assert alice.get(ROOT+"/resumes").json()[0]["title"] == "后端面试"
        assert bob.get(ROOT+"/resumes").json() == []


def test_workspace_learning_audio_owner_and_voice(db, client, monkeypatch, tmp_path):
    manager = listening.TrackManager(tmp_path)
    monkeypatch.setattr(listening,"manager",manager)
    monkeypatch.setattr(manager,"start",lambda key: None)
    with account_client(db, "alice") as alice, account_client(db, "bob") as bob:
        endpoint = ROOT+"/listen/tracks"
        payload = {"title":"Redis 学习","voice":"yunjian","chapters":[{"label":"知识点","text":"缓存和数据库如何协作。"}]}
        response = alice.post(endpoint,json=payload)
        assert response.status_code == 200
        key = response.json()["id"]
        assert manager.read(key)["request"]["voice"] == "yunjian"
        assert alice.post(endpoint,json=payload).json()["id"] == key
        assert alice.get(endpoint+"/"+key).status_code == 200
        assert bob.get(endpoint+"/"+key).status_code == 404
        assert bob.get(endpoint+"/"+key+"/file").status_code == 404
        assert client.get("/api/listen/tracks/"+key).status_code == 404
        assert alice.post(endpoint,json={**payload,"voice":"xiaoxiao"}).json()["id"] != key
