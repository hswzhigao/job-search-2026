"""Google OpenID Connect sign-in for first-party accounts."""

import base64
import hashlib
import hmac
import logging
import os
import re
import secrets
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import partial
from urllib.parse import urlencode, urlsplit
from uuid import uuid4

import httpx
import requests
from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from google.auth import jwt
from google.auth.exceptions import GoogleAuthError
from google.auth.transport.requests import Request as GoogleRequest
from google.oauth2 import id_token
from sqlalchemy import DateTime, ForeignKey, String, delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, Session, mapped_column

from .activity import record
from .accounts import ProfileEdits, email_in_use
from .accounts import LOOPBACK, UserAccount, add_session, respond, utcnow
from .db import Base, get_db

AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
REGIONAL_TOKEN_URL = "https://oauth2.googleapis.cn/token"
GOOGLE_ISSUER = "https://accounts.google.com"
STATE_AGE = timedelta(minutes=10)
GENERATED_USERNAME = re.compile(r"google-(?:[0-9a-f]{18}|user-[0-9a-f]{12})")
router = APIRouter(prefix="/auth/google", tags=["account"])


class GoogleQueryFilter(logging.Filter):
    def filter(self, record):
        args = record.args
        if isinstance(args, tuple) and len(args) == 5 and isinstance(args[2], str):
            route, delimiter, _ = args[2].partition("?")
            if route.startswith("/auth/google/") and delimiter:
                record.args = (*args[:2], route, *args[3:])
        return True


logging.getLogger("uvicorn.access").addFilter(GoogleQueryFilter())


class GoogleLoginState(Base):
    __tablename__ = "google_login_state"

    digest: Mapped[str] = mapped_column(String(64), primary_key=True)
    browser_digest: Mapped[str] = mapped_column(String(64))
    nonce: Mapped[str] = mapped_column(String(64))
    verifier: Mapped[str] = mapped_column(String(96))
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True)


class ExternalIdentity(Base):
    __tablename__ = "account_external_identity"

    issuer: Mapped[str] = mapped_column(String(100), primary_key=True)
    subject: Mapped[str] = mapped_column(String(255), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("user_account.id", ondelete="CASCADE"), index=True)


@dataclass(frozen=True)
class GoogleSettings:
    client_id: str
    client_secret: str
    redirect_uri: str
    proxy: str | None = None
    direct_regional: bool = False


@dataclass(frozen=True)
class GoogleProfile:
    subject: str
    display_name: str | None = None
    email: str | None = None
    email_verified: bool = False

    @classmethod
    def from_claims(cls, subject, claims):
        name = claims.get("name")
        email = claims.get("email")
        name = (name.strip()[:120] or None) if isinstance(name, str) else None
        email = email.strip() if isinstance(email, str) else ""
        if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+", email):
            email = None
        verification = claims.get("email_verified")
        verified = email is not None and (verification is True or verification == "true")
        return cls(subject, name, email, verified)


def settings_for(request):
    client_id = os.getenv("GOOGLE_CLIENT_ID", "")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET", "")
    callback = os.getenv("GOOGLE_REDIRECT_URI", "")
    parsed = urlsplit(callback)
    if not all((client_id, client_secret)) or parsed.path != "/auth/google/callback" or parsed.query or parsed.fragment:
        return None
    if parsed.scheme != request.url.scheme or parsed.netloc != request.url.netloc:
        return None
    if parsed.scheme != "https" and parsed.hostname not in LOOPBACK:
        return None
    proxy = os.getenv("GOOGLE_OAUTH_PROXY") or None
    direct_regional = os.getenv("GOOGLE_OIDC_CHANNEL") == "regional-direct"
    if direct_regional and proxy:
        return None
    return GoogleSettings(client_id, client_secret, callback, proxy, direct_regional)


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def browser_cookie(request):
    return "__Host-jobsearch_google" if request.url.scheme == "https" else "jobsearch_google_dev"


