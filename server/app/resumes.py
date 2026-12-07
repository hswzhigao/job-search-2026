"""Account-owned resume library with versioned text and optional source attachments."""

import codecs
import json
from datetime import datetime
from typing import Annotated
from urllib.parse import quote, unquote
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, StringConstraints, ValidationError
from sqlalchemy import DateTime, ForeignKey, LargeBinary, String, Text, delete, func, select, update
from sqlalchemy.dialects.mysql import LONGBLOB, MEDIUMTEXT
from sqlalchemy.orm import Mapped, Session, load_only, mapped_column
from starlette.concurrency import run_in_threadpool

from . import llm
from .accounts import UserAccount, utcnow, workspace_account
from .db import Base, get_db
from .interview_materials import MAX_TEXT, MAX_UPLOAD, extract_material
from .model_profiles import provider_config

router = APIRouter(prefix="/api/workspace", tags=["resume library"])
DEFAULT_LIMIT = 20
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
ResumeText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_TEXT)]
LongText = Text().with_variant(MEDIUMTEXT(), "mysql", "mariadb")


class ResumeQuota(Base):
    __tablename__ = "resume_quota"

    user_id: Mapped[str] = mapped_column(ForeignKey("user_account.id", ondelete="CASCADE"), primary_key=True)
    maximum: Mapped[int]


class Resume(Base):
    __tablename__ = "user_resume"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("user_account.id", ondelete="CASCADE"), index=True)
    title: Mapped[str] = mapped_column(String(120))
    revision: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    filename: Mapped[str | None] = mapped_column(String(240))
    content_type: Mapped[str | None] = mapped_column(String(64))
    source: Mapped[bytes | None] = mapped_column(LargeBinary().with_variant(LONGBLOB(), "mysql", "mariadb"),
                                                   deferred=True)


class ResumeVersion(Base):
    __tablename__ = "user_resume_version"

    resume_id: Mapped[str] = mapped_column(ForeignKey("user_resume.id", ondelete="CASCADE"), primary_key=True)
    revision: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(120))
    text: Mapped[str] = mapped_column(LongText)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class Draft(BaseModel):
    title: Title
    text: ResumeText


class Edit(Draft):
    revision: int = Field(ge=1)


class QuotaInput(BaseModel):
    maximum: int = Field(ge=1, le=50)


class Rewrite(BaseModel):
    provider: Annotated[str, StringConstraints(min_length=1, max_length=120)]
    revision: int = Field(ge=1)
    text: ResumeText
    instruction: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]
    template: Annotated[str, StringConstraints(strip_whitespace=True, max_length=10000)] = ""


def lock_account(db, user_id):
    db.execute(update(UserAccount).where(UserAccount.id == user_id).values(created_at=UserAccount.created_at))


def quota(db, user_id):
    return db.scalar(select(ResumeQuota.maximum).where(ResumeQuota.user_id == user_id)) or DEFAULT_LIMIT


def count(db, user_id):
    return db.scalar(select(func.count(Resume.id)).where(Resume.user_id == user_id))


def owned(db, user_id, resume_id):
    row = db.scalar(select(Resume).where(Resume.user_id == user_id, Resume.id == resume_id))
    if row is None:
        raise HTTPException(404, "找不到这份简历。")
    return row


def summary(row):
    return {"id": row.id, "title": row.title, "revision": row.revision, "filename": row.filename,
            "updated_at": row.updated_at.isoformat() + "Z", "has_original_pdf": row.content_type == "application/pdf"}


def version_info(version):
    return {"revision": version.revision, "title": version.title, "created_at": version.created_at.isoformat() + "Z"}


def create_resume(db, user_id, title, text, **attachment):
    lock_account(db, user_id)
    if count(db, user_id) >= quota(db, user_id):
        raise HTTPException(409, "简历数量已达上限，请在首页调整额度或删除旧简历。")
    row = Resume(id=str(uuid4()), user_id=user_id, title=title, revision=1, **attachment)
    db.add(row)
    db.flush()
    db.add(ResumeVersion(resume_id=row.id, revision=1, title=title, text=text))
    return row


@router.get("/resume-quota")
def get_quota(user=Depends(workspace_account), db: Session = Depends(get_db)):
    return {"maximum": quota(db, user.id), "used": count(db, user.id)}


@router.put("/resume-quota")
def set_quota(body: QuotaInput, user=Depends(workspace_account), db: Session = Depends(get_db)):
    lock_account(db, user.id)
    db.merge(ResumeQuota(user_id=user.id, maximum=body.maximum))
    db.commit()
    return {"maximum": body.maximum, "used": count(db, user.id)}


@router.get("/resumes")
def list_resumes(user=Depends(workspace_account), db: Session = Depends(get_db)):
    rows = db.scalars(select(Resume).where(Resume.user_id == user.id).order_by(Resume.updated_at.desc(), Resume.id.desc()))
    return [summary(row) for row in rows]


@router.post("/resumes", status_code=201)
def new_resume(body: Draft, user=Depends(workspace_account), db: Session = Depends(get_db)):
    row = create_resume(db, user.id, body.title, body.text)
    db.commit()
    return summary(row)


