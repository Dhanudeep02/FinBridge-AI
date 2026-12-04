"""Offline training and non-leaky evaluation for FinBridge AI ML models."""

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    mean_absolute_error,
    precision_score,
    recall_score,
    root_mean_squared_error,
)
from sklearn.model_selection import TimeSeriesSplit, train_test_split
from sklearn.pipeline import Pipeline

from ai_engine.datasets.synthetic_dataset import (
    build_synthetic_expense_classification_df,
    build_synthetic_timeseries_df,
)
from ai_engine.preprocessing.pipeline import (
    build_lag_features,
    prepare_classification_frame,
)

MODELS_DIR = Path(__file__).resolve().parent
MODEL_VERSION = "1.0.0"


def train_and_evaluate_all(output_dir: Path = MODELS_DIR) -> dict[str, Any]:
    """Train all ML models on synthetic datasets with strict train/test separation."""
    output_dir.mkdir(parents=True, exist_ok=True)
    trained_at = datetime.now(timezone.utc).isoformat()

    # 1. Expense Classifier (Stratified Train/Test Split — zero text leakage)
    cls_raw = build_synthetic_expense_classification_df(samples_per_category=50, seed=42)
    cls_df = prepare_classification_frame(cls_raw)
    X_train, X_test, y_train, y_test = train_test_split(
        cls_df["combined_text"],
        cls_df["category"],
        test_size=0.25,
        random_state=42,
        stratify=cls_df["category"],
    )

    classifier = Pipeline(
        [
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1, max_features=3000)),
            ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=42)),
        ]
    )
    classifier.fit(X_train, y_train)
    y_pred = classifier.predict(X_test)

    cls_metrics = {
        "model_name": "expense_classifier",
        "model_version": MODEL_VERSION,
        "dataset": "synthetic_expense_corpus",
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "macro_f1": round(float(f1_score(y_test, y_pred, average="macro")), 4),
        "macro_precision": round(float(precision_score(y_test, y_pred, average="macro")), 4),
        "macro_recall": round(float(recall_score(y_test, y_pred, average="macro")), 4),
        "categories": sorted(cls_df["category"].unique().tolist()),
    }
    joblib.dump(classifier, output_dir / f"expense_classifier_v{MODEL_VERSION}.joblib")

    # 2. Anomaly Detection (Chronological Train/Test Evaluation on Synthetic Spending)
    ts_df = build_synthetic_timeseries_df(days=120, seed=42)
    split_idx = int(len(ts_df) * 0.7)
    anom_train = ts_df.iloc[:split_idx]
    anom_test = ts_df.iloc[split_idx:]

    anom_features = ["expense_minor", "day_of_week"]
    iso = IsolationForest(contamination=0.05, random_state=42)
    iso.fit(anom_train[anom_features])
    raw_preds = iso.predict(anom_test[anom_features])  # -1 = anomaly, 1 = normal
    pred_flags = (raw_preds == -1).astype(int)
    true_flags = anom_test["is_anomaly"].astype(int).to_numpy()

    anom_metrics = {
        "model_name": "spending_anomaly_detector",
        "model_version": MODEL_VERSION,
        "dataset": "synthetic_daily_spending",
        "train_days": int(len(anom_train)),
        "test_days": int(len(anom_test)),
        "precision": round(float(precision_score(true_flags, pred_flags, zero_division=0)), 4),
        "recall": round(float(recall_score(true_flags, pred_flags, zero_division=0)), 4),
        "f1": round(float(f1_score(true_flags, pred_flags, zero_division=0)), 4),
        "note": "Flags unusual spending for human review only; never labels fraud.",
    }
    joblib.dump(iso, output_dir / f"anomaly_detector_v{MODEL_VERSION}.joblib")

    # 3. Daily Expense Forecaster (TimeSeriesSplit Chronological CV — zero look-ahead leakage)
    daily_for_lag = ts_df[["date", "expense_minor", "day_of_week"]].copy()
    daily_for_lag["is_weekend"] = (daily_for_lag["day_of_week"] >= 5).astype(int)
    lag_df = build_lag_features(daily_for_lag, target_col="expense_minor")

    feature_cols = ["day_of_week", "is_weekend", "lag_1", "lag_7", "rolling_mean_7", "rolling_std_7"]
    X_ts = lag_df[feature_cols].to_numpy()
    y_ts = lag_df["target"].to_numpy()

    tscv = TimeSeriesSplit(n_splits=4)
    ridge_maes: list[float] = []
    ridge_rmses: list[float] = []
    baseline_maes: list[float] = []

    for tr_idx, te_idx in tscv.split(X_ts):
        model = Ridge(alpha=10.0)
        model.fit(X_ts[tr_idx], y_ts[tr_idx])
        preds = np.maximum(0.0, model.predict(X_ts[te_idx]))
        ridge_maes.append(float(mean_absolute_error(y_ts[te_idx], preds)))
        ridge_rmses.append(float(root_mean_squared_error(y_ts[te_idx], preds)))
        # Moving-average 7d baseline
        baseline_preds = lag_df["rolling_mean_7"].to_numpy()[te_idx]
        baseline_maes.append(float(mean_absolute_error(y_ts[te_idx], baseline_preds)))

    final_forecaster = Ridge(alpha=10.0)
    final_forecaster.fit(X_ts, y_ts)
    joblib.dump(final_forecaster, output_dir / f"expense_forecaster_v{MODEL_VERSION}.joblib")

    forecast_metrics = {
        "model_name": "expense_forecaster",
        "model_version": MODEL_VERSION,
        "dataset": "synthetic_daily_spending",
        "cv_splits": 4,
        "mae_minor": round(float(np.mean(ridge_maes)), 2),
        "rmse_minor": round(float(np.mean(ridge_rmses)), 2),
        "baseline_moving_avg_mae_minor": round(float(np.mean(baseline_maes)), 2),
        "feature_columns": feature_cols,
    }

    registry = {
        "trained_at": trained_at,
        "model_version": MODEL_VERSION,
        "models": {
            "expense_classifier": cls_metrics,
            "spending_anomaly_detector": anom_metrics,
            "expense_forecaster": forecast_metrics,
        },
        "limitations": [
            "Models are trained on synthetic transaction templates; accuracy on real unseen merchant slang requires user review and feedback.",
            "Forecasting requires at least 14 calendar days of recorded history; shorter histories return an insufficient-data notice.",
            "Anomaly detection flags statistical outliers for user review only and does not determine fraud.",
            "All insights are informational decision-support tools and must not be used for automated credit or lending decisions.",
        ],
    }

    (output_dir / "model_registry.json").write_text(
        json.dumps(registry, indent=2),
        encoding="utf-8",
    )
    return registry


if __name__ == "__main__":
    report = train_and_evaluate_all()
    print(json.dumps(report, indent=2))

