"""Resumable PDF import. Each acknowledged chunk commits before returning its offset."""

import hashlib
from datetime import datetime, timedelta
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import Boolean, DateTime, ForeignKey, LargeBinary, String, UniqueConstraint, delete, func, select
from sqlalchemy.dialects.mysql import MEDIUMBLOB
from sqlalchemy.orm import Mapped, Session, mapped_column
from starlette.concurrency import run_in_threadpool

from .accounts import utcnow, workspace_account
from .db import Base, get_db
from .interview_materials import MAX_UPLOAD, extract_material, material_extension
from .resumes import Resume, create_resume, lock_account, summary

router = APIRouter(prefix="/api/workspace/resume-pdf-uploads", tags=["PDF uploads"])
CHUNK_BYTES = 512 * 1024
UPLOAD_LIFETIME = timedelta(days=1)
PDF = "application/pdf"


class PdfUpload(Base):
    __tablename__ = "resume_pdf_upload"
    __table_args__ = (UniqueConstraint("user_id", "fingerprint"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("user_account.id", ondelete="CASCADE"), index=True)
    fingerprint: Mapped[str] = mapped_column(String(64))
    digest: Mapped[str] = mapped_column(String(64))
    filename: Mapped[str] = mapped_column(String(240))
    size: Mapped[int]
    offset: Mapped[int] = mapped_column(default=0)
    complete: Mapped[bool] = mapped_column(Boolean, default=False)
    resume_id: Mapped[str | None] = mapped_column(ForeignKey("user_resume.id", ondelete="SET NULL"))
    touched_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)


class PdfChunk(Base):
    __tablename__ = "resume_pdf_upload_chunk"

    upload_id: Mapped[str] = mapped_column(ForeignKey("resume_pdf_upload.id", ondelete="CASCADE"), primary_key=True)
    offset: Mapped[int] = mapped_column(primary_key=True)
    data: Mapped[bytes] = mapped_column(LargeBinary().with_variant(MEDIUMBLOB(), "mysql", "mariadb"))


class FileInput(BaseModel):
    filename: Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=240)]
    size: int = Field(ge=5, le=MAX_UPLOAD)
    sha256: Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{64}$")]


class BatchInput(BaseModel):
    files: list[FileInput] = Field(min_length=1, max_length=5)


def identify(db, owner, upload_id):
    upload = db.scalar(select(PdfUpload).where(PdfUpload.id == upload_id, PdfUpload.user_id == owner))
    if upload is None or upload.touched_at < utcnow() - UPLOAD_LIFETIME:
        raise HTTPException(404, "续传记录已失效，请重新选择该文件。")
    return upload


def upload_info(upload):
    return {"id": upload.id, "offset": upload.offset, "size": upload.size,
            "complete": upload.complete, "resume_id": upload.resume_id, "chunk_bytes": CHUNK_BYTES}


def lock_fresh(db, owner):
    db.rollback()
    lock_account(db, owner)


def prune(db, owner):
    stale = select(PdfUpload.id).where(PdfUpload.user_id == owner,
                                       PdfUpload.touched_at < utcnow() - UPLOAD_LIFETIME)
    db.execute(delete(PdfChunk).where(PdfChunk.upload_id.in_(stale)))
    db.execute(delete(PdfUpload).where(PdfUpload.id.in_(list(db.scalars(stale)))))


@router.post("")
def initialize(body: BatchInput, user=Depends(workspace_account), db: Session = Depends(get_db)):
    owner = user.id
    files = []
    for item in body.files:
        filename = item.filename.replace("\\", "/").rsplit("/", 1)[-1]
        if not filename.lower().endswith(".pdf") or any(ord(c) < 32 for c in filename):
            raise HTTPException(422, "请选择有效的 PDF 文件名。")
        fingerprint = hashlib.sha256(f"{item.sha256}:{item.size}:{filename}".encode()).hexdigest()
        files.append((item, filename, fingerprint))

    lock_fresh(db, owner)
    prune(db, owner)
    pending = db.scalar(select(func.count(PdfUpload.id)).where(PdfUpload.user_id == owner, PdfUpload.complete.is_(False)))
    result = []
    for item, filename, fingerprint in files:
        row = db.scalar(select(PdfUpload).where(PdfUpload.user_id == owner, PdfUpload.fingerprint == fingerprint))
        if row is None or (row.complete and (not row.resume_id or db.get(Resume, row.resume_id) is None)):
            if pending >= 5:
                raise HTTPException(409, "已有 5 份 PDF 等待上传。请重选原文件继续，或在上传面板放弃旧任务。")
            if row is None:
                row = PdfUpload(id=str(uuid4()), user_id=owner, fingerprint=fingerprint, digest=item.sha256,
                                filename=filename, size=item.size)
                db.add(row)
            else:
                row.offset = 0
                row.complete = False
                row.resume_id = None
            pending += 1
        row.touched_at = utcnow()
        db.flush()
        result.append(upload_info(row))
    db.commit()
    return {"uploads": result}


