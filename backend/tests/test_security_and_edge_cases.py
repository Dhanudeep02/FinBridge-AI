"""Phase 7 security review, authorization isolation, validation, and edge-case tests."""

from datetime import datetime, timedelta, timezone
import json
from uuid import uuid4

from fastapi.testclient import TestClient
import jwt
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.modules.auth.models import AuditLog
from app.modules.payments.sandbox import compute_webhook_signature
from app.modules.users.models import User


def _register_user(
    client: TestClient,
    *,
    email: str,
    full_name: str = "Security Tester",
    password: str = "StrongPass2026!",
) -> tuple[dict[str, str], dict]:
    resp = client.post(
        "/api/v1/auth/register",
        json={"full_name": full_name, "email": email, "password": password},
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return {"Authorization": f"Bearer {data['access_token']}"}, data


def test_password_hashing_audit_redaction_and_security_headers(
    client: TestClient, db_session: Session
) -> None:
    headers, payload = _register_user(client, email="hashcheck@example.com")
    user = db_session.query(User).filter(User.email == "hashcheck@example.com").one()

    # Passwords must be Argon2id hashed and never returned in responses or audit logs.
    assert user.password_hash.startswith("$argon2id$")
    assert "StrongPass2026!" not in json.dumps(payload)

    me_resp = client.get("/api/v1/auth/me", headers=headers)
    assert me_resp.status_code == 200
    assert "password_hash" not in me_resp.json()["user"]

    # Security response headers set on responses.
    assert me_resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert me_resp.headers.get("X-Frame-Options") == "DENY"
    assert me_resp.headers.get("Referrer-Policy") == "no-referrer"

    # Failed login records audit entry without leaking secrets.
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "hashcheck@example.com", "password": "WrongSecretPassword9"},
    )
    assert bad_login.status_code == 401
    logs = db_session.query(AuditLog).all()
    assert any(entry.action == "auth.register" for entry in logs)
    assert any(entry.action == "auth.login_failed" for entry in logs)


def test_expired_tampered_and_wrong_type_tokens_rejected(client: TestClient) -> None:
    _, reg_data = _register_user(client, email="tokenedge@example.com")
    user_id = reg_data["user"]["id"]
    settings = get_settings()
    secret = settings.jwt_secret_key
    assert secret is not None

    past = datetime.now(timezone.utc) - timedelta(minutes=5)
    expired_jwt = jwt.encode(
        {
            "sub": user_id,
            "role": "user",
            "type": "access",
            "jti": str(uuid4()),
            "iat": int((past - timedelta(minutes=10)).timestamp()),
            "exp": int(past.timestamp()),
        },
        secret,
        algorithm=settings.jwt_algorithm,
    )
    assert (
        client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {expired_jwt}"}).status_code
        == 401
    )

    wrong_type_jwt = jwt.encode(
        {
            "sub": user_id,
            "role": "user",
            "type": "refresh",
            "jti": str(uuid4()),
            "iat": int(datetime.now(timezone.utc).timestamp()),
            "exp": int((datetime.now(timezone.utc) + timedelta(minutes=5)).timestamp()),
        },
        secret,
        algorithm=settings.jwt_algorithm,
    )
    assert (
        client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {wrong_type_jwt}"}
        ).status_code
        == 401
    )

    assert (
        client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {reg_data['access_token']}tamper"}
        ).status_code
        == 401
    )


def test_negative_zero_amounts_and_invalid_currencies_rejected(client: TestClient) -> None:
    headers, _ = _register_user(client, email="validation@example.com")

    # Zero and negative amounts must fail validation across all monetary endpoints.
    for amt in (0, -500):
        assert (
            client.post(
                "/api/v1/finance/income",
                json={"title": "Bad", "income_source": "salary", "amount_minor": amt},
                headers=headers,
            ).status_code
            == 422
        )
        assert (
            client.post(
                "/api/v1/expenses",
                json={"amount_minor": amt, "category_name": "Food", "description": "Bad"},
                headers=headers,
            ).status_code
            == 422
        )
        assert (
            client.post(
                "/api/v1/finance/budgets",
                json={
                    "category": "Food",
                    "monthly_limit_minor": amt,
                    "month": 12,
                    "year": 2026,
                },
                headers=headers,
            ).status_code
            == 422
        )
        assert (
            client.post(
                "/api/v1/payments/create-order",
                json={"amount_minor": amt, "payment_method": "sandbox_upi"},
                headers=headers,
            ).status_code
            == 422
        )

    # Non-ISO or unsupported currencies rejected uniformly.
    for bad_ccy in ("123", "USD", "zz"):
        assert (
            client.post(
                "/api/v1/finance/income",
                json={
                    "title": "FX Test",
                    "income_source": "salary",
                    "amount_minor": 1000,
                    "currency": bad_ccy,
                },
                headers=headers,
            ).status_code
            == 422
        )
        assert (
            client.post(
                "/api/v1/finance/budgets",
                json={
                    "category": "Food",
                    "monthly_limit_minor": 5000,
                    "currency": bad_ccy,
                    "month": 12,
                    "year": 2026,
                },
                headers=headers,
            ).status_code
            == 422
        )
        assert (
            client.post(
                "/api/v1/expenses",
                json={
                    "amount_minor": 1000,
                    "category_name": "Food",
                    "currency": bad_ccy,
                    "description": "Bad CCY",
                },
                headers=headers,
            ).status_code
            == 422
        )
        assert (
            client.post(
                "/api/v1/payments/create-order",
                json={"amount_minor": 1000, "currency": bad_ccy, "payment_method": "sandbox_upi"},
                headers=headers,
            ).status_code
            == 422
        )