@router.post("/resumes/upload", status_code=201)
async def upload_resume(request: Request, user=Depends(workspace_account), db: Session = Depends(get_db)):
    user_id = user.id
    db.rollback()
    mime = request.headers.get("content-type", "").split(";", 1)[0].lower()
    filename = unquote(request.headers.get("x-resume-filename", "简历")).replace("\\", "/").rsplit("/", 1)[-1][:240]
    title = filename.rsplit(".", 1)[0][:120].strip() or "上传的简历"
    data = bytearray()
    async for chunk in request.stream():
        if len(data) + len(chunk) > MAX_UPLOAD:
            raise HTTPException(413, "每个文件最大 10 MB。")
        data.extend(chunk)
    source = bytes(data)

    def store():
        if mime in ("text/plain", "text/markdown"):
            try:
                text = codecs.decode(source, "utf-8-sig")
            except UnicodeError as exc:
                raise HTTPException(422, "请选择 UTF-8 编码的文本文件。") from exc
        else:
            text = extract_material(source, mime)
        try:
            body = Draft(title=title, text=text)
        except ValidationError as exc:
            raise HTTPException(422, "简历需要包含 1–30000 字的文字。") from exc
        with Session(db.get_bind()) as session:
            row = create_resume(session, user_id, body.title, body.text, filename=filename or "简历",
                                content_type=mime, source=source)
            session.commit()
            return summary(row)

    return await run_in_threadpool(store)


@router.get("/resumes/{resume_id}")
def get_resume(resume_id: str, revision: int | None = None, user=Depends(workspace_account), db: Session = Depends(get_db)):
    row = owned(db, user.id, resume_id)
    version = db.get(ResumeVersion, (row.id, revision if revision is not None else row.revision))
    if version is None:
        raise HTTPException(404, "找不到这个版本。")
    versions = db.scalars(select(ResumeVersion).options(load_only(ResumeVersion.title, ResumeVersion.created_at))
                          .where(ResumeVersion.resume_id == row.id).order_by(ResumeVersion.revision.desc()))
    return {**summary(row), "text": version.text, "selected": version_info(version),
            "versions": [version_info(item) for item in versions]}


@router.get("/resumes/{resume_id}/source")
def source_file(resume_id: str, user=Depends(workspace_account), db: Session = Depends(get_db)):
    row = owned(db, user.id, resume_id)
    if row.source is None:
        raise HTTPException(404, "这份简历没有原始附件。")
    return Response(row.source, media_type=row.content_type, headers={
        "Content-Disposition": "attachment; filename*=UTF-8''" + quote(row.filename, safe=""),
        "X-Content-Type-Options": "nosniff",
    })


@router.put("/resumes/{resume_id}")
def edit_resume(resume_id: str, body: Edit, user=Depends(workspace_account), db: Session = Depends(get_db)):
    row = owned(db, user.id, resume_id)
    saved = db.execute(update(Resume).where(Resume.id == row.id, Resume.user_id == user.id,
                                           Resume.revision == body.revision)
                       .values(title=body.title, revision=body.revision + 1, updated_at=utcnow()))
    if not saved.rowcount:
        raise HTTPException(409, "简历已更新，请重新打开后再保存。")
    db.add(ResumeVersion(resume_id=row.id, revision=body.revision + 1, title=body.title, text=body.text))
    db.commit()
    return summary(row)


@router.delete("/resumes/{resume_id}", status_code=204)
def delete_resume(resume_id: str, user=Depends(workspace_account), db: Session = Depends(get_db)):
    lock_account(db, user.id)
    row = owned(db, user.id, resume_id)
    db.execute(delete(ResumeVersion).where(ResumeVersion.resume_id == row.id))
    db.delete(row)
    db.commit()


HR_GUIDANCE = """用与目标岗位匹配的关键词提高可扫读性。相关个人 AI 项目放在醒目位置。
个人优势写领域、年限和能力。项目条目突出做法、个人贡献与已有证据支持的结果。
仅保留有依据的技能、工具、数据和履历。原文没有的数字、经历和技术不得补写。
将正文按结构清晰的 Markdown 排版。用户模板仅作为栏目顺序、标题与风格参考。"""


@router.post("/resumes/{resume_id}/rewrite")
def rewrite_resume(resume_id: str, body: Rewrite, user=Depends(workspace_account), db: Session = Depends(get_db)):
    row = owned(db, user.id, resume_id)
    if row.revision != body.revision:
        raise HTTPException(409, "简历已更新，请打开最新版本。")
    provider = provider_config(body.provider, db, user)
    db.rollback()

    try:
        draft = llm.chat(provider, HR_GUIDANCE, json.dumps({
            "原始简历": body.text, "用户的修改要求": body.instruction, "可选模板": body.template,
        }, ensure_ascii=False))
    except llm.LLMError as exc:
        raise HTTPException(502, "模型改写失败，请检查模型配置后重试。") from exc
    draft = draft.strip()
    if not 1 <= len(draft) <= MAX_TEXT:
        raise HTTPException(502, "模型草稿为空或超出简历字数上限。")
    return {"draft": draft, "revision": body.revision}