@router.get("")
def pending_uploads(user=Depends(workspace_account), db: Session = Depends(get_db)):
    uploads = db.scalars(select(PdfUpload).where(PdfUpload.user_id == user.id, PdfUpload.complete.is_(False),
                                               PdfUpload.touched_at >= utcnow() - UPLOAD_LIFETIME))
    return [{**upload_info(item), "filename": item.filename} for item in uploads]


@router.get("/{upload_id}")
def status(upload_id: str, user=Depends(workspace_account), db: Session = Depends(get_db)):
    return upload_info(identify(db, user.id, upload_id))


@router.put("/{upload_id}/chunk")
async def put_chunk(upload_id: str, offset: int, request: Request,
                    user=Depends(workspace_account), db: Session = Depends(get_db)):
    owner = user.id
    db.rollback()
    content = bytearray()
    async for data in request.stream():
        if len(content) + len(data) > CHUNK_BYTES:
            raise HTTPException(413, "分片最多 512 KB。")
        content.extend(data)
    if offset < 0 or not content:
        raise HTTPException(422, "分片为空或位置无效。")

    def append():
        with Session(db.get_bind()) as transaction:
            lock_account(transaction, owner)
            row = identify(transaction, owner, upload_id)
            if row.complete or row.offset != offset:
                return upload_info(row)
            expected = min(CHUNK_BYTES, row.size - offset)
            if len(content) != expected:
                raise HTTPException(422, "分片长度与文件进度不符。")
            if offset == 0:
                material_extension(PDF, content[:12])
            transaction.add(PdfChunk(upload_id=row.id, offset=offset, data=bytes(content)))
            row.offset += len(content)
            row.touched_at = utcnow()
            result = upload_info(row)
            transaction.commit()
            return result

    return await run_in_threadpool(append)


@router.post("/{upload_id}/finish")
def finish(upload_id: str, user=Depends(workspace_account), db: Session = Depends(get_db)):
    owner = user.id
    row = identify(db, owner, upload_id)
    if row.complete:
        resume = db.get(Resume, row.resume_id) if row.resume_id else None
        if resume is None:
            raise HTTPException(404, "导入的简历已删除。")
        return summary(resume)
    if row.offset != row.size:
        raise HTTPException(409, "PDF 还未传完，请继续上传。")
    chunks = db.scalars(select(PdfChunk.data).where(PdfChunk.upload_id == row.id).order_by(PdfChunk.offset))
    source = b"".join(chunks)
    digest, filename = row.digest, row.filename
    db.rollback()
    if hashlib.sha256(source).hexdigest() != digest:
        raise HTTPException(422, "PDF 内容校验失败，请放弃该任务后重新选择文件。")
    text = extract_material(source, PDF)
    title = filename[:-4][:120].strip() or "上传的简历"
    lock_account(db, owner)
    row = identify(db, owner, upload_id)
    if row.complete:
        resume = db.get(Resume, row.resume_id) if row.resume_id else None
        if resume is None:
            raise HTTPException(404, "导入的简历已删除。")
        return summary(resume)
    resume = create_resume(db, owner, title, text, filename=filename, content_type=PDF, source=source)
    row.resume_id = resume.id
    row.complete = True
    row.touched_at = utcnow()
    db.execute(delete(PdfChunk).where(PdfChunk.upload_id == row.id))
    db.commit()
    return summary(resume)


@router.delete("/{upload_id}", status_code=204)
def discard(upload_id: str, user=Depends(workspace_account), db: Session = Depends(get_db)):
    owner = user.id
    lock_fresh(db, owner)
    row = identify(db, owner, upload_id)
    if row.complete:
        return
    db.execute(delete(PdfChunk).where(PdfChunk.upload_id == row.id))
    db.delete(row)
    db.commit()
