import hmac
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import llm, schemas, sync as syncmod, tts as ttsmod
from .admin import router as admin_router
from .accounts import router as accounts_router
from .google_login import router as google_login_router
from .workspace import router as workspace_router
from .practice import router as practice_router
from .accounts import workspace_account
from .model_profiles import router as model_profiles_router
from .resumes import router as resumes_router
from .resume_pdf import router as resume_pdf_router
from .learning_library import router as learning_library_router
from .resume_match import router as resume_match_router
from .resume_pdf_uploads import router as resume_pdf_uploads_router
from .config import settings
from .db import SessionLocal, get_db, init_db
from .interview import build_interview_router
from .models import Attempt, Question, QuestionSet, Round, RoundSummary
from .notes import build_notes_router, note_owner
from .study_qa import build_study_router
from . import listening


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    if settings.sync_dir:
        db = SessionLocal()
        try:
            print("[sync]", syncmod.sync_all(settings.sync_dir, db))
        finally:
            db.close()
    try:
        yield
    finally:
        await listening.manager.close()


app = FastAPI(title="selftest-server", lifespan=lifespan)
# 前端可能是 file:// 打开的单文件页，放开 CORS；真正的鉴权靠 X-Token
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def require_token(x_token: str = Header(default="")):
    if not hmac.compare_digest(x_token, settings.app_token):
        raise HTTPException(401, "unauthorized")


app.include_router(accounts_router)
app.include_router(admin_router)
app.include_router(google_login_router)
app.include_router(build_notes_router(require_token))
app.include_router(build_notes_router(note_owner, personal=True))
app.include_router(listening.build_listening_router(require_token))
app.include_router(listening.workspace_listening)
app.include_router(build_interview_router(require_token))
app.include_router(workspace_router)
app.include_router(practice_router)
app.include_router(model_profiles_router)
app.include_router(resumes_router)
app.include_router(resume_pdf_router)
app.include_router(resume_match_router)
app.include_router(learning_library_router)
app.include_router(resume_pdf_uploads_router)
app.include_router(build_interview_router(workspace_account, prefix="/api/workspace/interviews"))
app.include_router(build_study_router(require_token))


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


class TtsIn(BaseModel):
    text: str
    voice: str = "yunxi"
    rate: int = 0  # 语速百分比，-50..100
    cache: bool = True


@app.post("/api/tts", dependencies=[Depends(require_token)])
async def tts(body: TtsIn):
    text = body.text.strip()
    if not text:
        raise HTTPException(422, "text required")
    rate = max(-50, min(100, body.rate))
    try:
        audio = await ttsmod.synth(text[: ttsmod.MAX_TEXT], body.voice, rate, cache=body.cache)
    except Exception as e:  # edge-tts 网络/服务异常，前端会自动回退浏览器语音
        raise HTTPException(502, f"tts failed: {e}")
    cache_control = "public, max-age=86400" if body.cache else "no-store"
    return Response(content=audio, media_type="audio/mpeg", headers={"Cache-Control": cache_control})


@app.post("/api/workspace/tts", dependencies=[Depends(workspace_account)])
async def workspace_tts(body: TtsIn):
    return await tts(body.model_copy(update={"cache": False}))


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


@app.post("/api/review", dependencies=[Depends(require_token)])
def review(body: dict, db: Session = Depends(get_db)):
    rid = body.get("roundId")
    key = body.get("key")
    answer_text = str(body.get("answerText") or "")
    provider_name = body.get("provider") or (settings.llm_providers[0]["name"] if settings.llm_providers else None)
    if db.get(Round, rid) is None:
        raise HTTPException(404, "round not found")
    q, _ = resolve_question(db, key)
    att = db.query(Attempt).filter_by(round_id=rid, question_id=q.id).one_or_none()
    if att is None:
        att = Attempt(round_id=rid, question_id=q.id)
        db.add(att)
    att.answer_text = answer_text
    db.commit()  # 作答先落库，LLM 失败/未配置不丢数据
    if provider_name is None:
        return {"score": None, "missed": [], "suggestions": "", "model": None,
                "error": "服务器未配置 LLM 模型（LLM_PROVIDERS）", "saved": True}
    try:
        prov = settings.provider(provider_name)
        data = llm.review_answer(prov, q.title, q.points_md, answer_text)
    except (llm.LLMError, ValueError) as e:
        return {"score": None, "missed": [], "suggestions": "", "model": None, "error": str(e), "saved": True}
    att.ai_score = data["score"]
    att.ai_feedback = data["suggestions"]
    att.model = prov["model"]
    db.commit()
    return {**data, "model": prov["model"], "error": None, "saved": True}