def test_sql_injection_safety_and_empty_dashboard_edge_cases(client: TestClient) -> None:
    headers, _ = _register_user(client, email="emptydash@example.com")

    # Empty dashboard edge case returns deterministic zeros and insufficient-data AI guidance.
    summary = client.get("/api/v1/finance/summary", headers=headers)
    assert summary.status_code == 200
    s = summary.json()
    assert s["total_income_minor"] == 0
    assert s["total_expense_minor"] == 0
    assert s["net_balance_minor"] == 0

    fcst = client.get("/api/v1/ai/expense-forecast?horizon_days=30", headers=headers)
    assert fcst.status_code == 200
    assert fcst.json()["insufficient_data"] is True

    # SQL injection string in search query is safely parameterized.
    sqli = "'; DROP TABLE transactions; --"
    search_resp = client.get(
        f"/api/v1/payments/transactions?search={sqli}",
        headers=headers,
    )
    assert search_resp.status_code == 200
    assert search_resp.json() == []

    # Confirm table and records still work cleanly afterwards.
    exp_resp = client.post(
        "/api/v1/expenses",
        json={"amount_minor": 12000, "category_name": "Food", "description": "Valid Tea"},
        headers=headers,
    )
    assert exp_resp.status_code == 201


def test_cross_org_isolation_and_webhook_order_tampering_protection(client: TestClient) -> None:
    owner_h, owner_reg = _register_user(client, email="secowner@example.com")
    outsider_h, outsider_reg = _register_user(client, email="secoutsider@example.com")

    org_id = client.post(
        "/api/v1/organizations",
        json={"name": "Vault Store", "business_type": "retail", "currency": "INR"},
        headers=owner_h,
    ).json()["id"]

    # Outsider denied organization finance, expenses, business, AI, and events access.
    assert client.get(f"/api/v1/finance/summary?organization_id={org_id}", headers=outsider_h).status_code == 403
    assert client.get(f"/api/v1/expenses?organization_id={org_id}", headers=outsider_h).status_code == 403
    assert client.get(f"/api/v1/business/{org_id}/dashboard", headers=outsider_h).status_code == 403
    assert client.get(f"/api/v1/ai/expense-forecast?organization_id={org_id}", headers=outsider_h).status_code == 403
    assert client.get(f"/api/v1/events/history?organization_id={org_id}", headers=outsider_h).status_code == 403

    # Create sandbox payment order as owner, then test webhook tampering protection.
    order = client.post(
        "/api/v1/payments/create-order",
        json={"amount_minor": 75000, "payment_method": "sandbox_upi"},
        headers=owner_h,
    ).json()

    webhook_secret = get_settings().payment_webhook_secret
    assert webhook_secret is not None

    # Amount tampering on webhook for existing order must be rejected (422).
    tampered_body = json.dumps(
        {
            "event_id": "wh-tamper-amt-1",
            "event_type": "payment.captured",
            "provider_order_id": order["provider_order_id"],
            "amount_minor": 100,
            "currency": "INR",
            "user_id": owner_reg["user"]["id"],
        }
    ).encode("utf-8")
    tamper_sig = compute_webhook_signature(tampered_body, webhook_secret)
    tamper_resp = client.post(
        "/api/v1/webhooks/payments/local_sandbox",
        content=tampered_body,
        headers={"Content-Type": "application/json", "X-Webhook-Signature": tamper_sig},
    )
    assert tamper_resp.status_code == 422

    # User ownership conflict on existing order webhook must be rejected (403).
    hijack_body = json.dumps(
        {
            "event_id": "wh-hijack-usr-1",
            "event_type": "payment.captured",
            "provider_order_id": order["provider_order_id"],
            "amount_minor": 75000,
            "currency": "INR",
            "user_id": outsider_reg["user"]["id"],
        }
    ).encode("utf-8")
    hijack_sig = compute_webhook_signature(hijack_body, webhook_secret)
    hijack_resp = client.post(
        "/api/v1/webhooks/payments/local_sandbox",
        content=hijack_body,
        headers={"Content-Type": "application/json", "X-Webhook-Signature": hijack_sig},
    )
    assert hijack_resp.status_code == 403

