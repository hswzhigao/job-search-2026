import base64
import json
import time
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from fastapi.testclient import TestClient

from app import google_login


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
        return "verified-google-subject"

    monkeypatch.setattr(google_login, "verified_google_subject", exchange)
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
        assert original["username"].startswith("google-")
        assert owner.get("/api/interviews").status_code == 401
        assert callback(owner, state=flow["state"], code="issued").headers["Location"].endswith("google=invalid")
        assert len(verified) == 1
        again = begin(other)
        assert callback(other, state=again["state"], code="another-code").headers["Location"] == "/"
        assert other.get("/api/account/me").json()["id"] == original["id"]


def test_google_cancel_and_network_failure_do_not_create_a_session(client, monkeypatch):
    from app.main import app

    configure(monkeypatch)

    def unavailable(*args):
        raise httpx.ConnectTimeout("synthetic")

    monkeypatch.setattr(google_login, "verified_google_subject", unavailable)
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
              "iat": now, "exp": now + 900, "nonce": "expected", **change}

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
            google_login.verified_google_subject(config, "issued", "expected", "test-verifier")
    else:
        assert google_login.verified_google_subject(config, "issued", "expected", "test-verifier") == "google-sub"
