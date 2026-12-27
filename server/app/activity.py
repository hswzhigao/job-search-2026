"""Bounded, first-party site activity. No raw URLs, headers, tokens or document fields."""
import os
from datetime import datetime, timedelta, timezone
from ipaddress import ip_address

from sqlalchemy import DateTime, ForeignKey, String, delete
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base

CST = timedelta(hours=8)
PAGES = {
    'account':'登录 / 注册', 'profile':'账号设置', 'home':'工作台', 'model':'模型配置',
    'resumes':'简历管理', 'match':'JD 匹配', 'mock':'模拟面试', 'notes':'学习笔记',
    'java':'Java 研修', 'agent':'Agent 训练', 'knowledge':'面试知识点',
    'library':'学习资料库', 'ai-application':'AI 应用', 'workspace':'站内页面',
}


def now_utc():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def is_admin(user):
    return bool(user and user.id and user.id == os.environ.get("WORKSPACE_SUPERADMIN_ID"))


class Activity(Base):
    __tablename__ = "site_activity"
    id: Mapped[int] = mapped_column(primary_key=True)
    at: Mapped[datetime] = mapped_column(DateTime, default=now_utc, index=True)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("user_account.id", ondelete="SET NULL"), index=True)
    event: Mapped[str] = mapped_column(String(12))
    detail: Mapped[str] = mapped_column(String(24))
    ip: Mapped[str | None] = mapped_column(String(45))
    device: Mapped[str] = mapped_column(String(20))
    historical: Mapped[bool] = mapped_column(default=False)


def client_ip(host):
    try:
        return str(ip_address(host))
    except ValueError:
        return None


def device_type(agent):
    agent = agent.lower()
    if any(s in agent for s in ('bot','crawler','spider','headless','curl/','wget/','preview')):
        return '疑似自动请求'
    if 'ipad' in agent or 'tablet' in agent:
        return '平板'
    if 'mobile' in agent or 'iphone' in agent or 'android' in agent:
        return '手机'
    if any(s in agent for s in ('windows','macintosh','x11','linux')):
        return '电脑'
    return '未知'


def record(db, request, user, event, detail):
    # Uvicorn resolves request.client from the trusted loopback proxy only.
    db.add(Activity(user_id=user.id if user else None, event=event, detail=detail,
                    ip=client_ip(request.client.host) if request.client else None,
                    device=device_type(request.headers.get('user-agent', ''))))


def purge(db):
    db.flush()
    db.execute(delete(Activity).where(Activity.at < now_utc() - timedelta(days=30)))
    db.commit()
