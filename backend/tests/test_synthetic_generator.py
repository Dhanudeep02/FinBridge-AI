"""Tests for the FinBridge AI synthetic data generator."""

import threading
from uuid import uuid4

import httpx

from data_generator.config import GeneratorConfig
from data_generator.generator import SyntheticEventGenerator
from data_generator.runner import run_generator_loop


def test_generator_produces_valid_personal_and_business_events() -> None:
    uid = uuid4()
    oid = uuid4()
    gen = SyntheticEventGenerator(
        GeneratorConfig(
            user_id=uid,
            organization_id=oid,
            include_income=True,
            include_expenses=True,
            include_business=True,
            seed=42,
        )
    )

    events = [gen.next_event() for _ in range(25)]
    types = {e["event_type"] for e in events}
    assert "expense.created" in types
    assert "income.created" in types
    assert "sale.created" in types

    for evt in events:
        assert evt["source"] == "synthetic"
        assert evt["schema_version"] == 1
        assert evt["amount_minor"] > 0
        assert evt["currency"] == "INR"
        assert evt["user_id"] == str(uid)
        assert evt["organization_id"] in (None, str(oid))
        assert "pin" not in evt["metadata"]
        assert "otp" not in evt["metadata"]
        assert "cvv" not in evt["metadata"]


def test_runner_stops_safely_via_max_events_and_stop_event() -> None:
    captured: list[dict] = []

    def _handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["Authorization"] == "Bearer test-token"
        captured.append({"url": str(request.url)})
        return httpx.Response(201, json={"status": "processed"})

    cfg = GeneratorConfig(
        user_id=uuid4(),
        interval_seconds=0.05,
        max_events=3,
        seed=7,
    )
    stop_event = threading.Event()
    sent = run_generator_loop(
        cfg,
        access_token="test-token",
        stop_event=stop_event,
        transport=httpx.MockTransport(_handler),
    )
    assert sent == 3
    assert len(captured) == 3

    # Pre-set stop_event stops loop immediately before sending.
    stop_now = threading.Event()
    stop_now.set()
    sent_zero = run_generator_loop(
        GeneratorConfig(user_id=uuid4(), interval_seconds=5.0, max_events=10),
        access_token="test-token",
        stop_event=stop_now,
        transport=httpx.MockTransport(_handler),
    )
    assert sent_zero == 0

