"""Authentication, token lifecycle, and profile security tests."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.modules.users.models import User


def _register(client: TestClient, email: str, password: str = "StrongPass123", name: str = "Asha Devi"):
    return client.post(
        "/api/v1/auth/register",
        json={
            "full_name": name,
            "email": email,
            "password": password,
            "preferred_language": "en",
        },
    )


def test_register_hashes_password_and_returns_tokens(client: TestClient, db_session: Session) -> None:
    res = _register(client, "asha@example.com", "SecretPass99")
    assert res.status_code == 201
    data = res.json()
    assert data["token_type"] == "bearer"
    assert "access_token" in data
    assert "refresh_token" in data
    assert "password_hash" not in data["user"]
    assert data["user"]["email"] == "asha@example.com"
    assert data["user"]["platform_role"] == "user"

    user_row = db_session.query(User).filter(User.email == "asha@example.com").one()
    assert user_row.password_hash != "SecretPass99"
    assert user_row.password_hash.startswith("$argon2")


def test_register_duplicate_email_rejected(client: TestClient) -> None:
    assert _register(client, "dup@example.com").status_code == 201
    dup = _register(client, "DUP@example.com")
    assert dup.status_code == 409


def test_register_rejects_weak_password_and_extra_fields(client: TestClient) -> None:
    weak = _register(client, "weak@example.com", "onlyletters")
    assert weak.status_code == 422

    forged_role = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Attacker",
            "email": "attacker@example.com",
            "password": "Password123",
            "platform_role": "admin",
        },
    )
    assert forged_role.status_code == 422


def test_login_valid_and_invalid_credentials(client: TestClient) -> None:
    _register(client, "ravi@example.com", "RaviPass2026")

    bad_pw = client.post(
        "/api/v1/auth/login",
        json={"email": "ravi@example.com", "password": "WrongPassword1"},
    )
    assert bad_pw.status_code == 401

    bad_email = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "RaviPass2026"},
    )
    assert bad_email.status_code == 401

    ok = client.post(
        "/api/v1/auth/login",
        json={"email": "ravi@example.com", "password": "RaviPass2026"},
    )
    assert ok.status_code == 200
    assert ok.json()["user"]["email"] == "ravi@example.com"


def test_protected_endpoints_require_valid_bearer_token(client: TestClient) -> None:
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/users/profile").status_code == 401
    assert client.get("/api/v1/organizations").status_code == 401

    bad_token = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not.a.valid.jwt"},
    )
    assert bad_token.status_code == 401


def test_refresh_rotation_and_logout_revocation(client: TestClient) -> None:
    reg = _register(client, "rotate@example.com", "RotatePass12").json()
    first_refresh = reg["refresh_token"]
    access = reg["access_token"]

    rotated = client.post("/api/v1/auth/refresh", json={"refresh_token": first_refresh})
    assert rotated.status_code == 200
    second_refresh = rotated.json()["refresh_token"]
    assert second_refresh != first_refresh

    # Replaying first_refresh detects theft and revokes the family (including second_refresh).
    replay = client.post("/api/v1/auth/refresh", json={"refresh_token": first_refresh})
    assert replay.status_code == 401
    after_replay = client.post("/api/v1/auth/refresh", json={"refresh_token": second_refresh})
    assert after_replay.status_code == 401

    # Fresh login -> logout -> refresh token rejected.
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "rotate@example.com", "password": "RotatePass12"},
    ).json()
    logout_res = client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": login["refresh_token"]},
        headers={"Authorization": f"Bearer {access}"},
    )
    assert logout_res.status_code == 204
    assert (
        client.post("/api/v1/auth/refresh", json={"refresh_token": login["refresh_token"]}).status_code
        == 401
    )


def test_profile_and_language_update(client: TestClient) -> None:
    reg = _register(client, "profile@example.com", "ProfilePass12").json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    upd = client.put(
        "/api/v1/users/profile",
        json={"full_name": "Updated Name", "phone": "+919876543210"},
        headers=headers,
    )
    assert upd.status_code == 200
    assert upd.json()["full_name"] == "Updated Name"
    assert upd.json()["phone"] == "+919876543210"

    lang = client.put(
        "/api/v1/users/language",
        json={"preferred_language": "te"},
        headers=headers,
    )
    assert lang.status_code == 200
    assert lang.json()["preferred_language"] == "te"


def test_google_login_verification_and_unconfigured_guard(
    client: TestClient,
    monkeypatch,
) -> None:
    from app.core.config import get_settings

    # Returns 503 cleanly when GOOGLE_CLIENT_ID is not configured.
    no_cfg = client.post(
        "/api/v1/auth/google",
        json={"id_token": "x" * 30},
    )
    assert no_cfg.status_code == 503

    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-google-client-id.apps.googleusercontent.com")
    get_settings.cache_clear()

    now_ts = 4_102_444_800  # 2100-01-01T00:00:00Z
    mock_claims = {
        "sub": "google-sub-123",
        "aud": "test-google-client-id.apps.googleusercontent.com",
        "iss": "https://accounts.google.com",
        "email": "GoogleUser@Example.com",
        "email_verified": "true",
        "name": "Meera Reddy",
        "exp": str(now_ts),
    }
    monkeypatch.setattr(
        "app.modules.auth.google_oidc._fetch_google_tokeninfo",
        lambda _tok: dict(mock_claims),
    )

    res = client.post(
        "/api/v1/auth/google",
        json={"id_token": "valid.google.id.token.string", "preferred_language": "hi"},
    )
    assert res.status_code == 200, res.text
    body = res.json()
    assert body["user"]["email"] == "googleuser@example.com"
    assert body["user"]["full_name"] == "Meera Reddy"
    assert body["user"]["preferred_language"] == "hi"
    assert "password_hash" not in body["user"]

    # Second Google sign-in reuses existing user cleanly.
    res2 = client.post("/api/v1/auth/google", json={"id_token": "valid.google.id.token.string"})
    assert res2.status_code == 200
    assert res2.json()["user"]["id"] == body["user"]["id"]

    # Unverified Google email must be rejected (401).
    monkeypatch.setattr(
        "app.modules.auth.google_oidc._fetch_google_tokeninfo",
        lambda _tok: {**mock_claims, "email_verified": "false"},
    )
    assert (
        client.post(
            "/api/v1/auth/google",
            json={"id_token": "unverified.google.id.token"},
        ).status_code
        == 401
    )

    # Audience mismatch must be rejected (401).
    monkeypatch.setattr(
        "app.modules.auth.google_oidc._fetch_google_tokeninfo",
        lambda _tok: {**mock_claims, "aud": "wrong-client-id.apps.googleusercontent.com"},
    )
    assert (
        client.post(
            "/api/v1/auth/google",
            json={"id_token": "wrongaud.google.id.token"},
        ).status_code
        == 401
    )
    get_settings.cache_clear()