def redirect_to(destination):
    return RedirectResponse(destination, status_code=303, headers={
        "Cache-Control": "no-store",
        "Referrer-Policy": "no-referrer",
    })


def finish(request, reason=None):
    response = redirect_to(f"/account/?google={reason}" if reason else "/")
    response.delete_cookie(browser_cookie(request), path="/", secure=request.url.scheme == "https", httponly=True, samesite="lax")
    return response


@router.get("/start")
def start_google(request: Request, db: Session = Depends(get_db)):
    config = settings_for(request)
    if not config:
        return finish(request, "unavailable")

    state = secrets.token_urlsafe(32)
    browser = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(48)
    now = utcnow()
    previous = request.cookies.get(browser_cookie(request), "")
    db.execute(delete(GoogleLoginState).where(GoogleLoginState.expires_at <= now))
    if len(previous) == 43:
        db.execute(delete(GoogleLoginState).where(GoogleLoginState.browser_digest == digest(previous)))
    db.commit()
    db.add(GoogleLoginState(
        digest=digest(state), browser_digest=digest(browser), nonce=nonce,
        verifier=verifier, expires_at=now + STATE_AGE,
    ))
    db.commit()

    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
    query = urlencode({
        "client_id": config.client_id, "redirect_uri": config.redirect_uri,
        "response_type": "code", "scope": "openid email profile",
        "state": state, "nonce": nonce, "code_challenge": challenge,
        "code_challenge_method": "S256", "prompt": "select_account",
    })
    response = redirect_to(f"{AUTHORIZE_URL}?{query}")
    response.set_cookie(browser_cookie(request), browser, max_age=int(STATE_AGE.total_seconds()),
                        path="/", secure=request.url.scheme == "https", httponly=True, samesite="lax")
    return response


def consume_state(request, db, state):
    browser = request.cookies.get(browser_cookie(request), "")
    if len(state) != 43 or len(browser) != 43:
        return None
    condition = (
        GoogleLoginState.digest == digest(state),
        GoogleLoginState.browser_digest == digest(browser),
        GoogleLoginState.expires_at > utcnow(),
    )
    saved = db.execute(select(GoogleLoginState.nonce, GoogleLoginState.verifier).where(*condition)).one_or_none()
    if saved is None:
        return None
    used = db.execute(delete(GoogleLoginState).where(*condition))
    db.commit()
    return saved if used.rowcount == 1 else None


def verified_google_profile(config, code, nonce, verifier):
    endpoint = REGIONAL_TOKEN_URL if config.direct_regional else TOKEN_URL
    with httpx.Client(proxy=config.proxy, trust_env=False, follow_redirects=False, timeout=httpx.Timeout(8.0, connect=4.0)) as client:
        result = client.post(endpoint, data={
            "grant_type": "authorization_code", "code": code,
            "client_id": config.client_id, "client_secret": config.client_secret,
            "redirect_uri": config.redirect_uri, "code_verifier": verifier,
        })
        result.raise_for_status()
        token = result.json().get("id_token")
    if not isinstance(token, str) or not token:
        raise ValueError("Missing ID token")
    if config.direct_regional:
        # OpenID Connect Core 3.1.3.7 permits TLS server validation here. This
        # token arrived directly from the fixed, HTTPS-verified Google endpoint
        # on an authenticated code exchange. Direct mode forbids a proxy.
        claims = jwt.decode(token, verify=False)
        now = int(time.time())
        issued, expires = claims.get("iat"), claims.get("exp")
        if (claims.get("iss") not in {GOOGLE_ISSUER, "accounts.google.com"}
                or claims.get("aud") != config.client_id
                or type(issued) is not int or type(expires) is not int
                or not now - int(STATE_AGE.total_seconds()) <= issued <= now + 60
                or expires <= now or expires <= issued):
            raise ValueError("Unexpected ID token claims")
    else:
        with requests.Session() as session:
            session.trust_env = False
            if config.proxy:
                session.proxies.update({"https": config.proxy})
            google_request = partial(GoogleRequest(session=session), timeout=6)
            claims = id_token.verify_oauth2_token(token, google_request, audience=config.client_id)
    issued_nonce = claims.get("nonce")
    subject = claims.get("sub")
    if not isinstance(issued_nonce, str) or not hmac.compare_digest(issued_nonce.encode(), nonce.encode()):
        raise ValueError("Invalid nonce")
    if claims.get("azp", config.client_id) != config.client_id or not isinstance(subject, str) or not 1 <= len(subject) <= 255:
        raise ValueError("Invalid Google identity")
    return GoogleProfile.from_claims(subject, claims)


