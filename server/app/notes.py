"""技术笔记：文本按原样保存，所有修改以 revision 做原子条件更新。"""
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .db import get_db
from .models import TechNote


class NoteIn(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    revision: int = Field(ge=0)
    title: str = Field(default="", max_length=200)
    body: str = Field(default="", max_length=200_000)
    deleted: bool = False


def note_json(note: TechNote):
    def iso(dt):
        return dt.replace(tzinfo=timezone.utc).isoformat()
    return {
        "id": note.id, "title": note.title, "body": note.body,
        "revision": note.revision, "deleted": note.deleted,
        "createdAt": iso(note.created_at), "updatedAt": iso(note.updated_at),
    }


def notes_context(request: Request, response: Response):
    # 页面通过同源 Basic Auth 代理进入；X-Token 仍由后端验证。
    origin = request.headers.get("origin")
    if origin and origin.rstrip("/") != str(request.base_url).rstrip("/"):
        raise HTTPException(403, "cross-origin notes access denied")
    response.headers["Cache-Control"] = "no-store"


def build_notes_router(auth_dependency):
    router = APIRouter(prefix="/api/tech-notes", dependencies=[Depends(auth_dependency), Depends(notes_context)])

    @router.get("")
    def list_notes(include_deleted: bool = False, db: Session = Depends(get_db)):
        query = select(TechNote)
        if not include_deleted:
            query = query.where(TechNote.deleted.is_(False))
        return [note_json(n) for n in db.scalars(query.order_by(TechNote.updated_at.desc(), TechNote.id)).all()]

    @router.get("/{note_id}")
    def get_note(note_id: UUID, db: Session = Depends(get_db)):
        note = db.get(TechNote, str(note_id))
        if note is None:
            raise HTTPException(404, "note not found")
        return note_json(note)

    @router.put("/{note_id}")
    def save_note(note_id: UUID, body: NoteIn, db: Session = Depends(get_db)):
        key = str(note_id)
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        if body.revision == 0:
            note = TechNote(id=key, title=body.title, body=body.body, deleted=body.deleted,
                            revision=1, created_at=now, updated_at=now)
            db.add(note)
            try:
                db.commit()
            except IntegrityError:
                db.rollback()
                existing = db.get(TechNote, key)
                if existing is None:
                    raise
                # 创建响应丢失后可安全重试；不同内容绝不覆盖。
                if existing.title == body.title and existing.body == body.body and existing.deleted == body.deleted:
                    return note_json(existing)
                raise HTTPException(409, {"message": "note already exists", "current": note_json(existing)})
            return note_json(note)
        changed = db.execute(
            update(TechNote).where(TechNote.id == key, TechNote.revision == body.revision)
            .values(title=body.title, body=body.body, deleted=body.deleted,
                    revision=TechNote.revision + 1, updated_at=now)
            .execution_options(synchronize_session=False)
        ).rowcount
        if changed != 1:
            db.rollback()
            current = db.get(TechNote, key)
            if current is None:
                raise HTTPException(404, "note not found")
            raise HTTPException(409, {"message": "note changed on another device", "current": note_json(current)})
        db.commit()
        return note_json(db.get(TechNote, key))

    return router
