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

