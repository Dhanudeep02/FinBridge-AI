"""Realistic synthetic financial event generator producing EventEnvelope v1 payloads."""

from datetime import datetime, timezone
import random
from typing import Any
from uuid import uuid4

from data_generator.config import GeneratorConfig

PERSONAL_EXPENSE_TEMPLATES: tuple[tuple[str, str, int, int, str], ...] = (
    ("Food", "Fresh Mart Groceries", 15000, 120000, "demo_upi"),
    ("Transport", "Metro & Auto Commute", 4000, 35000, "demo_upi"),
    ("Utilities", "Electricity & Water Bill", 45000, 220000, "demo_netbanking"),
    ("Healthcare", "City Pharmacy", 12000, 95000, "demo_card"),
    ("Shopping", "Local General Store", 20000, 180000, "demo_upi"),
    ("Education", "Course Books & Notes", 25000, 150000, "demo_card"),
)

PERSONAL_INCOME_TEMPLATES: tuple[tuple[str, str, int, int], ...] = (
    ("salary", "Monthly Salary Credit", 2500000, 6500000),
    ("freelance", "Freelance Project Payout", 350000, 1800000),
    ("allowance", "Household Allowance", 100000, 500000),
)

BUSINESS_EVENT_TEMPLATES: tuple[tuple[str, str, str, int, int], ...] = (
    ("sale.created", "business_sale", "Counter Retail Sale", 25000, 350000),
    ("expense.created", "Business Supplies", "Wholesale Stock Restock", 80000, 600000),
    ("expense.created", "Utilities", "Shop Electricity & Internet", 50000, 250000),
)


class SyntheticEventGenerator:
    """Generates normalized synthetic transaction events for personal and business flows."""

    def __init__(self, config: GeneratorConfig) -> None:
        self.config = config
        self._rng = random.Random(config.seed)
        self._counter = 0

    def next_event(self) -> dict[str, Any]:
        """Generate a single valid EventEnvelope v1 dictionary."""
        self._counter += 1
        candidates: list[str] = []
        if self.config.include_expenses:
            candidates.append("personal_expense")
        if self.config.include_income:
            candidates.append("personal_income")
        if self.config.organization_id is not None and self.config.include_business:
            candidates.append("business")

        if not candidates:
            candidates.append("personal_expense")

        mode = self._rng.choice(candidates)
        now_iso = datetime.now(timezone.utc).isoformat()
        event_id = f"syn_{uuid4().hex[:16]}"

        if mode == "personal_income":
            category, description, low, high = self._rng.choice(PERSONAL_INCOME_TEMPLATES)
            return {
                "event_id": event_id,
                "event_type": "income.created",
                "source": "synthetic",
                "schema_version": 1,
                "user_id": str(self.config.user_id),
                "organization_id": None,
                "amount_minor": self._rng.randint(low // 100, high // 100) * 100,
                "currency": "INR",
                "category": category,
                "occurred_at": now_iso,
                "metadata": {
                    "title": description,
                    "payment_method": "demo_bank_transfer",
                    "status": "success",
                    "sequence": self._counter,
                },
            }

        if mode == "business" and self.config.organization_id is not None:
            event_type, category, description, low, high = self._rng.choice(
                BUSINESS_EVENT_TEMPLATES
            )
            return {
                "event_id": event_id,
                "event_type": event_type,
                "source": "synthetic",
                "schema_version": 1,
                "user_id": str(self.config.user_id),
                "organization_id": str(self.config.organization_id),
                "amount_minor": self._rng.randint(low // 100, high // 100) * 100,
                "currency": "INR",
                "category": category,
                "occurred_at": now_iso,
                "metadata": {
                    "description": description,
                    "payment_method": "demo_upi",
                    "status": "success",
                    "sequence": self._counter,
                },
            }

        category, merchant, low, high, method = self._rng.choice(PERSONAL_EXPENSE_TEMPLATES)
        return {
            "event_id": event_id,
            "event_type": "expense.created",
            "source": "synthetic",
            "schema_version": 1,
            "user_id": str(self.config.user_id),
            "organization_id": None,
            "amount_minor": self._rng.randint(low // 100, high // 100) * 100,
            "currency": "INR",
            "category": category,
            "occurred_at": now_iso,
            "metadata": {
                "merchant_name": merchant,
                "description": f"[SYNTHETIC] {merchant}",
                "payment_method": method,
                "status": "success",
                "sequence": self._counter,
            },
        }

