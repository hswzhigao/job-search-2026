"""First-party accounts; deliberately separate from the legacy shared-token API."""

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from io import BytesIO
from threading import BoundedSemaphore
from typing import Annotated
from uuid import uuid4

from argon2 import PasswordHasher, Type
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from PIL import Image, ImageDraw, ImageFont
from pydantic import BaseModel, StringConstraints
from sqlalchemy import DateTime, ForeignKey, String, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, Session, mapped_column, validates

from .activity import record
from .config import settings
from .db import Base, get_db

SESSION_AGE = 7 * 24 * 60 * 60
PASSWORDS = PasswordHasher(time_cost=2, memory_cost=19456, parallelism=1, type=Type.ID)
HASH_SLOTS = BoundedSemaphore(4)
DUMMY_HASH = PASSWORDS.hash(secrets.token_urlsafe(32))
LOOPBACK = {"127.0.0.1", "localhost", "::1"}
CAPTCHA_CHARS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CAPTCHA_AGE = timedelta(minutes=3)
CAPTCHA_KEY = hmac.digest(settings.app_token.encode(), b"jobsearch/account/captcha/v1", "sha256")


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class UserAccount(Base):
    __tablename__ = "user_account"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    username: Mapped[str] = mapped_column(String(32), unique=True)
    display_name: Mapped[str | None] = mapped_column(String(120))
    email: Mapped[str | None] = mapped_column(String(254), unique=True)
    email_verified: Mapped[bool] = mapped_column(default=False, server_default="0")
    password_hash: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    @validates("email")
    def normalize_email(self, _, value):
        return (value or "").strip().lower() or None


def email_in_use(db, email, exclude=None):
    if not email:
        return False
    query = select(UserAccount.id).where(UserAccount.email == email.strip().lower())
    if exclude:
        query = query.where(UserAccount.id != exclude)
    return db.scalar(query) is not None


EMAIL_TAKEN = "该邮箱已被使用，请使用原账号登录或更换邮箱。"


class ProfileEdits(Base):
    __tablename__ = "account_profile_edits"
    user_id: Mapped[str] = mapped_column(ForeignKey("user_account.id", ondelete="CASCADE"), primary_key=True)
    display_name: Mapped[bool] = mapped_column(default=False)
    email: Mapped[bool] = mapped_column(default=False)
    username: Mapped[bool] = mapped_column(default=False)


class UserSession(Base):
    __tablename__ = "user_login_session"

    digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("user_account.id", ondelete="CASCADE"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True)


class AccountCaptcha(Base):
    __tablename__ = "account_captcha"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    digest: Mapped[str] = mapped_column(String(64))
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True)


Username = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[A-Za-z0-9_-]{3,32}$")]


