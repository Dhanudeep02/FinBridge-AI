"""Tests for Module 1: Digital Payments and Transaction Search."""

from fastapi.testclient import TestClient


def _register_and_headers(client: TestClient, email: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Tester", "email": email, "password": "Password123"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_sandbox_order_verification_and_search(client: TestClient) -> None:
    headers = _register_and_headers(client, "payuser@example.com")

    # Blocks credential keywords in reference_note.
    blocked = client.post(
        "/api/v1/payments/create-order",
        json={
            "amount_minor": 50000,
            "payment_method": "sandbox_card",
            "reference_note": "cvv 123 test",
        },
        headers=headers,
    )
    assert blocked.status_code == 422

    order = client.post(
        "/api/v1/payments/create-order",
        json={
            "amount_minor": 50000,
            "payment_method": "sandbox_upi",
            "reference_note": "Grocery test payment",
        },
        headers=headers,
    )
    assert order.status_code == 201
    pay = order.json()
    assert pay["is_sandbox"] is True
    assert pay["payment_status"] == "created"

    verified = client.post(
        f"/api/v1/payments/{pay['id']}/verify",
        json={"outcome": "captured"},
        headers=headers,
    )
    assert verified.status_code == 200
    vdata = verified.json()
    assert vdata["payment_status"] == "captured"
    assert vdata["transaction_id"] is not None

    # Cannot re-verify finalized payment.
    reverify = client.post(
        f"/api/v1/payments/{pay['id']}/verify",
        json={"outcome": "captured"},
        headers=headers,
    )
    assert reverify.status_code == 400

    # History, summary, and transaction search.
    hist = client.get("/api/v1/payments/history?search=Grocery", headers=headers)
    assert hist.status_code == 200
    assert len(hist.json()) == 1

    summary = client.get("/api/v1/payments/summary", headers=headers).json()
    assert summary["captured_amount_minor"] == 50000
    assert summary["by_method"]["sandbox_upi"] == 50000

    txns = client.get("/api/v1/payments/transactions?source=sandbox", headers=headers)
    assert txns.status_code == 200
    assert len(txns.json()) == 1
    assert txns.json()[0]["amount_minor"] == 50000


def test_payment_cross_user_isolation(client: TestClient) -> None:
    user_a = _register_and_headers(client, "paya@example.com")
    user_b = _register_and_headers(client, "payb@example.com")

    pay_id = client.post(
        "/api/v1/payments/create-order",
        json={"amount_minor": 25000, "payment_method": "sandbox_wallet"},
        headers=user_a,
    ).json()["id"]

    assert client.get(f"/api/v1/payments/{pay_id}", headers=user_b).status_code == 403
    assert client.get("/api/v1/payments/history", headers=user_b).json() == []

