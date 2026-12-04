"""Tests for Module 2 (Financial Management) and Module 3 (Expense Tracking)."""

from datetime import datetime, timezone

from fastapi.testclient import TestClient


def _auth(client: TestClient, email: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Finance User", "email": email, "password": "Password123"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_income_expense_budget_summary_and_report_flow(client: TestClient) -> None:
    headers = _auth(client, "finflow@example.com")
    now = datetime.now(timezone.utc)

    # Custom category creation.
    cat_res = client.post(
        "/api/v1/expenses/categories",
        json={"name": "Internet & WiFi", "color_hex": "#0ea5e9"},
        headers=headers,
    )
    assert cat_res.status_code == 201
    cat_id = cat_res.json()["id"]

    cats = client.get("/api/v1/expenses/categories", headers=headers).json()
    assert any(c["name"] == "Food" and c["is_system"] for c in cats)
    assert any(c["name"] == "Internet & WiFi" and not c["is_system"] for c in cats)

    # Record income: 50,000 INR (5,000,000 paise).
    inc = client.post(
        "/api/v1/finance/income",
        json={"title": "Monthly Salary", "income_source": "salary", "amount_minor": 5000000},
        headers=headers,
    )
    assert inc.status_code == 201

    # Set Food budget: 1,000 INR (100,000 paise) with 80% alert threshold.
    b_res = client.post(
        "/api/v1/finance/budgets",
        json={
            "category": "Food",
            "monthly_limit_minor": 100000,
            "alert_threshold_pct": 80,
            "month": now.month,
            "year": now.year,
        },
        headers=headers,
    )
    assert b_res.status_code == 201
    assert b_res.json()["status"] == "ok"

    # Add Food expense: 850 INR (85,000 paise) -> crosses 80% threshold!
    exp1 = client.post(
        "/api/v1/expenses",
        json={
            "amount_minor": 85000,
            "category_name": "Food",
            "merchant_name": "Fresh Mart",
            "description": "Weekly groceries",
            "payment_method": "sandbox_upi",
        },
        headers=headers,
    )
    assert exp1.status_code == 201
    exp1_id = exp1.json()["id"]

    # Add custom category expense: 500 INR (50,000 paise).
    exp2 = client.post(
        "/api/v1/expenses",
        json={
            "amount_minor": 50000,
            "category_name": "Internet & WiFi",
            "category_id": cat_id,
            "description": "Fiber bill",
            "payment_method": "bank_transfer",
        },
        headers=headers,
    )
    assert exp2.status_code == 201
    exp2_id = exp2.json()["id"]

    # Edit exp2 to 600 INR (60,000 paise).
    upd = client.put(
        f"/api/v1/expenses/{exp2_id}",
        json={
            "amount_minor": 60000,
            "category_name": "Internet & WiFi",
            "category_id": cat_id,
            "description": "Fiber bill updated",
            "payment_method": "bank_transfer",
        },
        headers=headers,
    )
    assert upd.status_code == 200
    assert upd.json()["amount_minor"] == 60000

    # Check summary: 5,000,000 income - (85,000 + 60,000) = 4,855,000.
    summary = client.get("/api/v1/finance/summary", headers=headers).json()
    assert summary["total_income_minor"] == 5000000
    assert summary["total_expense_minor"] == 145000
    assert summary["net_balance_minor"] == 4855000
    assert summary["budgets_at_risk_count"] == 1

    # Check budget status warning.
    budgets = client.get("/api/v1/finance/budgets", headers=headers).json()
    assert len(budgets) == 1
    assert budgets[0]["spent_minor"] == 85000
    assert budgets[0]["status"] == "warning"

    # Check expense analytics and financial report.
    analytics = client.get("/api/v1/expenses/analytics", headers=headers).json()
    assert analytics["total_minor"] == 145000
    assert analytics["expense_count"] == 2
    assert len(analytics["monthly_series"]) >= 1

    report = client.get("/api/v1/finance/reports", headers=headers).json()
    assert report["income_by_source"]["salary"] == 5000000
    assert report["expense_by_category"]["Food"] == 85000

    # Delete exp1 and verify balance updates.
    del_res = client.delete(f"/api/v1/expenses/{exp1_id}", headers=headers)
    assert del_res.status_code == 204
    summary_after = client.get("/api/v1/finance/summary", headers=headers).json()
    assert summary_after["total_expense_minor"] == 60000
    assert summary_after["net_balance_minor"] == 4940000


def test_expense_and_income_cross_user_isolation(client: TestClient) -> None:
    user_a = _auth(client, "fina@example.com")
    user_b = _auth(client, "finb@example.com")

    exp_id = client.post(
        "/api/v1/expenses",
        json={"amount_minor": 12000, "category_name": "Transport", "description": "Bus pass"},
        headers=user_a,
    ).json()["id"]

    assert client.get(f"/api/v1/expenses/{exp_id}", headers=user_b).status_code == 403
    assert client.delete(f"/api/v1/expenses/{exp_id}", headers=user_b).status_code == 403
    assert client.get("/api/v1/finance/summary", headers=user_b).json()["total_expense_minor"] == 0

