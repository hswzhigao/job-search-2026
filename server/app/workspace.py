"""Site account workspace and scoped read/write access."""

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .accounts import ensure_web_origin, public_user, require_account
from .db import get_db
from .interview import scoped_interviews, session_fields
from .models import InterviewSession

router = APIRouter(prefix="/api/workspace", tags=["workspace"])


def workspace_account(request: Request, user=Depends(require_account)):
    if request.method not in ("GET", "HEAD"):
        ensure_web_origin(request)
    return user


@router.get("/verify", status_code=204, dependencies=[Depends(workspace_account)])
def verify_session():
    return Response(status_code=204, headers={"Cache-Control": "no-store"})


@router.get("/home")
def workspace_home(response: Response, user=Depends(workspace_account), db: Session = Depends(get_db)):
    response.headers["Cache-Control"] = "no-store"
    modules = [
        {"id":"mock", "title":"AI 模拟面试", "description":"新建面试、语音提问，继续自己的面试记录。", "href":"/mock-interview/"},
        {"id":"agent", "title":"Agent 七天训练", "description":"练习工具契约、混合检索、长任务恢复和灰度上线。", "href":"/ai-agent-sprint/", "total":7, "unit":"天"},
        {"id":"java", "title":"Java 后端研修", "description":"12 课覆盖 JVM、Spring、数据库、消息与 AI 集成。", "href":"/java-learning/", "total":12, "unit":"课"},
        {"id":"account", "title":"账号设置", "description":"查看当前账号和登录状态。", "href":"/account/?view=profile"},
    ]
    columns = select(InterviewSession.id, InterviewSession.title, InterviewSession.created_at,
                     InterviewSession.finished_at, InterviewSession.revision)
    recent = db.execute(scoped_interviews(columns, user).order_by(
        InterviewSession.created_at.desc(), InterviewSession.id.desc(),
    ).limit(6))
    count = db.scalar(scoped_interviews(select(func.count()).select_from(InterviewSession), user))
    return {"user":public_user(user), "modules":modules, "interview_count":count,
            "recent_interviews":[session_fields(row) for row in recent]}
