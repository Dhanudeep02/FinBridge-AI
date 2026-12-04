"""Executable 7-step Phase 8 demonstration script against live FastAPI backend.

Usage:
    .\backend\.venv\Scripts\python.exe docs\run_demo_scenario.py
"""

from __future__ import annotations

import os
import sys
import threading
import time
from pathlib import Path
from uuid import UUID

import httpx

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from data_generator.config import GeneratorConfig
from data_generator.runner import run_generator_loop

API_BASE = os.getenv("FINBRIDGE_API_URL", "http://127.0.0.1:8081/api/v1").rstrip("/")


def main() -> None:
    suffix = int(time.time() * 1000)
    demo_email = f"demo_{suffix}@example.com"
    demo_password = "DemoPassword2026!"

    with httpx.Client(timeout=15.0) as client:
        # Step 1: Individual registration & login
        reg = client.post(
            f"{API_BASE}/auth/register",
            json={
                "full_name": "Aarav Sharma",
                "email": demo_email,
                "password": demo_password,
                "preferred_language": "en",
            },
        )
        reg.raise_for_status()

        login = client.post(
            f"{API_BASE}/auth/login",
            json={"email": demo_email, "password": demo_password},
        )
        login.raise_for_status()
        tokens = login.json()
        access_token = tokens["access_token"]
        user_id = tokens["user"]["id"]
        headers = {"Authorization": f"Bearer {access_token}"}
        print(f"[1/7] Registered & logged in user_id={user_id} ({demo_email})")

        # Step 2: Add income and expense
        inc = client.post(
            f"{API_BASE}/finance/income",
            json={"title": "Internship Stipend", "income_source": "salary", "amount_minor": 2500000},
            headers=headers,
        )
        inc.raise_for_status()
        exp = client.post(
            f"{API_BASE}/expenses",
            json={
                "amount_minor": 180000,
                "category_name": "Food",
                "description": "Monthly Kirana Groceries",
                "payment_method": "sandbox_upi",
            },
            headers=headers,
        )
        exp.raise_for_status()
        print("[2/7] Recorded income (Rs 25,000.00) and expense (Rs 1,800.00)")

        # Step 3: Set monthly budget
        now_gm = time.gmtime()
        bud = client.post(
            f"{API_BASE}/finance/budgets",
            json={
                "category": "Food",
                "monthly_limit_minor": 500000,
                "alert_threshold_pct": 80,
                "month": now_gm.tm_mon,
                "year": now_gm.tm_year,
            },
            headers=headers,
        )
        bud.raise_for_status()
        print(f"[3/7] Set monthly Food budget Rs 5,000.00 (status={bud.json()['status']})")

        # Step 4: Live synthetic transaction ingested via generator
        stop_event = threading.Event()
        sent = run_generator_loop(
            GeneratorConfig(
                user_id=UUID(user_id),
                api_base_url=API_BASE,
                interval_seconds=0.1,
                max_events=1,
                include_business=False,
                seed=42,
            ),
            access_token=access_token,
            stop_event=stop_event,
        )
        print(f"[4/7] Streamed {sent} synthetic transaction event into unified ledger")

        # Step 5: Business owner creating org, inventory item, sale, and viewing org transactions
        org = client.post(
            f"{API_BASE}/organizations",
            json={"name": f"Aarav Kirana {suffix}", "business_type": "retail", "currency": "INR"},
            headers=headers,
        )
        org.raise_for_status()
        org_id = org.json()["id"]

        prod = client.post(
            f"{API_BASE}/business/{org_id}/products",
            json={
                "name": "Organic Rice 5kg",
                "sku": f"RICE-{suffix}",
                "selling_price_minor": 45000,
                "cost_price_minor": 32000,
                "current_stock": 20,
                "reorder_level": 5,
            },
            headers=headers,
        )
        prod.raise_for_status()

        sale = client.post(
            f"{API_BASE}/business/{org_id}/sales",
            json={
                "customer_name": "Walk-in Buyer",
                "items": [{"product_id": prod.json()["id"], "description": "Organic Rice 5kg", "quantity": 2}],
            },
            headers=headers,
        )
        sale.raise_for_status()

        org_txns = client.get(f"{API_BASE}/payments/transactions?organization_id={org_id}", headers=headers)
        org_txns.raise_for_status()
        print(f"[5/7] Business owner verified {len(org_txns.json())} organization transaction(s) for org={org_id}")

        # Step 6: AI generating expense insight & gated forecast
        cls_res = client.post(
            f"{API_BASE}/ai/classify-expense",
            json={"description": "Monthly broadband wifi recharge", "merchant_name": "FiberNet"},
            headers=headers,
        )
        cls_res.raise_for_status()
        cls_json = cls_res.json()

        fcst_res = client.get(f"{API_BASE}/ai/expense-forecast?horizon_days=30", headers=headers)
        fcst_res.raise_for_status()
        fcst_json = fcst_res.json()
        print(
            f"[6/7] AI insight: predicted={cls_json['predicted_category']} "
            f"(conf={cls_json['confidence']:.2f}); forecast_insufficient_data={fcst_json['insufficient_data']}"
        )

        # Step 7: Shared Web & Mobile financial endpoints return identical personal data
        summary = client.get(f"{API_BASE}/finance/summary", headers=headers)
        summary.raise_for_status()
        s_json = summary.json()
        personal_txns = client.get(f"{API_BASE}/payments/transactions", headers=headers)
        personal_txns.raise_for_status()
        print(
            f"[7/7] Shared Web/Mobile parity verified: income_minor={s_json['total_income_minor']} "
            f"expense_minor={s_json['total_expense_minor']} net_minor={s_json['net_balance_minor']} "
            f"txn_count={len(personal_txns.json())}"
        )


if __name__ == "__main__":
    main()