def summary_json(r: Round, rs: RoundSummary | None) -> dict:
    if rs is None:
        return {"roundNo": r.no, "weakPoints": None, "focusNext": None, "comparePrev": None, "model": None}
    return {
        "roundNo": r.no,
        "weakPoints": rs.weak_points,
        "focusNext": rs.focus_next,
        "comparePrev": rs.compare_prev,
        "model": rs.model,
    }


@app.post("/api/rounds/{rid}/summary", dependencies=[Depends(require_token)])
def gen_summary(rid: int, body: dict, db: Session = Depends(get_db)):
    r = db.get(Round, rid)
    if r is None:
        raise HTTPException(404, "round not found")
    provider_name = body.get("provider") or (settings.llm_providers[0]["name"] if settings.llm_providers else None)
    if provider_name is None:
        raise HTTPException(400, "no llm provider configured")
    rows = (
        db.execute(
            select(Attempt, Question)
            .join(Question, Attempt.question_id == Question.id)
            .where(Attempt.round_id == rid)
            .order_by(Question.order_no)
        )
        .all()
    )
    if not rows:
        raise HTTPException(400, "round has no attempts")
    prev_row = (
        db.execute(
            select(RoundSummary)
            .join(Round, RoundSummary.round_id == Round.id)
            .where(Round.no < r.no)
            .order_by(Round.no.desc())
        )
        .scalars()
        .first()
    )
    prov = settings.provider(provider_name)
    payload = [{"title": q.title, "self_grade": a.self_grade, "ai_score": a.ai_score} for a, q in rows]
    data = llm.summarize_round(prov, payload, prev_row.focus_next if prev_row else None)
    rs = db.query(RoundSummary).filter_by(round_id=rid).one_or_none()
    if rs is None:
        rs = RoundSummary(round_id=rid)
        db.add(rs)
    rs.weak_points = data["weak_points"]
    rs.focus_next = data["focus_next"]
    rs.compare_prev = data["compare_prev"]
    rs.model = prov["model"]
    db.commit()
    return summary_json(r, rs)


@app.get("/api/rounds/{rid}/summary", dependencies=[Depends(require_token)])
def get_summary(rid: int, db: Session = Depends(get_db)):
    r = db.get(Round, rid)
    if r is None:
        raise HTTPException(404, "round not found")
    return summary_json(r, db.query(RoundSummary).filter_by(round_id=rid).one_or_none())


REASON = {"unknown": ("上轮不会", 5), "fuzzy": ("上轮模糊", 3), "clear": ("上轮能讲清", 1)}


@app.get("/api/recommend", dependencies=[Depends(require_token)])
def recommend(limit: int = 20, db: Session = Depends(get_db)):
    latest = db.query(Round).order_by(Round.no.desc()).first()
    info: dict[int, tuple[int, str]] = {}  # question_id -> (weight, reason)

    def all_active():
        return (
            db.execute(
                select(Question, QuestionSet)
                .join(QuestionSet, Question.set_id == QuestionSet.id)
                .where(Question.active.is_(True))
                .order_by(QuestionSet.id, Question.order_no)
            )
            .all()
        )

    if latest is None:
        for q, s in all_active():
            info[q.id] = (1, "未测过")
    else:
        rows = (
            db.execute(
                select(Attempt, Question)
                .join(Question, Attempt.question_id == Question.id)
                .where(Attempt.round_id == latest.id)
            )
            .all()
        )
        for a, q in rows:
            reason, w = REASON.get(a.self_grade or "", ("上轮未做", 4))
            info[q.id] = (w, reason)
        for q, _ in all_active():
            if q.id not in info:
                info[q.id] = (4, "上轮未做")
    prev_rs = db.query(RoundSummary).filter_by(round_id=latest.id).one_or_none() if latest else None
    focus_lines = [
        l.strip().lstrip("-*•·、. ").strip()
        for l in (prev_rs.focus_next.splitlines() if prev_rs else [])
        if l.strip()
    ]
    out = []
    for q, s in all_active():
        w, reason = info.get(q.id, (1, "未测过"))
        if focus_lines and any(line and (line in q.title or line in q.points_md) for line in focus_lines):
            w += 3
            reason = f"{reason}+命中上轮重点"
        out.append({"key": f"{s.code}:{q.order_no}", "title": q.title, "weight": w, "reason": reason})
    out.sort(key=lambda x: -x["weight"])
    return out[:limit]
