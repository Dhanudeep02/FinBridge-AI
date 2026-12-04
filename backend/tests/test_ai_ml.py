"""Tests for Phase 5: AI/ML preprocessing, evaluation, inference, and RBAC."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

from ai_engine.models.train_and_evaluate import train_and_evaluate_all
from ai_engine.preprocessing.pipeline import (
    build_daily_series,
    build_lag_features,
    clean_expense_text,
)


def _auth(client: TestClient, email: str) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"full_name": "ML Tester", "email": email, "password": "Password123"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_preprocessing_handles_missing_values_and_causal_lags() -> None:
    assert clean_expense_text(None, None) == ""
    assert clean_expense_text("  Weekly Groceries!! ", float("nan")) == "weekly groceries"

    daily = build_daily_series(
        [
            {"dt": "2026-11-01T10:00:00Z", "amount_minor": 10000},
            {"dt": "2026-11-05T10:00:00Z", "amount_minor": 20000},
            {"dt": "2026-11-12T10:00:00Z", "amount_minor": 15000},
        ],
        date_field="dt",
    )
    assert len(daily) == 12
    assert int(daily.iloc[1]["amount_minor"]) == 0  # Missing days filled cleanly with 0

    lagged = build_lag_features(daily)
    assert len(lagged) == 5  # Drops first 7 rows needing lag_7 without future leakage


def test_offline_training_and_evaluation_metrics(tmp_path: Path) -> None:
    report = train_and_evaluate_all(output_dir=tmp_path)
    cls = report["models"]["expense_classifier"]
    anom = report["models"]["spending_anomaly_detector"]
    fcst = report["models"]["expense_forecaster"]

    assert cls["macro_f1"] >= 0.85
    assert anom["recall"] >= 0.5
    assert fcst["mae_minor"] > 0
    assert (tmp_path / "model_registry.json").exists()


def test_classify_expense_and_user_correction_feedback(client: TestClient) -> None:
    headers = _auth(client, "mlcls@example.com")

    pred = client.post(
        "/api/v1/ai/classify-expense",
        json={"description": "Monthly electricity power bill", "merchant_name": "State Power"},
        headers=headers,
    )
    assert pred.status_code == 200
    body = pred.json()
    assert body["predicted_category"] == "Utilities"
    assert body["confidence"] > 0.3
    assert "Utilities" in body["explanation"]
    assert "not guaranteed" in body["disclaimer"].lower()

    # Empty description handled gracefully.
    empty_pred = client.post(
        "/api/v1/ai/classify-expense",
        json={"description": ""},
        headers=headers,
    )
    assert empty_pred.status_code == 200
    assert empty_pred.json()["predicted_category"] == "Other"

    # User creates an expense and corrects its category via feedback endpoint.
    exp = client.post(
        "/api/v1/expenses",
        json={"amount_minor": 45000, "category_name": "Other", "description": "Electricity meter"},
        headers=headers,
    ).json()

    fb = client.post(
        f"/api/v1/ai/expenses/{exp['id']}/feedback",
        json={"corrected_category": "Utilities"},
        headers=headers,
    )
    assert fb.status_code == 200
    assert fb.json()["category_name"] == "Utilities"
    assert fb.json()["user_corrected"] is True
    assert fb.json()["classification_source"] == "user"


def test_anomaly_detection_and_forecasting_insufficient_and_sufficient_data(
    client: TestClient,
) -> None:
    headers = _auth(client, "mlts@example.com")

    # Insufficient data checks on fresh account.
    anom_empty = client.get("/api/v1/ai/anomaly-alerts", headers=headers).json()
    assert anom_empty["insufficient_data"] is True
    assert anom_empty["alerts"] == []

    fcst_empty = client.get("/api/v1/ai/expense-forecast", headers=headers).json()
    assert fcst_empty["insufficient_data"] is True
    assert fcst_empty["predicted_total_minor"] is None

    cf_empty = client.get("/api/v1/ai/cashflow-forecast", headers=headers).json()
    assert cf_empty["insufficient_data"] is True
    assert cf_empty["projected_net_minor"] is None

    # Populate 18 days of synthetic-style history + 1 high outlier.
    base = datetime.now(timezone.utc) - timedelta(days=18)
    client.post(
        "/api/v1/finance/income",
        json={
            "title": "Salary",
            "income_source": "salary",
            "amount_minor": 5000000,
            "received_at": base.isoformat(),
        },
        headers=headers,
    )

    for day in range(18):
        dt = base + timedelta(days=day)
        amt = 480000 if day == 15 else 25000 + (day % 3) * 2000
        client.post(
            "/api/v1/expenses",
            json={
                "amount_minor": amt,
                "category_name": "Food",
                "description": f"Day {day} groceries",
                "incurred_at": dt.isoformat(),
            },
            headers=headers,
        )

    anom = client.get("/api/v1/ai/anomaly-alerts", headers=headers).json()
    assert anom["insufficient_data"] is False
    assert anom["method_used"] == "isolation_forest"
    assert len(anom["alerts"]) >= 1
    assert anom["alerts"][0]["review_status"] == "review_recommended"
    assert "fraud" not in anom["alerts"][0]["reason"].lower()

    fcst = client.get("/api/v1/ai/expense-forecast?horizon_days=30", headers=headers).json()
    assert fcst["insufficient_data"] is False
    assert fcst["predicted_total_minor"] > 0
    assert fcst["lower_bound_minor"] <= fcst["predicted_total_minor"] <= fcst["upper_bound_minor"]

    cf = client.get("/api/v1/ai/cashflow-forecast?horizon_days=30", headers=headers).json()
    assert cf["insufficient_data"] is False
    assert cf["projected_income_minor"] > 0
    assert cf["projected_expense_minor"] > 0


def test_business_insights_and_org_isolation(client: TestClient) -> None:
    owner_h = _auth(client, "mlbiz@example.com")
    outsider_h = _auth(client, "mlout@example.com")

    org_id = client.post(
        "/api/v1/organizations",
        json={"name": "Insights Store", "business_type": "retail"},
        headers=owner_h,
    ).json()["id"]

    # Empty org returns insufficient_data=True.
    empty_ins = client.get(f"/api/v1/ai/business-insights/{org_id}", headers=owner_h).json()
    assert empty_ins["insufficient_data"] is True

    # Outsider blocked with 403.
    assert client.get(f"/api/v1/ai/business-insights/{org_id}", headers=outsider_h).status_code == 403

    prod = client.post(
        f"/api/v1/business/{org_id}/products",
        json={
            "name": "Dal 2kg",
            "sku": "DAL-2KG",
            "selling_price_minor": 25000,
            "cost_price_minor": 18000,
            "current_stock": 8,
            "reorder_level": 5,
        },
        headers=owner_h,
    ).json()

    client.post(
        f"/api/v1/business/{org_id}/sales",
        json={
            "customer_name": "Customer 1",
            "items": [{"product_id": prod["id"], "description": "Dal 2kg", "quantity": 4}],
        },
        headers=owner_h,
    )

    ins = client.get(f"/api/v1/ai/business-insights/{org_id}", headers=owner_h).json()
    assert ins["insufficient_data"] is False
    assert ins["total_revenue_minor"] == 100000
    assert ins["cogs_minor"] == 72000
    assert ins["gross_profit_minor"] == 28000
    assert ins["gross_margin_pct"] == 28.0
    assert ins["cost_data_missing"] is False
    assert len(ins["inventory_recommendations"]) == 1

    # Product with missing/zero cost_price_minor must NOT report misleading 100% gross margin.
    zero_cost_org = client.post(
        "/api/v1/organizations",
        json={"name": "Zero Cost Store", "business_type": "retail"},
        headers=owner_h,
    ).json()["id"]
    zero_prod = client.post(
        f"/api/v1/business/{zero_cost_org}/products",
        json={
            "name": "Loose Grains",
            "sku": "GRAIN-1",
            "selling_price_minor": 10000,
            "cost_price_minor": 0,
            "current_stock": 20,
            "reorder_level": 5,
        },
        headers=owner_h,
    ).json()
    client.post(
        f"/api/v1/business/{zero_cost_org}/sales",
        json={
            "customer_name": "Walk-in",
            "items": [{"product_id": zero_prod["id"], "description": "Loose Grains", "quantity": 2}],
        },
        headers=owner_h,
    )
    zero_ins = client.get(f"/api/v1/ai/business-insights/{zero_cost_org}", headers=owner_h).json()
    assert zero_ins["total_revenue_minor"] == 20000
    assert zero_ins["cost_data_missing"] is True
    assert zero_ins["gross_margin_pct"] is None
    assert zero_ins["gross_profit_minor"] is None


def test_spending_insights_budget_recommendations_and_isolation(client: TestClient) -> None:
    user_h = _auth(client, "spendqa@example.com")
    other_h = _auth(client, "spendother@example.com")

    # Cold start returns insufficient_data=True cleanly.
    empty = client.get("/api/v1/ai/spending-insights", headers=user_h)
    assert empty.status_code == 200
    assert empty.json()["insufficient_data"] is True

    now_dt = datetime.now(timezone.utc)
    client.post(
        "/api/v1/finance/budgets",
        json={
            "category": "Food",
            "monthly_limit_minor": 50000,
            "alert_threshold_pct": 80,
            "month": now_dt.month,
            "year": now_dt.year,
        },
        headers=user_h,
    )
    client.post(
        "/api/v1/expenses",
        json={"amount_minor": 65000, "category_name": "Food", "description": "Groceries"},
        headers=user_h,
    )
    client.post(
        "/api/v1/expenses",
        json={"amount_minor": 12000, "category_name": "Transport", "description": "Bus pass"},
        headers=user_h,
    )

    resp = client.get("/api/v1/ai/spending-insights", headers=user_h)
    assert resp.status_code == 200
    body = resp.json()
    assert body["insufficient_data"] is False
    assert body["model_version"] == "1.0.0"
    assert "generated_at" in body
    assert any(r["category"] == "Food" and r["recommendation_type"] == "over_budget" for r in body["recommendations"])
    assert any(
        r["category"] == "Transport"
        and r["recommendation_type"] == "suggested_budget"
        and isinstance(r["suggested_limit_minor"], int)
        for r in body["recommendations"]
    )

    # Cross-org outsider blocked.
    org_id = client.post(
        "/api/v1/organizations",
        json={"name": "Private Shop", "business_type": "retail"},
        headers=user_h,
    ).json()["id"]
    assert client.get(f"/api/v1/ai/spending-insights?organization_id={org_id}", headers=other_h).status_code == 403


