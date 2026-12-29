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

def test_multiple_models_and_stable_selection(db, client, monkeypatch):
    monkeypatch.setenv("MODEL_PROFILE_ENCRYPTION_KEY", Fernet.generate_key().decode())
    monkeypatch.setattr(model_profiles.socket, "getaddrinfo",
                        lambda *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", 443))])
    calls = []
    def post(url, payload, headers, timeout):
        calls.append((url, payload["model"], headers["Authorization"]))
        return httpx.Response(200, request=httpx.Request("POST", url),
                              json={"choices":[{"message":{"content":"OK"}}]})
    monkeypatch.setattr(model_profiles, "post_to_personal_model", post)
    path = ROOT + "/models"
    assert client.get(path).status_code == 401
    with account_client(db, "a") as a, account_client(db, "b") as b:
        old = dict(base_url="https://api.deepseek.com", model="deepseek", api_key="original")
        first = dict(base_url="https://api.openai.com/v1/", model="gpt-example", api_key="first-key")
        second = dict(base_url="https://openrouter.ai/api/v1", model="openai/gpt-example", api_key="second-key")
        assert a.put(ROOT+"/model", json=old).is_success
        assert a.post(path, json={**first, "api_key":""}).status_code == 422
        assert a.post(path, json=first).status_code == 201
        assert a.post(path, json=first).status_code == 409
        assert a.post(path, json=second).is_success
        assert a.post(path, json={**second, "model":"another"}).is_success
        response = a.get(path)
        assert "first-key" not in response.text and "encrypted_key" not in response.text
        assert db.query(model_profiles.AdditionalModel).first().encrypted_key not in ["first-key","second-key"]
        rows = response.json()
        assert len(rows)==4 and rows[0]["default"] and rows[0]["label"]=="DeepSeek"
        name = next(r["name"] for r in rows if r["label"]=="OpenAI")
        uri = path+"/"+name
        assert b.get(path).json()==[]
        assert b.post(uri+"/default").status_code == 404
        assert b.post(uri+"/test").status_code == 404
        assert b.put(uri, json=first).status_code == 404
        assert b.delete(uri).status_code == 404
        assert a.post(uri+"/default").json()[0]["name"]==name
        assert a.get(ROOT+"/providers").json()[0]["name"]==name
        assert a.post(path+"/personal-model/test").is_success
        assert calls[-1][2]=="Bearer original"
        assert a.put(uri, json={**second,"api_key":None, "model":"different"}).status_code==422
        assert a.put(uri, json={**first, "api_key":"", "model":"changed"}).is_success
        assert a.post(uri+"/test").is_success
        assert calls[-1]==("https://api.openai.com/v1/chat/completions","changed","Bearer first-key")
        assert a.delete(uri).json()[0]["name"]=="personal-model"
        assert a.post(uri+"/test").status_code==404
        assert a.get(ROOT+"/model").json()["model"]=="deepseek"
        assert a.delete(path+"/personal-model").is_success
        assert len(a.get(path).json())==2
        assert len(b.get(ROOT+"/providers").json())==1
        assert a.get(path).json()[0]["default"]


def test_review_filters_unanchored_overlapping_and_numeric_changes():
    import json
    pairs = [("负责维护", "维护"), ("维护", "维护服务"), ("不存在", "新增"),
             ("参与", "协助"), ("处理5人", "处理8人"), ("排查超时问题", "排查超时")]
    result = resumes.review_edits("参与参与 负责维护 处理5人 排查超时问题", json.dumps({
        "edits": [dict(before=a, after=b, reason="精简") for a, b in pairs]
    }))
    assert [e["after"] for e in result["edits"]] == ["维护", "排查超时"]
    assert result["skipped"] == 4


def test_review_is_read_only(db, client, monkeypatch):
    with account_client(db, "writer") as user:
        row = user.post(ROOT+"/resumes", json={"title":"测试", "text":"负责维护"}).json()
        url = ROOT+"/resumes/"+row["id"]
        body = dict(provider="mock", revision=1, text="负责维护", instruction="精简", review=True)
        monkeypatch.setattr(resumes.llm, "chat", lambda *_: "invalid")
        assert user.post(url+"/rewrite", json=body).status_code == 502
        monkeypatch.setattr(resumes.llm, "chat", lambda *_: '{"edits":[]}')
        assert user.post(url+"/rewrite", json=body).json() == {"edits": [], "skipped": 0}
        assert user.get(url).json()["revision"] == 1
