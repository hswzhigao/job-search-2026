import base64
import json
import time
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from fastapi.testclient import TestClient

from app import google_login
from app.accounts import UserAccount
from app.google_login import ExternalIdentity, GOOGLE_ISSUER, GoogleProfile


def configure(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-client")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test-secret")
    monkeypatch.setenv("GOOGLE_REDIRECT_URI", "https://testserver/auth/google/callback")


def begin(browser):
    response = browser.get("/auth/google/start", follow_redirects=False)
    assert response.status_code == 303
    parsed = urlparse(response.headers["Location"])
    assert parsed.netloc == "accounts.google.com"
    query = {key: values[0] for key, values in parse_qs(parsed.query).items()}
    assert query["code_challenge_method"] == "S256" and len(query["nonce"]) == 43
    assert query["redirect_uri"] == "https://testserver/auth/google/callback"
    assert all(mark in response.headers["Set-Cookie"] for mark in ("HttpOnly", "Secure", "SameSite=lax"))
    return query


def callback(browser, **params):
    return browser.get("/auth/google/callback", params=params, follow_redirects=False)


def test_google_state_is_browser_bound_and_identity_survives_relogin(client, monkeypatch):
    from app.main import app

    configure(monkeypatch)
    verified = []

    def exchange(config, code, nonce, verifier):
        verified.append((code, nonce, verifier))
        assert config.client_id == "test-client"
        if code == "another-code":
            return GoogleProfile("verified-google-subject", "新昵称", "new@example.com", True)
        return GoogleProfile("verified-google-subject", "李同学", "Example.Person@example.com", True)

    monkeypatch.setattr(google_login, "verified_google_profile", exchange)
    with TestClient(app, base_url="https://testserver") as owner, TestClient(app, base_url="https://testserver") as other:
        flow = begin(owner)
        assert callback(other, state=flow["state"], code="issued").headers["Location"].endswith("google=invalid")
        assert not verified
        accepted = callback(owner, state=flow["state"], code="issued")
        assert accepted.headers["Location"] == "/"
        assert "__Host-jobsearch_session=" in accepted.headers.get("Set-Cookie")
        assert verified[0][:2] == ("issued", flow["nonce"])
        assert len(verified[0][2]) == 64
        original = owner.get("/api/account/me").json()
        assert original["username"] == "example-person"
        assert original["display_name"] == "李同学"
        assert original["email"] == "example.person@example.com"
        assert original["email_verified"] is True
        assert "email" not in owner.get("/api/workspace/home").json()["user"]
        assert owner.get("/api/interviews").status_code == 401
        assert callback(owner, state=flow["state"], code="issued").headers["Location"].endswith("google=invalid")
        assert len(verified) == 1
        again = begin(other)
        assert callback(other, state=again["state"], code="another-code").headers["Location"] == "/"
        after = other.get("/api/account/me").json()
        assert after["id"] == original["id"]
        assert after["username"] == original["username"]
        assert after["display_name"] == "新昵称"
        assert after["email"] == "new@example.com"


def test_google_cancel_and_network_failure_do_not_create_a_session(client, monkeypatch):
    from app.main import app

    configure(monkeypatch)

    def unavailable(*args):
        raise httpx.ConnectTimeout("synthetic")

    monkeypatch.setattr(google_login, "verified_google_profile", unavailable)
    with TestClient(app, base_url="https://testserver") as browser:
        flow = begin(browser)
        cancelled = callback(browser, state=flow["state"], error="access_denied")
        assert cancelled.headers["Location"] == "/account/?google=cancelled"
        flow = begin(browser)
        failing = callback(browser, state=flow["state"], code="issued")
        assert failing.headers["Location"] == "/account/?google=unavailable"
        assert browser.get("/api/account/me").status_code == 401


@pytest.mark.parametrize("change", [{}, {"aud": "other"}, {"iss": "https://other.example"}, {"exp": 1}, {"nonce": "different"}])
def test_regional_direct_only_accepts_matching_fresh_claims(change, monkeypatch):
    now = int(time.time())
    claims = {"iss": google_login.GOOGLE_ISSUER, "aud": "test-client", "sub": "google-sub",
              "iat": now, "exp": now + 900, "nonce": "expected", "name": "李同学",
              "email": "person@example.com", "email_verified": True, **change}

    def encode(part):
        return base64.urlsafe_b64encode(json.dumps(part).encode()).decode().rstrip("=")

    def reply(request):
        assert str(request.url) == google_login.REGIONAL_TOKEN_URL
        data = parse_qs(request.content.decode())
        assert data["code_verifier"] == ["test-verifier"]
        token = encode({"alg": "RS256", "kid": "test"}) + "." + encode(claims) + ".c2ln"
        return httpx.Response(200, json={"id_token": token})

    real_client = httpx.Client

    def client_factory(**options):
        assert options["proxy"] is None and options["trust_env"] is False and options["follow_redirects"] is False
        return real_client(transport=httpx.MockTransport(reply), **options)

    monkeypatch.setattr(google_login.httpx, "Client", client_factory)
    config = google_login.GoogleSettings("test-client", "secret", "https://testserver/auth/google/callback", direct_regional=True)
    if change:
        with pytest.raises(ValueError):
            google_login.verified_google_profile(config, "issued", "expected", "test-verifier")
    else:
        assert google_login.verified_google_profile(config, "issued", "expected", "test-verifier") == GoogleProfile("google-sub", "李同学", "person@example.com", True)



def test_google_profile_repairs_legacy_username_and_respects_collisions(client, db):
    legacy = UserAccount(id="legacy-id", username="google-123456789012345678")
    local = UserAccount(id="local-id", username="applicant", email="applicant@example.com")
    db.add_all([legacy, local])
    db.flush()
    db.add(ExternalIdentity(issuer=GOOGLE_ISSUER, subject="old-google", user_id=legacy.id))
    db.commit()

    profile = GoogleProfile("old-google", "同学", "applicant@other.org", True)
    user = google_login.get_or_create_user(db, profile)
    db.commit()
    assert user.id == legacy.id
    assert user.username.startswith("applicant-")
    assert user.email == "applicant@other.org"
    assert db.get(UserAccount, local.id).username == "applicant"

    conflict = google_login.get_or_create_user(db, GoogleProfile("old-google", "同学", "APPLICANT@example.com", True))
    assert conflict.id == legacy.id and conflict.email == "applicant@other.org"
    updated = google_login.get_or_create_user(db, GoogleProfile("old-google"))
    assert updated.username == user.username
    assert updated.email == profile.email
    assert updated.display_name == profile.display_name


def test_unverified_google_email_stays_unverified_and_does_not_set_username(client, db):
    profile = GoogleProfile.from_claims("new-google", {"email": "applicant@example.com", "email_verified": False})
    user = google_login.get_or_create_user(db, profile)
    db.commit()
    assert user.username.startswith("google-user-")
    assert user.email == profile.email
    assert user.email_verified is False