def username_base(profile):
    if not profile.email_verified or not profile.email:
        return None
    prefix = profile.email.split("@", 1)[0].lower()
    username = re.sub(r"[^a-z0-9_-]+", "-", prefix).strip("-_")[:32]
    if len(username) < 3 or GENERATED_USERNAME.fullmatch(username):
        return None
    return username


class EmailConflict(Exception):
    pass


def get_or_create_user(db, profile, request=None):
    identity = (GOOGLE_ISSUER, profile.subject)
    base = username_base(profile)
    for attempt in range(5):
        linked = db.get(ExternalIdentity, identity)
        user = db.get(UserAccount, linked.user_id) if linked else None
        suffix = digest(f"{profile.subject}:{attempt}")[:12]
        username = base
        if base and attempt:
            username = f"{base[:19]}-{suffix}"
        edits = db.get(ProfileEdits, user.id) if user else None
        if user is None:
            user = UserAccount(id=str(uuid4()), username=username or f"google-user-{suffix}")
            db.add(user)
        elif username and not (edits and edits.username) and user.password_hash is None and GENERATED_USERNAME.fullmatch(user.username):
            user.username = username
        if profile.display_name and not (edits and edits.display_name):
            user.display_name = profile.display_name
        sync_email = profile.email and not (edits and edits.email)
        # A previously linked subject keeps access, even if its current address
        # belongs to another local account. Never move that address or merge users.
        if linked and sync_email and email_in_use(db, profile.email, user.id):
            sync_email = False
        if sync_email:
            user.email = profile.email
            user.email_verified = profile.email_verified
        try:
            db.flush()
            if linked is None:
                db.add(ExternalIdentity(issuer=GOOGLE_ISSUER, subject=profile.subject, user_id=user.id))
                db.flush()
            if request is not None:
                record(db, request, user, "register" if linked is None else "login", "Google")
            return user
        except IntegrityError:
            db.rollback()
            # A concurrent callback for the same subject may already have created its binding.
            winner = db.get(ExternalIdentity, identity)
            if sync_email and email_in_use(db, profile.email, winner.user_id if winner else None):
                if winner and attempt < 4:
                    continue
                raise EmailConflict from None
            if attempt == 4:
                raise


@router.get("/callback")
def google_callback(request: Request, state: str = "", code: str = "", error: str = "", db: Session = Depends(get_db)):
    config = settings_for(request)
    if not config:
        return finish(request, "unavailable")
    attempt = consume_state(request, db, state)
    if not attempt:
        return finish(request, "invalid")
    if error == "access_denied":
        return finish(request, "cancelled")
    if error or not code or len(code) > 2048:
        return finish(request, "invalid")

    try:
        profile = verified_google_profile(config, code, attempt.nonce, attempt.verifier)
    except (httpx.TransportError, requests.RequestException, GoogleAuthError):
        return finish(request, "unavailable")
    except httpx.HTTPStatusError as failure:
        reason = "invalid" if failure.response.status_code == 400 else "unavailable"
        return finish(request, reason)
    except (ValueError, TypeError, AttributeError):
        return finish(request, "invalid")

    try:
        user = get_or_create_user(db, profile, request)
    except EmailConflict:
        return finish(request, "email_taken")
    token = add_session(db, user, request)
    db.commit()
    response = finish(request)
    respond(response, user, request, token)
    return response
