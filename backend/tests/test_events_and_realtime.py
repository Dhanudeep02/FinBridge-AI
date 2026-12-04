"""Tests for Phase 4: Event Ingestion, Idempotency, Webhooks, and Authorized WebSockets."""

from datetime import datetime, timezone
import json
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from starlette.websockets import WebSocketDisconnect

from app.modules.payments.sandbox import compute_webhook_signature


def _register(client: TestClient, email: str) -> tuple[dict[str, str], str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Event User", "email": email, "password": "Password123"},
    )
    assert res.status_code == 201
    body = res.json()
    return {"Authorization": f"Bearer {body['access_token']}"}, body["user"]["id"]


def test_event_validation_and_unauthorized_target(client: TestClient) -> None:
    headers_a, uid_a = _register(client, "evta@example.com")
    headers_b, uid_b = _register(client, "evtb@example.com")
    now = datetime.now(timezone.utc).isoformat()

    # Unknown source rejected.
    bad_src = client.post(
        "/api/v1/events/ingest",
        json={
            "event_id": "evt_bad_src",
            "event_type": "expense.created",
            "source": "bank_scrape",
            "schema_version": 1,
            "user_id": uid_a,
            "amount_minor": 10000,
            "currency": "INR",
            "category": "Food",
            "occurred_at": now,
        },
        headers=headers_a,
    )
    assert bad_src.status_code == 422

    # Prohibited credential key in metadata rejected.
    bad_meta = client.post(
        "/api/v1/events/ingest",
        json={
            "event_id": "evt_bad_meta",
            "event_type": "expense.created",
            "source": "synthetic",
            "schema_version": 1,
            "user_id": uid_a,
            "amount_minor": 10000,
            "currency": "INR",
            "category": "Food",
            "occurred_at": now,
            "metadata": {"upi_pin": "1234"},
        },
        headers=headers_a,
    )
    assert bad_meta.status_code == 422

    # Cross-user injection rejected.
    forged = client.post(
        "/api/v1/events/ingest",
        json={
            "event_id": "evt_forged",
            "event_type": "expense.created",
            "source": "synthetic",
            "schema_version": 1,
            "user_id": uid_b,
            "amount_minor": 10000,
            "currency": "INR",
            "category": "Food",
            "occurred_at": now,
        },
        headers=headers_a,
    )
    assert forged.status_code == 403
    assert client.get("/api/v1/events/history", headers=headers_b).json() == []


def test_duplicate_idempotent_event_and_failure_retry(client: TestClient) -> None:
    headers, uid = _register(client, "idem@example.com")
    now = datetime.now(timezone.utc).isoformat()

    payload = {
        "event_id": "syn_idem_001",
        "event_type": "expense.created",
        "source": "synthetic",
        "schema_version": 1,
        "user_id": uid,
        "amount_minor": 50000,
        "currency": "INR",
        "category": "Food",
        "occurred_at": now,
        "metadata": {"merchant_name": "Fresh Mart", "description": "Groceries"},
    }

    first = client.post("/api/v1/events/ingest", json=payload, headers=headers)
    assert first.status_code == 201
    assert first.json()["status"] == "processed"
    assert first.json()["duplicate"] is False

    # Replay same event -> 200 duplicate, no second expense created.
    replay = client.post("/api/v1/events/ingest", json=payload, headers=headers)
    assert replay.status_code == 200
    assert replay.json()["duplicate"] is True
    assert len(client.get("/api/v1/expenses", headers=headers).json()) == 1

    # Processing failure recorded safely and recoverable via retry.
    failing_payload = {
        "event_id": "syn_fail_001",
        "event_type": "income.created",
        "source": "synthetic",
        "schema_version": 1,
        "user_id": uid,
        "amount_minor": 200000,
        "currency": "INR",
        "category": "salary",
        "occurred_at": now,
        "metadata": {"title": "Bonus", "simulate_failure": True},
    }
    failed = client.post("/api/v1/events/ingest", json=failing_payload, headers=headers)
    assert failed.status_code == 202
    assert failed.json()["status"] == "failed"
    assert "Simulated" in failed.json()["error_message"]
    event_row_id = failed.json()["id"]

    retried = client.post(f"/api/v1/events/{event_row_id}/retry", headers=headers)
    assert retried.status_code == 200
    assert retried.json()["status"] == "processed"
    assert len(client.get("/api/v1/finance/income", headers=headers).json()) == 1


