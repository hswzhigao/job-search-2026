"""Site account workspace and scoped read/write access."""

import os

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .accounts import public_user, workspace_account
from .activity import PAGES, is_admin, record
from .db import get_db
from .interview import scoped_interviews, session_fields
from .models import InterviewSession
from .resumes import Resume, summary as resume_summary

router = APIRouter(prefix="/api/workspace", tags=["workspace"])


@router.get("/verify", status_code=204, dependencies=[Depends(workspace_account)])
def verify_session():
    return Response(status_code=204, headers={"Cache-Control": "no-store"})


def can_read_ai_learning(user):
    return user.id == os.environ.get("AI_APPLICATION_LEARNING_OWNER_ID")


@router.get("/verify/ai-learning", status_code=204)
def verify_ai_learning(user=Depends(workspace_account)):
    if not can_read_ai_learning(user):
        raise HTTPException(403, "没有此课程的访问权限。")
    return Response(status_code=204)


@router.get("/navigation")
def navigation(request: Request, response: Response, user=Depends(workspace_account), db: Session=Depends(get_db)):
    page = request.headers.get("x-workspace-page")
    if page and page != "admin":
        record(db, request, user, "visit", page if page in PAGES else "workspace")
        db.commit()
    return workspace_modules(response, user)


def workspace_modules(response, user):
    response.headers["Cache-Control"] = "no-store"
    modules = [
        {"id":"resumes", "title":"简历管理", "description":"上传、编辑和改写简历，保留版本并在面试中复用。", "href":"/?view=resumes"},
        {"id":"match", "title":"JD 匹配分析", "description":"用简历证据核对岗位要求，找到优先修改的地方。", "href":"/?view=match"},
        {"id":"model", "title":"模型配置", "description":"配置个人模型地址、模型名称和 API Key。", "href":"/?view=model"},
        {"id":"notes", "title":"我的笔记", "description":"记录学习心得，复制、翻译或收听笔记。", "href":"/tech-notes/"},
        {"id":"library", "title":"PDF 学习资料库", "description":"上传个人 PDF，检索内容并跳到引用页。", "href":"/?view=library"},
        {"id":"knowledge", "title":"面试知识点", "description":"查阅技术讲解，选择音色并连续听学。", "href":"/daguan-second-round/"},
        {"id":"mock", "title":"AI 模拟面试", "description":"新建面试、语音提问，继续自己的面试记录。", "href":"/mock-interview/"},
        {"id":"agent", "title":"Java 转 AI · 21 天项目实战", "description":"从 FastAPI 到 RAG 和 Agent，动手验证后练追问。", "href":"/ai-agent-sprint/", "total":21, "unit":"项"},
        {"id":"java", "title":"Java 后端研修", "description":"12 课覆盖 JVM、Spring、数据库、消息与 AI 集成。", "href":"/java-learning/", "total":12, "unit":"课"},
        {"id":"account", "title":"账号设置", "description":"修改用户名、昵称和联系邮箱。", "href":"/account/?view=profile"},
    ]
    if is_admin(user):
        modules.append({"id":"admin", "title":"访问统计", "description":"查看访问、登录与注册记录。", "href":"/?view=admin"})
    if can_read_ai_learning(user):
        modules.append({"id":"ai-application", "title":"AI 应用逐题讲解",
                        "description":"31 道题的原理、口语回答和追问，可逐题听学。",
                        "href":"/ai-application-learning/"})
    return {"user": public_user(user), "modules": modules}


@router.get("/home")
def workspace_home(request: Request, response: Response, user=Depends(workspace_account), db: Session = Depends(get_db)):
    if request.headers.get("x-workspace-page") == "home":
        record(db, request, user, "visit", "home")
        db.commit()
    resumes = db.scalars(select(Resume).where(Resume.user_id == user.id)
                         .order_by(Resume.updated_at.desc(), Resume.id.desc()).limit(5))
    recent_resumes = [resume_summary(row) for row in resumes]
    columns = select(InterviewSession.id, InterviewSession.title, InterviewSession.created_at,
                     InterviewSession.finished_at, InterviewSession.revision)
    recent = db.execute(scoped_interviews(columns, user).order_by(
        InterviewSession.created_at.desc(), InterviewSession.id.desc(),
    ).limit(6))
    count = db.scalar(scoped_interviews(select(func.count()).select_from(InterviewSession), user))
    return {**workspace_modules(response, user), "recent_resumes": recent_resumes, "interview_count": count,
            "recent_interviews":[session_fields(row) for row in recent]}
