import hashlib
import json

from fastapi import HTTPException
from sqlalchemy import select

from app import resume_match, resume_pdf_uploads
from app.resume_pdf import imported_layout, render_pdf
from app.resume_pdf_uploads import CHUNK_BYTES, PdfChunk
from .test_workspace import account_client

ROOT = "/api/workspace"
UPLOAD = ROOT + "/resume-pdf-uploads"


def item(source, filename="原件.pdf"):
    return {"filename": filename, "sha256": hashlib.sha256(source).hexdigest(), "size": len(source)}


def test_batch_upload_resumes_at_committed_offset_and_finalization_is_idempotent(client, db, monkeypatch):
    original = b"%PDF-1.7\n" + b"x" * (CHUNK_BYTES + 21)
    attempts = []
    def extract(source, mime):
        assert source == original and mime == "application/pdf"
        attempts.append(True)
        if len(attempts) == 1:
            raise HTTPException(503, "识别暂时失败")
        return "## 项目经历\n使用 Java 与 Redis 实现缓存查询。"

    monkeypatch.setattr(resume_pdf_uploads, "extract_material", extract)
    with account_client(db, "alice") as alice, account_client(db, "bob") as bob:
        entry = item(original)
        assert alice.post(UPLOAD, json={"files": [entry]*6}).status_code == 422
        initialized = alice.post(UPLOAD, json={"files": [entry]})
        state = initialized.json()["uploads"][0]
        url = UPLOAD + "/" + state["id"]
        assert bob.get(url).status_code == 404
        assert alice.get(UPLOAD).json()[0]["filename"] == entry["filename"]
        assert alice.post(url+"/finish").status_code == 409
        first = original[:CHUNK_BYTES]
        assert alice.put(url+"/chunk?offset=0", content=first).json()["offset"] == CHUNK_BYTES
        assert alice.put(url+"/chunk?offset=0", content=first).json()["offset"] == CHUNK_BYTES
        rebuilt = alice.post(UPLOAD, json={"files": [entry]}).json()["uploads"][0]
        assert rebuilt["id"] == state["id"] and rebuilt["offset"] == CHUNK_BYTES
        assert alice.put(url+f"/chunk?offset={CHUNK_BYTES}", content=original[CHUNK_BYTES:]).json()["offset"] == len(original)
        assert alice.post(url+"/finish").status_code == 503
        assert alice.get(url).json()["offset"] == len(original)
        done = alice.post(url+"/finish")
        assert done.status_code == 200
        saved = done.json()
        assert saved["has_original_pdf"] is True
        assert alice.post(url+"/finish").json()["id"] == saved["id"]
        assert len(alice.get(ROOT+"/resumes").json()) == 1
        assert not list(db.scalars(select(PdfChunk.upload_id)))

        pdf = ROOT+"/resumes/"+saved["id"]+"/pdf"
        assert alice.get(pdf+"?original=true").content == original
        download = alice.get(pdf+"?original=true&download=true")
        assert download.headers["Content-Disposition"].startswith("attachment")
        chunk = alice.get(pdf+"?original=true",headers={"Range":"bytes=0-7"})
        assert chunk.status_code == 206 and chunk.content == original[:8]
        assert bob.get(pdf+"?original=true").status_code == 404
        assert bob.get(pdf+"?download=true").status_code == 404
        export = alice.get(pdf+"?revision=1&download=true")
        assert export.headers["Content-Type"] == "application/pdf"
        assert export.content.startswith(b"%PDF")
        assert alice.head(pdf+"?revision=1").headers["Content-Length"] == str(len(export.content))
        assert alice.get(pdf+"?revision=4").status_code == 404


def test_pdf_render_is_stable_for_separate_range_requests():
    args = ("后端工程师简历", "# 项目经历\n- Java、Redis 与 MySQL")
    assert render_pdf(*args) == render_pdf(*args)
    content = "# 林晓\n专业技能\n- Java / Python\n## 工作经历\n负责系统上线"
    assert render_pdf("内部文件名称", content) == render_pdf("林晓", content)


def test_jd_match_uses_only_owned_resume_and_aggregates_scores(client, db, monkeypatch):
    result = dict(role_fit=85, technical_fit=80, evidence_quality=70, summary="岗位方向匹配。",
                  matched=[{"requirement":"Java", "evidence":"负责 Java 查询接口"}], gaps=[],
                  edits=["补充查询耗时证据"], interview_topics=["索引与分页"])
    def response(provider, system, user, **kwargs):
        assert json.loads(user)["简历正文"] == "负责 Java 查询接口"
        return json.dumps(result)
    monkeypatch.setattr(resume_match.llm, "chat", response)
    with account_client(db, "alice") as alice, account_client(db, "bob") as bob:
        saved = alice.post(ROOT+"/resumes",json={"title":"Java 简历","text":"负责 Java 查询接口"}).json()
        payload = {"resume_id":saved["id"],"provider":"mock","jd":"资深 Java 开发，能优化查询路径并验证接口延迟。"}
        response = alice.post(ROOT+"/jd-match", json=payload)
        assert response.status_code == 200
        assert response.json()["score"] == 80
        assert response.json()["resume_revision"] == 1
        assert bob.post(ROOT+"/jd-match", json=payload).status_code == 404
        updated = alice.put(ROOT+"/resumes/"+saved["id"], json={"title":"新版","text":"新的履历内容","revision":1})
        assert updated.is_success
        pinned = {**payload, "resume_revision":1}
        assert alice.post(ROOT+"/jd-match", json=pinned).json()["resume_revision"] == 1
        assert bob.post(ROOT+"/jd-match", json=pinned).status_code == 404
        assert alice.post(ROOT+"/jd-match", json={**payload, "resume_revision":3}).status_code == 404


def test_imported_pdf_uses_document_heading_and_keeps_unrelated_numbers():
    source = "林晓 · AI 工程师\n工作经历\n示例内容\n\n      1\n\n项目经历\n示例内容\n\n      2"
    title, body = imported_layout("内部草稿", source, "内部草稿.pdf")
    assert title == "林晓 · AI 工程师"
    assert "1" not in body and "2" not in body
    assert imported_layout("手动标题", "个人优势\n\n2", "内部草稿.pdf") == ("手动标题", "个人优势\n\n2")
