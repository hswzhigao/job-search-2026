import hmac
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import schemas, sync as syncmod
from .config import settings
from .db import SessionLocal, get_db, init_db
from .models import Attempt, Question, QuestionSet, Round


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    if settings.sync_dir:
        db = SessionLocal()
        try:
            print("[sync]", syncmod.sync_all(settings.sync_dir, db))
        finally:
            db.close()
    yield


app = FastAPI(title="selftest-server", lifespan=lifespan)
# 前端可能是 file:// 打开的单文件页，放开 CORS；真正的鉴权靠 X-Token
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def require_token(x_token: str = Header(default="")):
    if not hmac.compare_digest(x_token, settings.app_token):
        raise HTTPException(401, "unauthorized")


def resolve_question(db: Session, key: str) -> tuple[Question, QuestionSet]:
    code, sep, no = key.rpartition(":")
    if not sep or not code or not no.isdigit():
        raise HTTPException(422, f"bad question key: {key}")
    row = (
        db.execute(
            select(Question, QuestionSet)
            .join(QuestionSet, Question.set_id == QuestionSet.id)
            .where(QuestionSet.code == code, Question.order_no == int(no))
        )
        .first()
    )
    if row is None:
        raise HTTPException(404, f"question not found: {key}")
    return row


def active_total(db: Session) -> int:
    return db.query(Question).filter(Question.active.is_(True)).count()


@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/questions", dependencies=[Depends(require_token)])
def list_questions(db: Session = Depends(get_db)):
    rows = (
        db.execute(
            select(Question, QuestionSet)
            .join(QuestionSet, Question.set_id == QuestionSet.id)
            .where(Question.active.is_(True))
            .order_by(QuestionSet.id, Question.order_no)
        )
        .all()
    )
    return [
        {
            "key": f"{s.code}:{q.order_no}",
            "setCode": s.code,
            "setName": s.name,
            "section": q.section,
            "orderNo": q.order_no,
            "title": q.title,
            "pointsMd": q.points_md,
            "pointsHtml": q.points_html,
            "isCustom": q.is_custom,
        }
        for q, s in rows
    ]


@app.post("/api/questions", dependencies=[Depends(require_token)])
def add_custom(body: schemas.CustomQuestionIn, db: Session = Depends(get_db)):
    import markdown as _md

    s = db.query(QuestionSet).filter_by(code=body.set_code).one_or_none()
    if s is None:
        raise HTTPException(404, f"unknown set: {body.set_code}")
    if not body.title.strip():
        raise HTTPException(422, "title required")
    next_no = (db.query(func.max(Question.order_no)).filter_by(set_id=s.id).scalar() or 0) + 1
    q = Question(
        set_id=s.id,
        order_no=next_no,
        section=body.section,
        title=body.title.strip(),
        points_md=body.points_md,
        is_custom=True,
        active=True,
        points_html=_md.markdown(body.points_md, extensions=["tables"]) if body.points_md else "",
    )
    db.add(q)
    db.commit()
    return {"key": f"{s.code}:{q.order_no}"}


def round_json(r: Round, total: int) -> dict:
    return {
        "id": r.id,
        "no": r.no,
        "startedAt": r.started_at.isoformat() if r.started_at else None,
        "finishedAt": r.finished_at.isoformat() if r.finished_at else None,
        "note": r.note,
        "total": total,
    }


@app.post("/api/rounds", dependencies=[Depends(require_token)])
def create_round(note: str = "", db: Session = Depends(get_db)):
    r = Round(no=(db.query(func.max(Round.no)).scalar() or 0) + 1, note=note)
    db.add(r)
    db.commit()
    db.refresh(r)
    return round_json(r, active_total(db))


@app.get("/api/rounds", dependencies=[Depends(require_token)])
def list_rounds(db: Session = Depends(get_db)):
    total = active_total(db)
    return [round_json(r, total) for r in db.query(Round).order_by(Round.no.desc()).all()]


@app.get("/api/rounds/{rid}", dependencies=[Depends(require_token)])
def get_round(rid: int, db: Session = Depends(get_db)):
    r = db.get(Round, rid)
    if r is None:
        raise HTTPException(404, "round not found")
    rows = (
        db.execute(
            select(Attempt, Question, QuestionSet)
            .join(Question, Attempt.question_id == Question.id)
            .join(QuestionSet, Question.set_id == QuestionSet.id)
            .where(Attempt.round_id == rid)
            .order_by(QuestionSet.id, Question.order_no)
        )
        .all()
    )
    return {
        "round": round_json(r, active_total(db)),
        "attempts": [
            {
                "key": f"{s.code}:{q.order_no}",
                "selfGrade": a.self_grade,
                "aiScore": a.ai_score,
                "aiFeedback": a.ai_feedback,
                "model": a.model,
                "answeredAt": a.answered_at.isoformat() if a.answered_at else None,
            }
            for a, q, s in rows
        ],
    }


@app.post("/api/rounds/{rid}/attempts/bulk", dependencies=[Depends(require_token)])
def bulk_attempts(rid: int, body: schemas.BulkIn, db: Session = Depends(get_db)):
    if db.get(Round, rid) is None:
        raise HTTPException(404, "round not found")
    n = 0
    for item in body.items:
        q, _ = resolve_question(db, item.key)
        att = db.query(Attempt).filter_by(round_id=rid, question_id=q.id).one_or_none()
        if att is None:
            att = Attempt(round_id=rid, question_id=q.id)
            db.add(att)
        if item.clear:
            att.self_grade = None
        elif item.self_grade is not None:
            att.self_grade = item.self_grade
        if item.answer_text is not None:
            att.answer_text = item.answer_text
        n += 1
    db.commit()
    return {"updated": n, "roundId": rid}


@app.get("/api/providers", dependencies=[Depends(require_token)])
def providers():
    return [{"name": p["name"], "model": p["model"]} for p in settings.llm_providers]
