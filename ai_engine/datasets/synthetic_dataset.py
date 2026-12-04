"""Deterministic synthetic dataset builders for training and non-leaky evaluation."""

from datetime import datetime, timedelta, timezone
import random

import numpy as np
import pandas as pd

SYNTHETIC_EXPENSE_CORPUS: dict[str, list[tuple[str, str, int, int]]] = {
    "Food": [
        ("Fresh Mart", "weekly groceries vegetables fruits milk", 25000, 180000),
        ("Annapurna Mess", "lunch tiffin meals dosa", 6000, 35000),
        ("Spice Bazaar", "rice dal cooking oil masala", 30000, 220000),
        ("Daily Bakery", "bread eggs snacks tea coffee", 5000, 45000),
        ("Local Kirana", "kirana ration snacks biscuits", 10000, 95000),
    ],
    "Transport": [
        ("City Metro", "metro rail smart card recharge commute", 5000, 40000),
        ("Auto Stand", "auto rickshaw cab ride station", 4000, 35000),
        ("HP Fuel Pump", "petrol fuel bike refill", 15000, 120000),
        ("State RTC", "bus ticket pass intercity travel", 10000, 80000),
    ],
    "Utilities": [
        ("State Power", "electricity power bill meter payment", 45000, 350000),
        ("FiberNet", "broadband wifi internet monthly recharge", 49900, 120000),
        ("Municipal Water", "water bill gas cylinder refill", 35000, 110000),
        ("Mobile Prepaid", "mobile phone recharge data plan", 19900, 69900),
    ],
    "Healthcare": [
        ("City Pharmacy", "medicines tablets syrup pharmacy", 10000, 150000),
        ("Care Clinic", "doctor consultation health checkup lab test", 30000, 250000),
        ("Apollo Meds", "prescription vitamins medical store", 15000, 140000),
    ],
    "Education": [
        ("Campus Bookshop", "textbooks notebook stationery pen exam fee", 15000, 180000),
        ("Skill Academy", "tuition course lab manual workshop fee", 50000, 400000),
        ("Print Center", "photocopy project binding notes", 5000, 45000),
    ],
    "Shopping": [
        ("Value Mart", "clothes shirt shoes household items", 40000, 350000),
        ("Home Needs", "kitchenware utensils storage plastic", 20000, 160000),
        ("Electronics Hub", "charger earphones usb cable accessories", 25000, 220000),
    ],
    "Rent": [
        ("House Owner", "monthly house rent room flat maintenance", 450000, 1800000),
        ("Hostel Warden", "hostel room rent mess accommodation", 350000, 950000),
    ],
    "Business Supplies": [
        ("Wholesale Depot", "wholesale inventory stock cartons packaging", 120000, 900000),
        ("Paper & Print", "thermal billing paper printer ink receipt roll", 30000, 180000),
        ("Supplier Hub", "raw material bulk supplies shop restock", 150000, 850000),
    ],
}


def build_synthetic_expense_classification_df(
    samples_per_category: int = 45,
    seed: int = 42,
) -> pd.DataFrame:
    """Create a balanced synthetic dataset for expense text classification."""
    rng = random.Random(seed)
    rows: list[dict[str, object]] = []
    modifiers = ["", "paid via upi", "cash counter", "monthly", "today", "receipt"]

    for category, templates in SYNTHETIC_EXPENSE_CORPUS.items():
        for i in range(samples_per_category):
            merchant, desc, low, high = templates[i % len(templates)]
            words = desc.split()
            rng.shuffle(words)
            chosen_words = " ".join(words[: max(2, rng.randint(2, len(words)))])
            mod = rng.choice(modifiers)
            # Include occasional missing merchant_name to test missing-data resilience.
            merchant_val = None if i % 9 == 0 else merchant
            rows.append(
                {
                    "merchant_name": merchant_val,
                    "description": f"{chosen_words} {mod}".strip(),
                    "amount_minor": rng.randint(low // 100, high // 100) * 100,
                    "category": category,
                    "is_synthetic": True,
                }
            )
    return pd.DataFrame(rows)


def build_synthetic_timeseries_df(days: int = 120, seed: int = 42) -> pd.DataFrame:
    """Generate 120 days of synthetic daily income, expenses, and labeled anomalies."""
    np_rng = np.random.default_rng(seed)
    start = datetime(2026, 8, 1, tzinfo=timezone.utc)
    rows: list[dict[str, object]] = []

    for d in range(days):
        day_dt = start + timedelta(days=d)
        weekday = day_dt.weekday()
        # Higher weekend spend pattern + mild upward drift
        base_expense = 45000 + (18000 if weekday >= 5 else 0) + int(np_rng.normal(0, 7000))
        expense_minor = max(10000, base_expense)

        is_anomaly = False
        if d in {18, 47, 79, 105}:
            expense_minor = int(expense_minor * 5.2)
            is_anomaly = True

        # Monthly salary spike on day 1 of month + occasional freelance inflow
        income_minor = 0
        if day_dt.day == 1:
            income_minor += 4500000
        if d % 11 == 4:
            income_minor += int(np_rng.integers(2500, 8000) * 100)

        rows.append(
            {
                "date": day_dt.date(),
                "day_of_week": weekday,
                "day_of_month": day_dt.day,
                "expense_minor": expense_minor,
                "income_minor": income_minor,
                "is_anomaly": is_anomaly,
                "is_synthetic": True,
            }
        )

    return pd.DataFrame(rows)

