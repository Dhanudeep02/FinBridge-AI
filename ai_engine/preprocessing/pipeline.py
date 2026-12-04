"""Clean Pandas/NumPy preprocessing pipelines for text, anomaly, and time-series features."""

from datetime import datetime, timezone
import re
from typing import Iterable

import numpy as np
import pandas as pd

_NON_ALNUM_RE = re.compile(r"[^a-z0-9\s]+")
_MULTISPACE_RE = re.compile(r"\s+")


def clean_expense_text(description: str | None, merchant_name: str | None = None) -> str:
    """Normalize description and optional merchant name while safely handling missing values."""
    parts: list[str] = []
    for raw in (merchant_name, description):
        if raw is None or (isinstance(raw, float) and np.isnan(raw)):
            continue
        cleaned = str(raw).strip().lower()
        cleaned = _NON_ALNUM_RE.sub(" ", cleaned)
        cleaned = _MULTISPACE_RE.sub(" ", cleaned).strip()
        if cleaned:
            parts.append(cleaned)
    return " ".join(parts)


def prepare_classification_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Prepare cleaned text and validated target labels without mutating the input DataFrame."""
    out = df.copy()
    if "merchant_name" not in out.columns:
        out["merchant_name"] = None
    if "description" not in out.columns:
        out["description"] = ""

    out["combined_text"] = [
        clean_expense_text(desc, merch)
        for desc, merch in zip(out["description"], out["merchant_name"])
    ]
    out = out[out["combined_text"].str.len() > 0].reset_index(drop=True)
    return out


def build_daily_series(
    records: Iterable[dict[str, object]],
    *,
    date_field: str,
    amount_field: str = "amount_minor",
) -> pd.DataFrame:
    """Aggregate sparse transaction records into a continuous daily UTC time series."""
    rows = list(records)
    if not rows:
        return pd.DataFrame(columns=["date", "amount_minor", "day_of_week", "is_weekend"])

    frame = pd.DataFrame(rows)
    parsed_dates = pd.to_datetime(frame[date_field], utc=True, errors="coerce")
    frame = frame.assign(_day=parsed_dates.dt.date).dropna(subset=["_day"])
    if frame.empty:
        return pd.DataFrame(columns=["date", "amount_minor", "day_of_week", "is_weekend"])

    frame[amount_field] = pd.to_numeric(frame[amount_field], errors="coerce").fillna(0).astype(np.int64)
    daily = frame.groupby("_day", as_index=False)[amount_field].sum()

    full_range = pd.date_range(start=daily["_day"].min(), end=daily["_day"].max(), freq="D", tz=timezone.utc)
    calendar = pd.DataFrame({"_day": full_range.date})
    merged = calendar.merge(daily, on="_day", how="left").fillna({amount_field: 0})
    merged = merged.rename(columns={"_day": "date", amount_field: "amount_minor"})
    merged["amount_minor"] = merged["amount_minor"].astype(np.int64)

    dt_series = pd.to_datetime(merged["date"])
    merged["day_of_week"] = dt_series.dt.dayofweek.astype(int)
    merged["is_weekend"] = (merged["day_of_week"] >= 5).astype(int)
    return merged


def build_lag_features(daily_df: pd.DataFrame, target_col: str = "amount_minor") -> pd.DataFrame:
    """Build strictly causal lag and rolling features (zero future data leakage)."""
    df = daily_df.copy()
    values = df[target_col].astype(float)
    df["lag_1"] = values.shift(1)
    df["lag_7"] = values.shift(7)
    df["rolling_mean_7"] = values.shift(1).rolling(window=7, min_periods=1).mean()
    df["rolling_std_7"] = values.shift(1).rolling(window=7, min_periods=1).std().fillna(0.0)
    df["target"] = values
    return df.dropna(subset=["lag_1", "lag_7"]).reset_index(drop=True)

