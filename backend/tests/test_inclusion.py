"""Tests for Module 5: Financial Inclusion and Complete End-to-End User Journey."""

from datetime import datetime, timezone

from fastapi.testclient import TestClient


def test_inclusion_simple_dashboard_guidance_lessons_and_glossary(client: TestClient) -> None:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Lakshmi",
            "email": "lakshmi@example.com",
            "password": "Password123",
            "preferred_language": "te",
        },
    ).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    client.post(
        "/api/v1/finance/income",
        json={"title": "Shop Earnings", "income_source": "business_revenue", "amount_minor": 2000000},
        headers=headers,
    )
    client.post(
        "/api/v1/expenses",
        json={"amount_minor": 500000, "category_name": "Food", "description": "Groceries"},
        headers=headers,
    )

    dash = client.get("/api/v1/inclusion/simple-dashboard", headers=headers)
    assert dash.status_code == 200
    d = dash.json()
    assert d["language"] == "te"
    assert d["money_in_minor"] == 2000000
    assert d["money_out_minor"] == 500000
    assert d["money_left_minor"] == 1500000
    assert d["status_label"] == "Balanced"

    guide = client.get("/api/v1/inclusion/budget-guidance", headers=headers).json()
    assert guide["suggested_needs_minor"] == 1000000
    assert guide["suggested_wants_minor"] == 600000
    assert guide["suggested_savings_minor"] == 400000

    lessons = client.get("/api/v1/inclusion/lessons?lang=hi", headers=headers).json()
    assert len(lessons) == 3
    assert lessons[0]["completed"] is False

    complete = client.post("/api/v1/inclusion/lessons/budgeting-basics/complete", headers=headers)
    assert complete.status_code == 204

    lessons_after = client.get("/api/v1/inclusion/lessons", headers=headers).json()
    assert any(l["slug"] == "budgeting-basics" and l["completed"] is True for l in lessons_after)

    terms = client.get("/api/v1/inclusion/glossary?search=Budget", headers=headers).json()
    assert len(terms) == 1
    assert terms[0]["term"] == "Budget"


def test_complete_user_journey_register_login_income_expense_budget_summary(
    client: TestClient,
) -> None:
    """Verify full user journey: register -> login -> income -> expense -> budget -> summary."""
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Kiran Kumar",
            "email": "kiran.journey@example.com",
            "password": "JourneyPass123",
            "preferred_language": "en",
        },
    )
    assert reg.status_code == 201

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "kiran.journey@example.com", "password": "JourneyPass123"},
    )
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    inc = client.post(
        "/api/v1/finance/income",
        json={"title": "October Salary", "income_source": "salary", "amount_minor": 6000000},
        headers=headers,
    )
    assert inc.status_code == 201

    exp = client.post(
        "/api/v1/expenses",
        json={
            "amount_minor": 450000,
            "category_name": "Food",
            "merchant_name": "Local Market",
            "description": "Monthly groceries",
            "payment_method": "sandbox_upi",
        },
        headers=headers,
    )
    assert exp.status_code == 201

    now = datetime.now(timezone.utc)
    bud = client.post(
        "/api/v1/finance/budgets",
        json={
            "category": "Food",
            "monthly_limit_minor": 500000,
            "alert_threshold_pct": 80,
            "month": now.month,
            "year": now.year,
        },
        headers=headers,
    )
    assert bud.status_code == 201
    assert bud.json()["spent_minor"] == 450000
    assert bud.json()["status"] == "warning"

    summary = client.get("/api/v1/finance/summary", headers=headers)
    assert summary.status_code == 200
    s = summary.json()
    assert s["total_income_minor"] == 6000000
    assert s["total_expense_minor"] == 450000
    assert s["net_balance_minor"] == 5550000
    assert s["active_budgets_count"] == 1
    assert s["budgets_at_risk_count"] == 1

