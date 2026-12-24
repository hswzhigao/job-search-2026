from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, ForeignKeyConstraint, Integer, LargeBinary, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.mysql import MEDIUMBLOB, MEDIUMTEXT

from .db import Base


class QuestionSet(Base):
    __tablename__ = "question_set"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True)
    name: Mapped[str] = mapped_column(String(128))
    source_file: Mapped[str] = mapped_column(String(256))


class Question(Base):
    __tablename__ = "question"
    __table_args__ = (UniqueConstraint("set_id", "order_no"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    set_id: Mapped[int] = mapped_column(ForeignKey("question_set.id"))
    section: Mapped[str] = mapped_column(String(128), default="")
    order_no: Mapped[int] = mapped_column(Integer)
    title: Mapped[str] = mapped_column(Text)
    points_md: Mapped[str] = mapped_column(Text, default="")
    points_html: Mapped[str] = mapped_column(Text, default="")
    is_custom: Mapped[bool] = mapped_column(Boolean, default=False)
    content_hash: Mapped[str] = mapped_column(String(64), default="")
    active: Mapped[bool] = mapped_column(Boolean, default=True)


class Round(Base):
    __tablename__ = "round"
    id: Mapped[int] = mapped_column(primary_key=True)
    no: Mapped[int] = mapped_column(Integer, unique=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    note: Mapped[str] = mapped_column(String(256), default="")


class Attempt(Base):
    __tablename__ = "attempt"
    __table_args__ = (UniqueConstraint("round_id", "question_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    round_id: Mapped[int] = mapped_column(ForeignKey("round.id"))
    question_id: Mapped[int] = mapped_column(ForeignKey("question.id"))
    self_grade: Mapped[str | None] = mapped_column(String(16), nullable=True)  # clear/fuzzy/unknown
    answer_text: Mapped[str] = mapped_column(Text, default="")
    ai_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ai_feedback: Mapped[str] = mapped_column(Text, default="")
    model: Mapped[str | None] = mapped_column(String(64), nullable=True)
    answered_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class RoundSummary(Base):
    __tablename__ = "round_summary"
    id: Mapped[int] = mapped_column(primary_key=True)
    round_id: Mapped[int] = mapped_column(ForeignKey("round.id"), unique=True)
    weak_points: Mapped[str] = mapped_column(Text, default="")
    focus_next: Mapped[str] = mapped_column(Text, default="")
    compare_prev: Mapped[str] = mapped_column(Text, default="")
    model: Mapped[str] = mapped_column(String(64), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class NoteFields:
    """个人技术名词笔记；revision 防止多设备相互覆盖，删除可恢复。"""

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(200), default="")
    body: Mapped[str] = mapped_column(Text().with_variant(MEDIUMTEXT(), "mysql"), default="")
    revision: Mapped[int] = mapped_column(Integer, default=1)
    deleted: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime)
    updated_at: Mapped[datetime] = mapped_column(DateTime, index=True)


class TechNote(NoteFields, Base):
    __tablename__ = "tech_note"


class AccountNote(NoteFields, Base):
    __tablename__ = "account_note"
    owner_id: Mapped[str] = mapped_column(ForeignKey("user_account.id", ondelete="CASCADE"), primary_key=True)


class NoteAttachment(Base):
    __tablename__ = "account_note_attachment"
    __table_args__ = (
        ForeignKeyConstraint(["owner_id", "note_id"], ["account_note.owner_id", "account_note.id"],
                             ondelete="CASCADE"),
    )
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    owner_id: Mapped[str] = mapped_column(String(36))
    note_id: Mapped[str] = mapped_column(String(36))
    filename: Mapped[str] = mapped_column(String(255))
    size: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime)
    data: Mapped[bytes] = mapped_column(LargeBinary().with_variant(MEDIUMBLOB(), "mysql", "mariadb"),
                                        deferred=True)


class NoteAttachmentPart(Base):
    __tablename__ = "account_note_attachment_part"
    attachment_id: Mapped[str] = mapped_column(
        ForeignKey("account_note_attachment.id", ondelete="CASCADE"), primary_key=True)
    position: Mapped[int] = mapped_column(Integer, primary_key=True)
    data: Mapped[bytes] = mapped_column(LargeBinary().with_variant(MEDIUMBLOB(), "mysql", "mariadb"))


class InterviewSession(Base):
    __tablename__ = "interview_session"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    title: Mapped[str] = mapped_column(String(120))
    created_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime)
    revision: Mapped[int] = mapped_column(Integer, default=1)
    materials: Mapped[dict] = mapped_column(JSON)
    state: Mapped[dict] = mapped_column(JSON)