class Credentials(BaseModel):
    username: Username
    captcha_id: Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{32}$")]
    captcha_code: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[A-Za-z0-9]{5}$")]
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class Registration(Credentials):
    email: Annotated[str, StringConstraints(strip_whitespace=True, max_length=254,
                                           pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")]
    password: Annotated[str, StringConstraints(min_length=6, max_length=128)]


class AccountRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def without_invalid_input(request):
            try:
                return await handler(request)
            except RequestValidationError:
                if request.url.path.endswith("/profile"):
                    raise HTTPException(422, "请检查用户名、昵称长度和邮箱格式。") from None
                raise HTTPException(422, "请检查用户名、注册邮箱、密码和图片验证码的格式。", headers={"Cache-Control": "no-store"}) from None

        return without_invalid_input


router = APIRouter(prefix="/api/account", tags=["account"], route_class=AccountRoute)


def ensure_web_origin(request: Request):
    scheme, host = request.url.scheme, request.url.netloc
    if scheme != "https" and request.url.hostname not in LOOPBACK:
        raise HTTPException(403, "请通过 HTTPS 使用账号功能。")
    if request.headers.get("origin") != f"{scheme}://{host}" or request.headers.get("x-account-request") != "1":
        raise HTTPException(403, "请在本站账号页面提交请求。")


def invalid_credentials():
    return HTTPException(401, "用户名或密码不正确。")


def cookie_name(request: Request):
    return "__Host-jobsearch_session" if request.url.scheme == "https" else "jobsearch_dev_session"


def session_digest(request: Request):
    token = request.cookies.get(cookie_name(request), "")
    return hashlib.sha256(token.encode()).hexdigest() if len(token) == 43 else None


def revoke_current(db: Session, request: Request):
    digest = session_digest(request)
    if digest:
        db.execute(delete(UserSession).where(UserSession.digest == digest))


def add_session(db: Session, user: UserAccount, request: Request):
    revoke_current(db, request)
    db.execute(delete(UserSession).where(UserSession.user_id == user.id, UserSession.expires_at <= utcnow()))
    token = secrets.token_urlsafe(32)
    db.add(UserSession(
        digest=hashlib.sha256(token.encode()).hexdigest(), user_id=user.id,
        expires_at=utcnow() + timedelta(seconds=SESSION_AGE),
    ))
    return token


def respond(response: Response, user: UserAccount, request: Request, token: str):
    response.headers["Cache-Control"] = "no-store"
    response.set_cookie(
        key=cookie_name(request), value=token, max_age=SESSION_AGE, path="/",
        httponly=True, secure=request.url.scheme == "https", samesite="lax",
    )
    return account_profile(user)


def public_user(user: UserAccount):
    return {"id": user.id, "username": user.username, "display_name": user.display_name,
            "created_at": user.created_at.isoformat() + "Z"}


def account_profile(user: UserAccount):
    return {**public_user(user), "email": user.email, "email_verified": user.email_verified}


def captcha_digest(challenge_id: str, code: str):
    return hmac.digest(CAPTCHA_KEY, f"{challenge_id}:{code.upper()}".encode(), "sha256").hex()


def captcha_code():
    return "".join(secrets.choice(CAPTCHA_CHARS) for _ in range(5))


def captcha_image(code: str):
    noise = secrets.SystemRandom()
    image = Image.new("RGB", (175, 56), "#eef4ff")
    draw = ImageDraw.Draw(image)
    for _ in range(70):
        draw.point((noise.randrange(image.width), noise.randrange(image.height)), fill="#93a8cb")
    for _ in range(4):
        draw.line([(0, noise.randrange(12, 53)), (image.width, noise.randrange(5, 50))], fill="#bfcee6")
    font = ImageFont.load_default(size=34)
    for index, char in enumerate(code):
        glyph = Image.new("RGBA", (38, 46))
        ImageDraw.Draw(glyph).text((19, 23), char, font=font, fill="#152e58", anchor="mm")
        glyph = glyph.rotate(noise.randrange(-17, 18), resample=Image.Resampling.BICUBIC)
        image.paste(glyph, (5 + index * 32, noise.randrange(3, 8)), glyph)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


@router.get("/captcha", response_class=Response)
def new_captcha(db: Session = Depends(get_db)):
    now = utcnow()
    challenge_id = uuid4().hex
    code = captcha_code()
    image = captcha_image(code)
    db.execute(delete(AccountCaptcha).where(AccountCaptcha.expires_at <= now))
    db.commit()
    db.add(AccountCaptcha(id=challenge_id, digest=captcha_digest(challenge_id, code), expires_at=now + CAPTCHA_AGE))
    db.commit()
    return Response(image, media_type="image/png", headers={"X-Captcha-Id": challenge_id, "Cache-Control": "no-store"})


def consume_captcha(body: Credentials, db: Session):
    expected = db.scalar(select(AccountCaptcha.digest).where(AccountCaptcha.id == body.captcha_id))
    used = db.execute(delete(AccountCaptcha).where(
        AccountCaptcha.id == body.captcha_id, AccountCaptcha.expires_at > utcnow(),
    ))
    db.commit()
    if used.rowcount != 1 or expected is None or not hmac.compare_digest(expected, captcha_digest(body.captcha_id, body.captcha_code)):
        raise HTTPException(400, "图片验证码错误或已失效，请输入新的验证码。")


@router.post("/register", status_code=201, dependencies=[Depends(ensure_web_origin)])
def register(body: Registration, request: Request, response: Response, db: Session = Depends(get_db)):
    consume_captcha(body, db)
    username = body.username.lower()
    if not HASH_SLOTS.acquire(blocking=False):
        raise HTTPException(429, "操作过于频繁，请稍后重试。")
    try:
        password_hash = PASSWORDS.hash(body.password)
    finally:
        HASH_SLOTS.release()
    user = UserAccount(id=str(uuid4()), username=username, email=body.email, password_hash=password_hash)
    db.add(user)
    try:
        db.flush()
        record(db, request, user, "register", "账号密码")
        token = add_session(db, user, request)
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if db.scalar(select(UserAccount.id).where(UserAccount.username == username)):
            raise HTTPException(409, "这个用户名已被使用，请换一个。") from exc
        if email_in_use(db, body.email):
            raise HTTPException(409, EMAIL_TAKEN) from None
        raise
    return respond(response, user, request, token)


@router.post("/login", dependencies=[Depends(ensure_web_origin)])
def login(body: Credentials, request: Request, response: Response, db: Session = Depends(get_db)):
    consume_captcha(body, db)
    user = db.scalar(select(UserAccount).where(UserAccount.username == body.username.lower()))
    password_hash = user.password_hash if user else None
    # Release the read transaction before doing the CPU and memory intensive verification.
    db.rollback()
    if not HASH_SLOTS.acquire(blocking=False):
        raise HTTPException(429, "操作过于频繁，请稍后重试。")
    try:
        valid = PASSWORDS.verify(password_hash or DUMMY_HASH, body.password)
    except VerificationError:
        raise invalid_credentials() from None
    finally:
        HASH_SLOTS.release()
    if not valid or not password_hash or user.password_hash != password_hash:
        raise invalid_credentials()
    record(db, request, user, "login", "账号密码")
    token = add_session(db, user, request)
    db.commit()
    return respond(response, user, request, token)


def require_account(request: Request, db: Session = Depends(get_db)):
    digest = session_digest(request)
    if not digest:
        raise HTTPException(401, "请先登录。")
    user = db.scalar(select(UserAccount).join(UserSession).where(
        UserSession.digest == digest, UserSession.expires_at > utcnow(),
    ))
    if user is None:
        raise HTTPException(401, "请先登录。")
    return user


def workspace_account(request: Request, user=Depends(require_account)):
    if request.method not in ("GET", "HEAD"):
        ensure_web_origin(request)
    return user


class ProfileInput(BaseModel):
    account_id: str
    username: Username
    display_name: Annotated[str, StringConstraints(strip_whitespace=True, max_length=120)]
    email: Annotated[str, StringConstraints(strip_whitespace=True, max_length=254,
                                            pattern=r"^([^@\s]+@[^@\s]+\.[^@\s]+)?$")]


@router.post("/profile")
def update_profile(body: ProfileInput, response: Response, user=Depends(workspace_account),
                   db: Session = Depends(get_db)):
    if body.account_id != user.id:
        raise HTTPException(409, "登录账号已切换，请刷新。")
    if email_in_use(db, body.email, user.id):
        raise HTTPException(409, EMAIL_TAKEN)
    edits = db.get(ProfileEdits, user.id) or ProfileEdits(user_id=user.id)
    if user.username != body.username.lower():
        user.username = body.username.lower()
        edits.username = True
    if user.display_name != (body.display_name or None):
        user.display_name = body.display_name or None
        edits.display_name = True
    if user.email != (body.email.lower() or None):
        user.email = body.email or None
        user.email_verified = False
        edits.email = True
    db.add(edits)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if email_in_use(db, body.email, body.account_id):
            raise HTTPException(409, EMAIL_TAKEN) from None
        raise HTTPException(409, "用户名已被使用，请换一个或刷新后重试。") from None
    response.headers["Cache-Control"] = "no-store"
    return account_profile(user)


@router.get("/me")
def current_user(request: Request, response: Response, db: Session = Depends(get_db)):
    try:
        user = require_account(request, db)
    except HTTPException as exc:
        if exc.status_code == 401 and request.headers.get("x-workspace-page") == "account":
            record(db, request, None, "visit", "account")
            db.commit()
        raise
    response.headers["Cache-Control"] = "no-store"
    return account_profile(user)


@router.post("/logout", status_code=204, dependencies=[Depends(ensure_web_origin)])
def logout(request: Request, db: Session = Depends(get_db)):
    revoke_current(db, request)
    db.commit()
    response = Response(status_code=204, headers={"Cache-Control": "no-store"})
    response.delete_cookie(cookie_name(request), path="/", secure=request.url.scheme == "https", httponly=True, samesite="lax")
    return response
