"""Read-only access dashboard, limited to the configured owner ID."""
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import distinct, func, or_, select
from sqlalchemy.orm import Session

from .accounts import UserAccount, workspace_account
from .activity import Activity, CST, PAGES, is_admin, now_utc
from .db import get_db

router = APIRouter(prefix="/api/workspace/admin", tags=["admin"])


def require_admin(user=Depends(workspace_account)):
    if not is_admin(user):
        raise HTTPException(403, "仅超级管理员可以查看访问统计。")
    return user


@router.get("/activity")
def activity(response: Response, period: Literal['today','yesterday','week','month']='today',
             kind: Literal['all','visit','login','register','accounts']='all',
             exclude_self: bool = False, page: int = Query(1, ge=1, le=100000),
             user=Depends(require_admin), db: Session=Depends(get_db)):
    response.headers["Cache-Control"] = "private, no-store"
    now = now_utc()
    today = (now + CST).replace(hour=0, minute=0, second=0, microsecond=0) - CST
    start = today - timedelta(days={'today':0, 'yesterday':1, 'week':6, 'month':29}[period])
    end = today if period == 'yesterday' else now + timedelta(microseconds=1)
    where = [Activity.at >= start, Activity.at < end]
    scope = []
    if exclude_self:
        where.append(or_(Activity.user_id.is_(None), Activity.user_id != user.id))
        scope.append(UserAccount.id != user.id)
    counts = dict(db.execute(select(Activity.event,func.count()).where(*where).group_by(Activity.event)).all())
    accounts = select(func.count()).select_from(UserAccount).where(*scope)
    summary = {
        'visits':counts.get('visit',0), 'logins':counts.get('login',0),
        'ips':db.scalar(select(func.count(distinct(Activity.ip))).where(*where)),
        'members':db.scalar(select(func.count(distinct(Activity.user_id))).where(*where)),
        'registered':db.scalar(accounts.where(UserAccount.created_at >= start, UserAccount.created_at < end)),
        'accounts':db.scalar(accounts),
    }
    limit = 25
    offset = (page-1)*limit
    def iso(value):
        return value.isoformat()+'Z' if value else None
    if kind == 'accounts':
        # This tab lists all accounts, including those created before logging began.
        rows = db.execute(select(UserAccount.username, UserAccount.created_at, UserAccount.id,
            UserAccount.password_hash.is_not(None), func.max(Activity.at))
            .outerjoin(Activity, (UserAccount.id == Activity.user_id) & (Activity.at >= now-timedelta(days=30)))
            .where(*scope).group_by(UserAccount.id, UserAccount.username, UserAccount.created_at,
                                   UserAccount.password_hash.is_not(None))
            .order_by(UserAccount.created_at.desc(),UserAccount.id.desc()).limit(limit).offset(offset))
        items = [dict(username=name, at=iso(created), own=uid == user.id,
                      method='账号密码' if password else 'Google', last=iso(last))
                 for name,created,uid,password,last in rows]
        total = summary['accounts']
    else:
        total = sum(counts.values()) if kind == 'all' else counts.get(kind,0)
        if kind != 'all':
            where.append(Activity.event == kind)
        rows = db.execute(select(Activity,UserAccount.username)
            .outerjoin(UserAccount,Activity.user_id == UserAccount.id).where(*where)
            .order_by(Activity.at.desc(),Activity.id.desc()).offset(offset).limit(limit))
        items = [dict(at=iso(a.at), event=a.event, detail=PAGES.get(a.detail,a.detail),
                      username=name, own=a.user_id == user.id, ip=a.ip, device=a.device,
                      historical=a.historical) for a,name in rows]
    return dict(summary=summary,items=items,total=total,limit=limit)
