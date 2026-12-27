from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select

from app import accounts
from app.accounts import AccountCaptcha, UserAccount, UserSession, utcnow

SITE = "https://testserver"
WEB = {"Origin": SITE, "X-Account-Request": "1"}
BODY = {"email":"candidate@example.org", "username": "Applicant-1", "password": "Ab1234"}
CODE = "ADV27"


def challenge(browser):
    response = browser.get("/api/account/captcha")
    assert response.status_code == 200
    assert response.headers["Content-Type"] == "image/png"
    assert response.content.startswith(b"\x89PNG\r\n\x1a\n")
    assert response.headers["Cache-Control"] == "no-store"
    return {"captcha_id": response.headers["X-Captcha-Id"], "captcha_code": CODE.lower()}


def test_registration_login_logout_and_separate_accounts(client, db, monkeypatch):
    from app.main import app

    monkeypatch.setattr(accounts, "captcha_code", lambda: CODE)
    with TestClient(app, base_url=SITE) as first, TestClient(app, base_url=SITE) as second:
        created = first.post("/api/account/register", json={**BODY, **challenge(first)}, headers=WEB)
        assert created.status_code == 201, created.text
        assert created.json()["username"] == "applicant-1"
        cookie = created.headers["Set-Cookie"]
        assert all(piece in cookie for piece in ("__Host-jobsearch_session", "HttpOnly", "Secure", "SameSite=lax"))
        token = first.cookies["__Host-jobsearch_session"]
        assert first.get("/api/account/me").json() == created.json()

        another = second.post("/api/account/register", json={**BODY, **challenge(second), "username": "Applicant-2", "email":"other@example.org"}, headers=WEB)
        assert another.status_code == 201
        assert second.get("/api/account/me").json()["id"] != created.json()["id"]
        assert first.get("/api/interviews").status_code == 401

        repeated = second.post("/api/account/register", json={**BODY, **challenge(second)}, headers=WEB)
        assert repeated.status_code == 409
        assert second.get("/api/account/me").json()["id"] == another.json()["id"]
        assert first.post("/api/account/logout", headers=WEB).status_code == 204
        assert first.get("/api/account/me").status_code == 401
        assert first.get("/api/account/me", headers={"Cookie": "__Host-jobsearch_session=" + token}).status_code == 401
        assert first.post("/api/account/login", json={**BODY, **challenge(first)}, headers=WEB).json()["id"] == created.json()["id"]

        users = db.scalars(select(UserAccount)).all()
        assert all(user.password_hash.startswith("$argon2id$") for user in users)
        assert len({user.password_hash for user in users}) == 2
        assert all(session.digest != token for session in db.scalars(select(UserSession)))


def test_account_request_origin_and_expiry(client, db, monkeypatch):
    from app.main import app

    monkeypatch.setattr(accounts, "captcha_code", lambda: CODE)
    with TestClient(app, base_url=SITE) as browser:
        body = {**BODY, **challenge(browser)}
        assert browser.post("/api/account/register", json=body).status_code == 403
        assert browser.post("/api/account/register", json=body, headers={**WEB, "Origin":"https://unexpected.example"}).status_code == 403
        invalid = browser.post("/api/account/register", json={**body, "password":"short"}, headers=WEB)
        assert invalid.status_code == 422 and "short" not in invalid.text
        assert browser.post("/api/account/register", json=body, headers=WEB).status_code == 201
        assert browser.post("/api/account/login", json={**BODY, **challenge(browser), "password":"wrong"}, headers=WEB).status_code == 401
        assert browser.post("/api/account/login", json={**BODY, **challenge(browser), "username":"missing"}, headers=WEB).status_code == 401
        stored = db.scalar(select(UserSession))
        stored.expires_at = utcnow() - timedelta(seconds=1)
        db.commit()
        assert browser.get("/api/account/me").status_code == 401


def test_picture_captcha_is_required_single_use_and_expires(client, db, monkeypatch):
    from app.main import app

    monkeypatch.setattr(accounts, "captcha_code", lambda: CODE)
    with TestClient(app, base_url=SITE) as browser:
        assert browser.post("/api/account/register", json=BODY, headers=WEB).status_code == 422

        body = {**BODY, **challenge(browser)}
        assert browser.post("/api/account/register", json={**body, "captcha_code":"BBBBB"}, headers=WEB).status_code == 400
        assert browser.post("/api/account/register", json=body, headers=WEB).status_code == 400

        body = {**BODY, **challenge(browser)}
        db.get(AccountCaptcha, body["captcha_id"]).expires_at = utcnow() - timedelta(seconds=1)
        db.commit()
        assert browser.post("/api/account/register", json=body, headers=WEB).status_code == 400

        body = {**BODY, **challenge(browser)}
        assert browser.post("/api/account/register", json=body, headers=WEB).status_code == 201
        assert browser.post("/api/account/login", json=body, headers=WEB).status_code == 400
