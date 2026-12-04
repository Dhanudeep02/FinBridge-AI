"""Tests for Module 4 (Business Automation) and Notifications."""

from datetime import date, timedelta

from fastapi.testclient import TestClient


def _register_and_org(client: TestClient, email: str) -> tuple[dict[str, str], str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Biz Owner", "email": email, "password": "Password123"},
    ).json()
    headers = {"Authorization": f"Bearer {reg['access_token']}"}
    org_id = client.post(
        "/api/v1/organizations",
        json={"name": "Smart Kirana", "business_type": "retail", "currency": "INR"},
        headers=headers,
    ).json()["id"]
    return headers, org_id


def test_business_inventory_sale_invoice_low_stock_and_reports(client: TestClient) -> None:
    headers, org_id = _register_and_org(client, "biz1@example.com")

    # Add product: stock=10, reorder_level=5, selling=20,000 paise (200 INR), cost=12,000 paise.
    prod = client.post(
        f"/api/v1/business/{org_id}/products",
        json={
            "name": "Organic Rice 5kg",
            "sku": "RICE-5KG",
            "selling_price_minor": 20000,
            "cost_price_minor": 12000,
            "current_stock": 10,
            "reorder_level": 5,
        },
        headers=headers,
    )
    assert prod.status_code == 201
    prod_id = prod.json()["id"]
    assert prod.json()["is_low_stock"] is False

    # Prevent selling more than available stock.
    oversell = client.post(
        f"/api/v1/business/{org_id}/sales",
        json={
            "customer_name": "Ramesh",
            "items": [{"product_id": prod_id, "description": "Organic Rice 5kg", "quantity": 15}],
        },
        headers=headers,
    )
    assert oversell.status_code == 400

    # Sell 6 units -> remaining stock = 4 (<= reorder_level 5) -> triggers low_stock notification!
    sale = client.post(
        f"/api/v1/business/{org_id}/sales",
        json={
            "customer_name": "Ramesh",
            "create_invoice": True,
            "mark_paid": True,
            "items": [{"product_id": prod_id, "description": "Organic Rice 5kg", "quantity": 6}],
        },
        headers=headers,
    )
    assert sale.status_code == 201
    assert sale.json()["total_minor"] == 120000
    assert sale.json()["invoice_id"] is not None

    # Verify inventory updated & low_stock flag set.
    products = client.get(f"/api/v1/business/{org_id}/products", headers=headers).json()
    assert products[0]["current_stock"] == 4
    assert products[0]["is_low_stock"] is True

    # Verify low_stock notification generated and markable as read.
    notifs = client.get(f"/api/v1/notifications?organization_id={org_id}", headers=headers).json()
    assert any(n["notification_type"] == "low_stock" and not n["is_read"] for n in notifs)
    mark_res = client.patch(f"/api/v1/notifications/{notifs[0]['id']}/read", headers=headers)
    assert mark_res.status_code == 200
    assert mark_res.json()["is_read"] is True

    # Verify recurring expense reminder due soon + check-due trigger.
    rem = client.post(
        "/api/v1/business/reminders",
        json={
            "title": "Shop Electricity Bill",
            "category_name": "Utilities",
            "amount_minor": 150000,
            "frequency": "monthly",
            "next_due_date": (date.today() + timedelta(days=2)).isoformat(),
            "organization_id": org_id,
        },
        headers=headers,
    )
    assert rem.status_code == 201
    assert rem.json()["is_due_soon"] is True

    due_check = client.post(
        f"/api/v1/business/reminders/check-due?organization_id={org_id}",
        headers=headers,
    )
    assert due_check.status_code == 200
    assert len(due_check.json()) == 1

    # Verify business dashboard and report.
    dash = client.get(f"/api/v1/business/{org_id}/dashboard", headers=headers).json()
    assert dash["total_revenue_minor"] == 120000
    assert len(dash["low_stock_products"]) == 1
    assert dash["due_reminders_count"] == 1

    rep = client.get(f"/api/v1/business/{org_id}/reports", headers=headers).json()
    assert rep["total_sales_revenue_minor"] == 120000
    assert rep["estimated_cogs_minor"] == 72000
    assert rep["gross_profit_minor"] == 48000


def test_business_isolation_and_staff_report_restriction(client: TestClient) -> None:
    owner_headers, org_id = _register_and_org(client, "bizowner2@example.com")
    outsider_reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Outsider", "email": "outsider2@example.com", "password": "Password123"},
    ).json()
    outsider_headers = {"Authorization": f"Bearer {outsider_reg['access_token']}"}

    staff_reg = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Staff", "email": "staff2@example.com", "password": "Password123"},
    ).json()
    staff_headers = {"Authorization": f"Bearer {staff_reg['access_token']}"}

    inv_token = client.post(
        f"/api/v1/organizations/{org_id}/invitations",
        json={"email": "staff2@example.com", "role": "staff"},
        headers=owner_headers,
    ).json()["invite_token"]
    client.post(
        "/api/v1/organizations/invitations/accept",
        json={"invite_token": inv_token},
        headers=staff_headers,
    )

    assert client.get(f"/api/v1/business/{org_id}/dashboard", headers=outsider_headers).status_code == 403
    assert client.get(f"/api/v1/business/{org_id}/dashboard", headers=staff_headers).status_code == 200
    # Staff cannot access owner/manager P&L reports or add products.
    assert client.get(f"/api/v1/business/{org_id}/reports", headers=staff_headers).status_code == 403
    assert (
        client.post(
            f"/api/v1/business/{org_id}/products",
            json={"name": "Oil", "sku": "OIL-1", "selling_price_minor": 10000},
            headers=staff_headers,
        ).status_code
        == 403
    )