def test_sandbox_webhook_hmac_verification_and_idempotency(client: TestClient) -> None:
    headers, uid = _register(client, "whuser@example.com")

    order = client.post(
        "/api/v1/payments/create-order",
        json={"amount_minor": 75000, "payment_method": "sandbox_upi", "provider": "razorpay_sandbox"},
        headers=headers,
    ).json()

    wh_body = json.dumps(
        {
            "event_id": "rzp_evt_1001",
            "event_type": "payment.captured",
            "provider_order_id": order["provider_order_id"],
            "provider_payment_id": "pay_rzp_sbx_1",
            "amount_minor": 75000,
            "currency": "INR",
            "payment_method": "sandbox_upi",
        }
    ).encode("utf-8")

    # Missing or tampered signature rejected with 401.
    bad = client.post(
        "/api/v1/webhooks/payments/razorpay_sandbox",
        content=wh_body,
        headers={"Content-Type": "application/json", "X-Razorpay-Signature": "deadbeef"},
    )
    assert bad.status_code == 401

    sig = compute_webhook_signature(wh_body, "test-only-webhook-secret-32chars")
    good = client.post(
        "/api/v1/webhooks/payments/razorpay_sandbox",
        content=wh_body,
        headers={"Content-Type": "application/json", "X-Razorpay-Signature": sig},
    )
    assert good.status_code == 201
    assert good.json()["status"] == "processed"

    # Duplicate webhook delivery does not duplicate transaction.
    dup = client.post(
        "/api/v1/webhooks/payments/razorpay_sandbox",
        content=wh_body,
        headers={"Content-Type": "application/json", "X-Razorpay-Signature": sig},
    )
    assert dup.status_code == 200
    assert dup.json()["duplicate"] is True

    updated_payment = client.get(f"/api/v1/payments/{order['id']}", headers=headers).json()
    assert updated_payment["payment_status"] == "captured"
    assert updated_payment["is_sandbox"] is True
    assert updated_payment["user_id"] == uid


def test_authorized_websocket_delivery_isolation_and_reconnection(client: TestClient) -> None:
    headers_a, uid_a = _register(client, "wsa@example.com")
    headers_b, _ = _register(client, "wsb@example.com")

    # Reject missing or invalid WS ticket.
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/api/v1/ws/transactions?ticket=invalid_ticket") as ws:
            ws.receive_json()

    ticket_a = client.post("/api/v1/auth/ws-ticket", headers=headers_a).json()["ticket"]
    ticket_b = client.post("/api/v1/auth/ws-ticket", headers=headers_b).json()["ticket"]

    with client.websocket_connect(f"/api/v1/ws/transactions?ticket={ticket_a}") as ws_a:
        assert ws_a.receive_json() == {"type": "connected", "channel": "transactions"}

        # Single-use ticket cannot be reused.
        with pytest.raises(WebSocketDisconnect):
            with client.websocket_connect(f"/api/v1/ws/transactions?ticket={ticket_a}") as ws_reuse:
                ws_reuse.receive_json()

        with client.websocket_connect(f"/api/v1/ws/dashboard?ticket={ticket_b}") as ws_b:
            assert ws_b.receive_json() == {"type": "connected", "channel": "dashboard"}

            # Ping/pong works.
            ws_a.send_text("ping")
            assert ws_a.receive_json() == {"type": "pong"}

            # Ingest synthetic event for User A -> User A receives minimal WS event; User B does not.
            evt_res = client.post(
                "/api/v1/events/ingest",
                json={
                    "event_id": f"syn_ws_{uuid4().hex[:8]}",
                    "event_type": "expense.created",
                    "source": "synthetic",
                    "schema_version": 1,
                    "user_id": uid_a,
                    "amount_minor": 32000,
                    "currency": "INR",
                    "category": "Transport",
                    "occurred_at": datetime.now(timezone.utc).isoformat(),
                    "metadata": {"description": "Metro card top-up"},
                },
                headers=headers_a,
            )
            assert evt_res.status_code == 201

            msg_a = ws_a.receive_json()
            assert msg_a["type"] == "financial_event"
            assert msg_a["source"] == "synthetic"
            assert msg_a["event_type"] == "expense.created"
            assert "amount_minor" not in msg_a  # Minimal data only

            # Reconnect User A with a fresh ticket.
            ws_b.send_text("ping")
            assert ws_b.receive_json() == {"type": "pong"}  # Confirms no User A event leaked to ws_b!

    # Reconnect after disconnect using a new ticket.
    ticket_a2 = client.post("/api/v1/auth/ws-ticket", headers=headers_a).json()["ticket"]
    with client.websocket_connect(f"/api/v1/ws/transactions?ticket={ticket_a2}") as ws_a2:
        assert ws_a2.receive_json() == {"type": "connected", "channel": "transactions"}

