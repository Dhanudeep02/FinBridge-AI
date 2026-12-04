"""Local Pandas, NumPy, and Scikit-learn AI/ML inference and insights service."""

from datetime import datetime, timedelta, timezone
import json
import logging
from pathlib import Path
import sys
from typing import Any
from uuid import UUID

from fastapi import HTTPException, status
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sqlalchemy.orm import Session

# Ensure repository root is importable for ai_engine when running from backend/
_REPO_ROOT = Path(__file__).resolve().parents[4]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from ai_engine.preprocessing.pipeline import (  # noqa: E402
    build_daily_series,
    clean_expense_text,
)
from app.modules.ai.models import ModelPrediction  # noqa: E402
from app.modules.ai.schemas import (  # noqa: E402
    AnomalyAlertItem,
    AnomalyDetectionResponse,
    BudgetRecommendationItem,
    BusinessInsightsResponse,
    CashflowForecastResponse,
    ClassificationFeedbackRequest,
    ClassifyExpenseRequest,
    ClassifyExpenseResponse,
    ExpenseForecastResponse,
    SpendingInsightsResponse,
)
from app.modules.auth.scope import resolve_finance_scope  # noqa: E402
from app.modules.business.models import InventoryMovement, InvoiceItem, Product, Sale  # noqa: E402
from app.modules.expenses.models import Expense  # noqa: E402
from app.modules.expenses.schemas import ExpenseResponse  # noqa: E402
from app.modules.finance.models import Budget, IncomeRecord  # noqa: E402
from app.modules.payments.models import Transaction  # noqa: E402
from app.modules.users.models import User  # noqa: E402

logger = logging.getLogger(__name__)

MODELS_DIR = _REPO_ROOT / "ai_engine" / "models"
MODEL_VERSION = "1.0.0"
MIN_ANOMALY_RECORDS = 5
MIN_FORECAST_DAYS = 14
RESPONSIBLE_AI_DISCLAIMER = (
    "Assistive analytics only — not guaranteed forecasts, fraud determinations, "
    "credit eligibility, or lending/investment advice."
)

KEYWORD_FALLBACK_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("Food", ("food", "grocery", "groceries", "lunch", "dinner", "tiffin", "milk", "bakery", "kirana")),
    ("Transport", ("metro", "bus", "auto", "cab", "uber", "ola", "petrol", "fuel", "train")),
    ("Utilities", ("electricity", "power", "water", "wifi", "broadband", "internet", "recharge", "gas")),
    ("Healthcare", ("pharmacy", "medicine", "doctor", "hospital", "clinic", "lab", "medical")),
    ("Education", ("book", "tuition", "course", "exam", "school", "college", "stationery")),
    ("Rent", ("rent", "hostel", "maintenance", "lease")),
    ("Business Supplies", ("wholesale", "stock", "inventory", "carton", "printer", "supplier")),
    ("Shopping", ("clothes", "shirt", "shoes", "electronics", "charger", "mart")),
)

_cached_classifier: Any | None = None
_cached_forecaster: Any | None = None


def _get_classifier() -> Any | None:
    global _cached_classifier
    if _cached_classifier is None:
        path = MODELS_DIR / f"expense_classifier_v{MODEL_VERSION}.joblib"
        if path.exists():
            _cached_classifier = joblib.load(path)
    return _cached_classifier


def _get_forecaster() -> Any | None:
    global _cached_forecaster
    if _cached_forecaster is None:
        path = MODELS_DIR / f"expense_forecaster_v{MODEL_VERSION}.joblib"
        if path.exists():
            _cached_forecaster = joblib.load(path)
    return _cached_forecaster


def get_model_registry() -> dict[str, Any]:
    """Load offline evaluation metrics and documented limitations."""
    reg_path = MODELS_DIR / "model_registry.json"
    if not reg_path.exists():
        return {
            "model_version": MODEL_VERSION,
            "models": {},
            "limitations": ["Model artifacts have not been trained yet."],
        }
    return json.loads(reg_path.read_text(encoding="utf-8"))


def _log_prediction(
    db: Session,
    *,
    user_id: UUID,
    organization_id: UUID | None,
    model_name: str,
    prediction_type: str,
    input_reference: str,
    prediction_result: dict[str, Any],
) -> None:
    db.add(
        ModelPrediction(
            user_id=user_id,
            organization_id=organization_id,
            model_name=model_name,
            prediction_type=prediction_type,
            input_reference=input_reference[:120],
            prediction_result=prediction_result,
            model_version=MODEL_VERSION,
        )
    )
    db.commit()


def classify_expense_text(
    db: Session,
    *,
    current_user: User,
    payload: ClassifyExpenseRequest,
) -> ClassifyExpenseResponse:
    """Classify an expense description using local Scikit-learn TF-IDF+LR with rules fallback."""
    scope_org_id = resolve_finance_scope(
        db,
        current_user=current_user,
        organization_id=payload.organization_id,
        required_org_permission="org:read",
    )
    cleaned = clean_expense_text(payload.description, payload.merchant_name)
    now = datetime.now(timezone.utc)

    if not cleaned:
        resp = ClassifyExpenseResponse(
            predicted_category="Other",
            confidence=0.2,
            classification_source="rules_fallback",
            explanation="Description and merchant name were empty; defaulted to 'Other'.",
            top_candidates=[{"category": "Other", "confidence": 0.2}],
            model_version=MODEL_VERSION,
            predicted_at=now,
            disclaimer=RESPONSIBLE_AI_DISCLAIMER,
        )
        _log_prediction(
            db,
            user_id=current_user.id,
            organization_id=scope_org_id,
            model_name="expense_classifier",
            prediction_type="classification",
            input_reference="empty",
            prediction_result=resp.model_dump(mode="json"),
        )
        return resp

    clf = _get_classifier()
    if clf is not None:
        probs = clf.predict_proba([cleaned])[0]
        classes = list(clf.classes_)
        ranked = sorted(
            zip(classes, probs),
            key=lambda item: float(item[1]),
            reverse=True,
        )
        top_cat, top_prob = ranked[0][0], round(float(ranked[0][1]), 3)
        top_candidates = [
            {"category": str(cat), "confidence": round(float(prob), 3)}
            for cat, prob in ranked[:3]
        ]
        # Extract matching tokens from vectorizer vocabulary for transparent explanation.
        tfidf = clf.named_steps["tfidf"]
        vocab = tfidf.vocabulary_
        matched_tokens = [tok for tok in cleaned.split() if tok in vocab][:4]
        explanation = (
            f"TF-IDF + Logistic Regression matched tokens {matched_tokens} to '{top_cat}'."
            if matched_tokens
            else f"Predicted '{top_cat}' from text pattern similarity."
        )
        source = "ml"
    else:
        tokens = set(cleaned.split())
        matched_cat = "Other"
        matched_word = ""
        for cat, kws in KEYWORD_FALLBACK_RULES:
            hit = next((kw for kw in kws if kw in tokens), None)
            if hit:
                matched_cat = cat
                matched_word = hit
                break
        top_cat = matched_cat
        top_prob = 0.72 if matched_word else 0.35
        top_candidates = [{"category": top_cat, "confidence": top_prob}]
        explanation = (
            f"Rule fallback matched keyword '{matched_word}'."
            if matched_word
            else "No specific keyword matched; defaulted to 'Other'."
        )
        source = "rules_fallback"

    resp = ClassifyExpenseResponse(
        predicted_category=str(top_cat),
        confidence=top_prob,
        classification_source=source,
        explanation=explanation,
        top_candidates=top_candidates,
        model_version=MODEL_VERSION,
        predicted_at=now,
        disclaimer=RESPONSIBLE_AI_DISCLAIMER,
    )
    _log_prediction(
        db,
        user_id=current_user.id,
        organization_id=scope_org_id,
        model_name="expense_classifier",
        prediction_type="classification",
        input_reference=cleaned,
        prediction_result=resp.model_dump(mode="json"),
    )
    return resp


def submit_classification_feedback(
    db: Session,
    *,
    current_user: User,
    expense_id: UUID,
    payload: ClassificationFeedbackRequest,
) -> ExpenseResponse:
    """Allow users to review and correct an expense's category."""
    expense = db.get(Expense, expense_id)
    if expense is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expense not found.")

    if expense.organization_id is None:
        if expense.user_id != current_user.id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    else:
        resolve_finance_scope(
            db,
            current_user=current_user,
            organization_id=expense.organization_id,
            required_org_permission="operations:record",
        )

    cleaned_category = payload.corrected_category.strip()
    expense.category_name = cleaned_category
    expense.classification_source = "user"
    expense.user_corrected = True

    txn = db.get(Transaction, expense.transaction_id)
    if txn is not None:
        txn.category = cleaned_category
        db.add(txn)

    db.add(expense)
    db.commit()
    db.refresh(expense)
    return ExpenseResponse.model_validate(expense)


def _fetch_scoped_expenses(
    db: Session,
    *,
    current_user: User,
    organization_id: UUID | None,
) -> list[Expense]:
    scope_org_id = resolve_finance_scope(
        db,
        current_user=current_user,
        organization_id=organization_id,
        required_org_permission="org:read",
    )
    q = db.query(Expense)
    if scope_org_id is None:
        q = q.filter(Expense.user_id == current_user.id, Expense.organization_id.is_(None))
    else:
        q = q.filter(Expense.organization_id == scope_org_id)
    return q.order_by(Expense.incurred_at.asc()).all()


def detect_spending_anomalies(
    db: Session,
    *,
    current_user: User,
    organization_id: UUID | None = None,
) -> AnomalyDetectionResponse:
    """Detect unusual spending patterns for user review without labeling transactions as fraud."""
    expenses = _fetch_scoped_expenses(db, current_user=current_user, organization_id=organization_id)
    now = datetime.now(timezone.utc)
    count = len(expenses)

    if count < MIN_ANOMALY_RECORDS:
        return AnomalyDetectionResponse(
            insufficient_data=True,
            message=(
                f"Insufficient history for reliable anomaly detection: {count} expense(s) recorded, "
                f"minimum {MIN_ANOMALY_RECORDS} required."
            ),
            records_analyzed=count,
            min_records_required=MIN_ANOMALY_RECORDS,
            method_used="insufficient_data",
            model_version=MODEL_VERSION,
            predicted_at=now,
            alerts=[],
            disclaimer=RESPONSIBLE_AI_DISCLAIMER,
        )

    rows = [
        {
            "expense": e,
            "amount_minor": float(e.amount_minor),
            "day_of_week": (
                e.incurred_at if e.incurred_at.tzinfo else e.incurred_at.replace(tzinfo=timezone.utc)
            ).weekday(),
            "category": e.category_name,
        }
        for e in expenses
    ]
    df = pd.DataFrame(rows)
    amounts = df["amount_minor"].to_numpy()
    overall_median = float(np.median(amounts))
    mad = float(np.median(np.abs(amounts - overall_median)))
    scale = max(1.0, 1.4826 * mad)

    alerts: list[AnomalyAlertItem] = []
    if count >= 15:
        method_used = "isolation_forest"
        iso = IsolationForest(contamination=0.1, random_state=42)
        features = df[["amount_minor", "day_of_week"]].to_numpy()
        preds = iso.fit_predict(features)
        scores = -iso.decision_function(features)  # Higher = more unusual
        for idx, pred in enumerate(preds):
            exp: Expense = df.iloc[idx]["expense"]
            z_robust = (float(exp.amount_minor) - overall_median) / scale
            if pred == -1 and z_robust > 1.5:
                ratio = round(float(exp.amount_minor) / max(1.0, overall_median), 1)
                alerts.append(
                    AnomalyAlertItem(
                        expense_id=exp.id,
                        category_name=exp.category_name,
                        amount_minor=exp.amount_minor,
                        description=exp.description or exp.category_name,
                        incurred_at=exp.incurred_at,
                        review_status="review_recommended",
                        severity="high" if ratio >= 3.0 else "medium",
                        anomaly_score=round(float(scores[idx]), 3),
                        reason=(
                            f"₹{exp.amount_minor / 100:.2f} is {ratio}x your median expense "
                            f"(₹{overall_median / 100:.2f}) and was flagged by Isolation Forest for review."
                        ),
                    )
                )
    else:
        method_used = "robust_mad_statistical"
        for idx in range(count):
            exp = df.iloc[idx]["expense"]
            z_robust = (float(exp.amount_minor) - overall_median) / scale
            if z_robust >= 3.0 and float(exp.amount_minor) >= overall_median * 2.0:
                ratio = round(float(exp.amount_minor) / max(1.0, overall_median), 1)
                alerts.append(
                    AnomalyAlertItem(
                        expense_id=exp.id,
                        category_name=exp.category_name,
                        amount_minor=exp.amount_minor,
                        description=exp.description or exp.category_name,
                        incurred_at=exp.incurred_at,
                        review_status="review_recommended",
                        severity="high" if ratio >= 3.5 else "medium",
                        anomaly_score=round(float(z_robust), 3),
                        reason=(
                            f"₹{exp.amount_minor / 100:.2f} is {ratio}x above your typical median spend "
                            f"(₹{overall_median / 100:.2f})."
                        ),
                    )
                )

    alerts.sort(key=lambda a: a.anomaly_score, reverse=True)
    resp = AnomalyDetectionResponse(
        insufficient_data=False,
        message=f"Analyzed {count} expenses using {method_used}; {len(alerts)} flagged for review.",
        records_analyzed=count,
        min_records_required=MIN_ANOMALY_RECORDS,
        method_used=method_used,
        model_version=MODEL_VERSION,
        predicted_at=now,
        alerts=alerts[:10],
        disclaimer=RESPONSIBLE_AI_DISCLAIMER,
    )
    _log_prediction(
        db,
        user_id=current_user.id,
        organization_id=organization_id,
        model_name="spending_anomaly_detector",
        prediction_type="anomaly_detection",
        input_reference=f"count={count}",
        prediction_result={"alerts_count": len(alerts), "method": method_used},
    )
    return resp


def _forecast_daily_values(daily_df: pd.DataFrame, horizon_days: int) -> tuple[int, int, int]:
    """Forecast future total over horizon_days using local Ridge + residual uncertainty."""
    values = daily_df["amount_minor"].astype(float).to_numpy()
    forecaster = _get_forecaster()

    if forecaster is not None and len(values) >= 14:
        history = list(values)
        last_date = pd.to_datetime(daily_df["date"].iloc[-1])
        preds: list[float] = []
        for step in range(1, horizon_days + 1):
            next_day = last_date + timedelta(days=step)
            dow = next_day.dayofweek
            is_wknd = 1 if dow >= 5 else 0
            lag_1 = history[-1]
            lag_7 = history[-7] if len(history) >= 7 else float(np.mean(history))
            recent_7 = history[-7:]
            roll_mean = float(np.mean(recent_7))
            roll_std = float(np.std(recent_7, ddof=1)) if len(recent_7) > 1 else 0.0
            X_step = np.array([[dow, is_wknd, lag_1, lag_7, roll_mean, roll_std]])
            raw_pred = float(forecaster.predict(X_step)[0])
            # Anchor blend with user's empirical daily average to avoid scale drift across users
            anchored = max(0.0, 0.35 * raw_pred + 0.65 * roll_mean)
            preds.append(anchored)
            history.append(anchored)

        total_pred = int(round(sum(preds)))
        daily_std = float(np.std(values[-14:], ddof=1)) if len(values) > 1 else 0.0
    else:
        avg_daily = float(np.mean(values))
        total_pred = int(round(avg_daily * horizon_days))
        daily_std = float(np.std(values, ddof=1)) if len(values) > 1 else 0.0

    margin = int(round(1.28 * daily_std * np.sqrt(horizon_days)))
    lower = max(0, total_pred - margin)
    upper = total_pred + margin
    return total_pred, lower, upper


def forecast_expenses(
    db: Session,
    *,
    current_user: User,
    organization_id: UUID | None = None,
    horizon_days: int = 30,
) -> ExpenseForecastResponse:
    """Forecast future expenses from historical records with explicit insufficient-data check."""
    expenses = _fetch_scoped_expenses(db, current_user=current_user, organization_id=organization_id)
    now = datetime.now(timezone.utc)

    daily = build_daily_series(
        [{"incurred_at": e.incurred_at, "amount_minor": e.amount_minor} for e in expenses],
        date_field="incurred_at",
    )
    days_available = len(daily)

    cat_totals: dict[str, int] = {}
    for e in expenses:
        cat_totals[e.category_name] = cat_totals.get(e.category_name, 0) + e.amount_minor
    top_categories = [
        {"category": k, "total_minor": v}
        for k, v in sorted(cat_totals.items(), key=lambda x: x[1], reverse=True)[:3]
    ]

    if days_available < MIN_FORECAST_DAYS:
        return ExpenseForecastResponse(
            insufficient_data=True,
            message=(
                f"Insufficient historical data for expense forecasting: {days_available} day(s) "
                f"available, minimum {MIN_FORECAST_DAYS} days required."
            ),
            horizon_days=horizon_days,
            days_available=days_available,
            min_days_required=MIN_FORECAST_DAYS,
            predicted_total_minor=None,
            lower_bound_minor=None,
            upper_bound_minor=None,
            daily_average_minor=None,
            top_categories=top_categories,
            explanation="Record expenses across at least 14 days to unlock reliable trend forecasts.",
            model_version=MODEL_VERSION,
            predicted_at=now,
            disclaimer=RESPONSIBLE_AI_DISCLAIMER,
        )

    total_pred, lower, upper = _forecast_daily_values(daily, horizon_days)
    daily_avg = int(round(total_pred / max(1, horizon_days)))
    explanation = (
        f"Estimated from {days_available} days of history ({len(expenses)} expenses) using "
        f"calendar/lag regression blended with your recent 7-day rolling mean."
    )
    resp = ExpenseForecastResponse(
        insufficient_data=False,
        message=f"Projected next {horizon_days} days of expenses.",
        horizon_days=horizon_days,
        days_available=days_available,
        min_days_required=MIN_FORECAST_DAYS,
        predicted_total_minor=total_pred,
        lower_bound_minor=lower,
        upper_bound_minor=upper,
        daily_average_minor=daily_avg,
        top_categories=top_categories,
        explanation=explanation,
        model_version=MODEL_VERSION,
        predicted_at=now,
        disclaimer=RESPONSIBLE_AI_DISCLAIMER,
    )
    _log_prediction(
        db,
        user_id=current_user.id,
        organization_id=organization_id,
        model_name="expense_forecaster",
        prediction_type="forecast",
        input_reference=f"days={days_available},horizon={horizon_days}",
        prediction_result={"predicted_total_minor": total_pred, "lower": lower, "upper": upper},
    )
    return resp


def forecast_cashflow(
    db: Session,
    *,
    current_user: User,
    organization_id: UUID | None = None,
    horizon_days: int = 30,
) -> CashflowForecastResponse:
    """Estimate upcoming income, expenses, and net cash flow from historical data."""
    scope_org_id = resolve_finance_scope(
        db,
        current_user=current_user,
        organization_id=organization_id,
        required_org_permission="org:read",
    )
    now = datetime.now(timezone.utc)

    expenses = _fetch_scoped_expenses(db, current_user=current_user, organization_id=scope_org_id)
    inc_q = db.query(IncomeRecord)
    if scope_org_id is None:
        inc_q = inc_q.filter(
            IncomeRecord.user_id == current_user.id,
            IncomeRecord.organization_id.is_(None),
        )
    else:
        inc_q = inc_q.filter(IncomeRecord.organization_id == scope_org_id)
    incomes = inc_q.all()

    exp_daily = build_daily_series(
        [{"dt": e.incurred_at, "amount_minor": e.amount_minor} for e in expenses],
        date_field="dt",
    )
    inc_daily = build_daily_series(
        [{"dt": i.received_at, "amount_minor": i.amount_minor} for i in incomes],
        date_field="dt",
    )

    days_available = max(len(exp_daily), len(inc_daily))
    if days_available < MIN_FORECAST_DAYS:
        return CashflowForecastResponse(
            insufficient_data=True,
            message=(
                f"Insufficient history for cash-flow analysis: {days_available} day(s) "
                f"available, minimum {MIN_FORECAST_DAYS} days required."
            ),
            horizon_days=horizon_days,
            days_available=days_available,
            min_days_required=MIN_FORECAST_DAYS,
            projected_income_minor=None,
            projected_expense_minor=None,
            projected_net_minor=None,
            confidence_note="Collect at least 14 days of income/expense records for projections.",
            explanation="Historical window is too short to estimate recurring inflow/outflow cadence.",
            model_version=MODEL_VERSION,
            predicted_at=now,
            disclaimer=RESPONSIBLE_AI_DISCLAIMER,
        )

    if len(exp_daily) > 0:
        proj_exp, _, _ = _forecast_daily_values(exp_daily, horizon_days)
    else:
        proj_exp = 0

    if len(incomes) > 0:
        total_recorded_inc = sum(i.amount_minor for i in incomes)
        effective_span = max(days_available, 30)
        avg_daily_inc = total_recorded_inc / float(effective_span)
        proj_inc = int(round(avg_daily_inc * horizon_days))
    else:
        proj_inc = 0

    proj_net = proj_inc - proj_exp
    explanation = (
        f"Computed from {len(incomes)} income record(s) and {len(expenses)} expense(s) "
        f"spanning {days_available} days."
    )
    resp = CashflowForecastResponse(
        insufficient_data=False,
        message=f"Projected {horizon_days}-day cash flow ready.",
        horizon_days=horizon_days,
        days_available=days_available,
        min_days_required=MIN_FORECAST_DAYS,
        projected_income_minor=proj_inc,
        projected_expense_minor=proj_exp,
        projected_net_minor=proj_net,
        confidence_note="Estimates assume recent income and spending cadence remains similar.",
        explanation=explanation,
        model_version=MODEL_VERSION,
        predicted_at=now,
        disclaimer=RESPONSIBLE_AI_DISCLAIMER,
    )
    _log_prediction(
        db,
        user_id=current_user.id,
        organization_id=scope_org_id,
        model_name="cashflow_forecaster",
        prediction_type="cashflow",
        input_reference=f"days={days_available},horizon={horizon_days}",
        prediction_result={
            "projected_income_minor": proj_inc,
            "projected_expense_minor": proj_exp,
            "projected_net_minor": proj_net,
        },
    )
    return resp


def generate_business_insights(
    db: Session,
    *,
    current_user: User,
    organization_id: UUID,
) -> BusinessInsightsResponse:
    """Generate revenue, expense, COGS-backed gross margin, and inventory demand insights."""
    resolve_finance_scope(
        db,
        current_user=current_user,
        organization_id=organization_id,
        required_org_permission="org:read",
    )
    now = datetime.now(timezone.utc)

    sales = db.query(Sale).filter(Sale.organization_id == organization_id).all()
    all_products = db.query(Product).filter(Product.organization_id == organization_id).all()
    products = [p for p in all_products if p.is_active]
    products_by_id = {p.id: p for p in all_products}

    expenses = db.query(Expense).filter(Expense.organization_id == organization_id).all()
    movements = (
        db.query(InventoryMovement)
        .filter(
            InventoryMovement.organization_id == organization_id,
            InventoryMovement.movement_type == "sale",
        )
        .all()
    )

    invoice_ids = [s.invoice_id for s in sales if s.invoice_id is not None]
    invoice_items = (
        db.query(InvoiceItem).filter(InvoiceItem.invoice_id.in_(invoice_ids)).all()
        if invoice_ids
        else []
    )

    total_rev = sum(s.total_minor for s in sales)
    total_exp = sum(e.amount_minor for e in expenses)

    if len(sales) == 0 and len(products) == 0:
        return BusinessInsightsResponse(
            organization_id=organization_id,
            insufficient_data=True,
            message="Insufficient business activity: add products and record sales to generate trends.",
            total_revenue_minor=0,
            total_expenses_minor=total_exp,
            cogs_minor=0,
            gross_profit_minor=None,
            gross_margin_pct=None,
            cost_data_missing=False,
            top_selling_products=[],
            inventory_recommendations=[],
            suggestions=["Add inventory SKUs and record at least a few sales to unlock demand insights."],
            model_version=MODEL_VERSION,
            predicted_at=now,
            disclaimer=RESPONSIBLE_AI_DISCLAIMER,
        )

    # Calculate per-product demand & actual COGS from invoice items (fallback to movements when no invoice items exist)
    sold_qty_by_product: dict[UUID, int] = {}
    cost_data_missing = False

    if invoice_items:
        for item in invoice_items:
            if item.product_id is None or item.product_id not in products_by_id:
                cost_data_missing = True
                continue
            sold_qty_by_product[item.product_id] = (
                sold_qty_by_product.get(item.product_id, 0) + max(0, item.quantity)
            )
    else:
        for mov in movements:
            sold_qty_by_product[mov.product_id] = sold_qty_by_product.get(mov.product_id, 0) + abs(
                mov.quantity_delta
            )

    if sales:
        dates = [
            s.sale_date if s.sale_date.tzinfo else s.sale_date.replace(tzinfo=timezone.utc)
            for s in sales
        ]
        span_days = max(1, (max(dates) - min(dates)).days + 1)
    else:
        span_days = 1

    top_products: list[dict[str, Any]] = []
    inventory_recs: list[dict[str, Any]] = []
    cogs_total = 0

    for prod_id, qty_sold in sold_qty_by_product.items():
        prod = products_by_id.get(prod_id)
        if prod is None:
            cost_data_missing = True
            continue
        if qty_sold > 0 and prod.cost_price_minor <= 0:
            cost_data_missing = True
        cogs_total += qty_sold * prod.cost_price_minor

    for prod in products:
        qty_sold = sold_qty_by_product.get(prod.id, 0)
        daily_rate = qty_sold / float(span_days)
        days_left = int(round(prod.current_stock / daily_rate)) if daily_rate > 0 else None

        if qty_sold > 0:
            top_products.append(
                {
                    "product_id": str(prod.id),
                    "name": prod.name,
                    "units_sold": qty_sold,
                    "estimated_revenue_minor": qty_sold * prod.selling_price_minor,
                }
            )

        if prod.current_stock <= prod.reorder_level or (days_left is not None and days_left <= 7):
            suggested_order = max(prod.reorder_level * 2 - prod.current_stock, 5)
            inventory_recs.append(
                {
                    "product_name": prod.name,
                    "sku": prod.sku,
                    "current_stock": prod.current_stock,
                    "estimated_days_remaining": days_left,
                    "suggested_restock_qty": suggested_order,
                    "reason": (
                        f"Stock ({prod.current_stock}) is at/below reorder level ({prod.reorder_level})."
                        if prod.current_stock <= prod.reorder_level
                        else f"At {daily_rate:.1f} units/day, stock may run out in ~{days_left} days."
                    ),
                }
            )

    top_products.sort(key=lambda p: p["units_sold"], reverse=True)

    if total_rev <= 0 or cogs_total <= 0:
        if total_rev > 0:
            cost_data_missing = True
        gross_profit_minor: int | None = None
        gross_margin_pct: float | None = None
    elif cost_data_missing:
        gross_profit_minor = None
        gross_margin_pct = None
    else:
        gross_profit_minor = total_rev - cogs_total
        gross_margin_pct = round((gross_profit_minor * 100.0) / total_rev, 1)

    suggestions: list[str] = []
    if inventory_recs:
        suggestions.append(
            f"Restock {len(inventory_recs)} item(s) soon ({inventory_recs[0]['product_name']})."
        )
    if cost_data_missing and total_rev > 0:
        suggestions.append(
            "Product cost prices are missing or zero on sold items; set cost_price_minor on products to compute accurate Gross Margin."
        )
    if total_rev > 0 and total_exp > total_rev:
        suggestions.append("Business expenses exceed recorded sales revenue — review top cost categories.")
    elif gross_margin_pct is not None:
        suggestions.append(f"Estimated gross margin is {gross_margin_pct}% across {len(sales)} sale(s).")
    if len(sales) < 3:
        suggestions.append("Record more sales over multiple days for stronger inventory demand estimates.")

    resp = BusinessInsightsResponse(
        organization_id=organization_id,
        insufficient_data=False,
        message=f"Generated insights from {len(sales)} sale(s), {len(products)} product(s), and {len(expenses)} expense(s).",
        total_revenue_minor=total_rev,
        total_expenses_minor=total_exp,
        cogs_minor=cogs_total,
        gross_profit_minor=gross_profit_minor,
        gross_margin_pct=gross_margin_pct,
        cost_data_missing=cost_data_missing,
        top_selling_products=top_products[:5],
        inventory_recommendations=inventory_recs,
        suggestions=suggestions,
        model_version=MODEL_VERSION,
        predicted_at=now,
        disclaimer=RESPONSIBLE_AI_DISCLAIMER,
    )
    _log_prediction(
        db,
        user_id=current_user.id,
        organization_id=organization_id,
        model_name="business_insights",
        prediction_type="business_summary",
        input_reference=f"org={organization_id}",
        prediction_result={
            "total_revenue_minor": total_rev,
            "cogs_minor": cogs_total,
            "gross_margin_pct": gross_margin_pct,
            "cost_data_missing": cost_data_missing,
            "reorder_count": len(inventory_recs),
        },
    )
    return resp


def _round_up_minor_to_100_rupees(amount_minor: int) -> int:
    """Round suggested budget limit cleanly up to nearest Rs 100 (10,000 paise)."""
    step = 10_000
    return max(step, ((amount_minor + step - 1) // step) * step)


def generate_spending_insights(
    db: Session,
    *,
    current_user: User,
    organization_id: UUID | None = None,
) -> SpendingInsightsResponse:
    """Analyze scoped expenses and monthly budgets to surface actionable budget recommendations."""
    scope_org_id = resolve_finance_scope(
        db,
        current_user=current_user,
        organization_id=organization_id,
        required_org_permission="org:read",
    )
    now = datetime.now(timezone.utc)
    month = now.month
    year = now.year

    expenses = _fetch_scoped_expenses(db, current_user=current_user, organization_id=scope_org_id)

    bud_q = db.query(Budget).filter(Budget.month == month, Budget.year == year)
    if scope_org_id is None:
        bud_q = bud_q.filter(Budget.user_id == current_user.id, Budget.organization_id.is_(None))
    else:
        bud_q = bud_q.filter(Budget.organization_id == scope_org_id)
    budgets = bud_q.all()

    if len(expenses) < 2 and len(budgets) == 0:
        return SpendingInsightsResponse(
            insufficient_data=True,
            message="Insufficient spending history: record at least 2 expenses or set a budget to unlock budget recommendations.",
            month=month,
            year=year,
            records_analyzed=len(expenses),
            recommendations=[],
            model_version=MODEL_VERSION,
            predicted_at=now,
            generated_at=now,
            disclaimer=RESPONSIBLE_AI_DISCLAIMER,
        )

    month_spend_by_cat: dict[str, int] = {}
    all_spend_by_cat: dict[str, int] = {}
    months_seen: set[tuple[int, int]] = set()
    canon_name_by_key: dict[str, str] = {}

    for exp in expenses:
        dt = exp.incurred_at if exp.incurred_at.tzinfo else exp.incurred_at.replace(tzinfo=timezone.utc)
        key = exp.category_name.strip().lower()
        canon_name_by_key.setdefault(key, exp.category_name.strip())
        months_seen.add((dt.year, dt.month))
        all_spend_by_cat[key] = all_spend_by_cat.get(key, 0) + exp.amount_minor
        if dt.year == year and dt.month == month:
            month_spend_by_cat[key] = month_spend_by_cat.get(key, 0) + exp.amount_minor

    active_months = max(1, len(months_seen))
    recommendations: list[BudgetRecommendationItem] = []
    budgeted_keys: set[str] = set()

    for b in budgets:
        key = b.category.strip().lower()
        budgeted_keys.add(key)
        spent = month_spend_by_cat.get(key, 0)
        utilization = round((spent * 100.0) / max(1, b.monthly_limit_minor), 1)
        if spent >= b.monthly_limit_minor:
            suggested = _round_up_minor_to_100_rupees(int(round(spent * 1.1)))
            recommendations.append(
                BudgetRecommendationItem(
                    category=b.category,
                    recommendation_type="over_budget",
                    spent_minor=spent,
                    current_limit_minor=b.monthly_limit_minor,
                    utilization_pct=utilization,
                    suggested_limit_minor=suggested,
                    reason=(
                        f"Spending is at {utilization}% of your {month}/{year} limit; "
                        f"consider trimming discretionary purchases or adjusting the cap."
                    ),
                )
            )
        elif utilization >= b.alert_threshold_pct:
            recommendations.append(
                BudgetRecommendationItem(
                    category=b.category,
                    recommendation_type="near_limit",
                    spent_minor=spent,
                    current_limit_minor=b.monthly_limit_minor,
                    utilization_pct=utilization,
                    suggested_limit_minor=b.monthly_limit_minor,
                    reason=(
                        f"Used {utilization}% of this month's budget (alert threshold {b.alert_threshold_pct}%)."
                    ),
                )
            )

    # Suggest realistic monthly caps for unbudgeted categories with recorded spend
    unbudgeted_sorted = sorted(
        ((k, v) for k, v in all_spend_by_cat.items() if k not in budgeted_keys),
        key=lambda item: item[1],
        reverse=True,
    )
    for key, total_cat_minor in unbudgeted_sorted[:4]:
        avg_monthly = int(round(total_cat_minor / float(active_months)))
        suggested = _round_up_minor_to_100_rupees(int(round(avg_monthly * 1.1)))
        cur_spent = month_spend_by_cat.get(key, 0)
        recommendations.append(
            BudgetRecommendationItem(
                category=canon_name_by_key.get(key, key.title()),
                recommendation_type="suggested_budget",
                spent_minor=cur_spent,
                current_limit_minor=None,
                utilization_pct=None,
                suggested_limit_minor=suggested,
                reason=(
                    f"No monthly budget configured; suggested from {active_months} month(s) "
                    f"of historical spend plus a 10% buffer."
                ),
            )
        )

    priority = {"over_budget": 0, "near_limit": 1, "suggested_budget": 2}
    recommendations.sort(key=lambda item: (priority[item.recommendation_type], -item.spent_minor))

    return SpendingInsightsResponse(
        insufficient_data=False,
        message=f"Analyzed {len(expenses)} expense(s) and {len(budgets)} active budget(s) for {month}/{year}.",
        month=month,
        year=year,
        records_analyzed=len(expenses),
        recommendations=recommendations[:6],
        model_version=MODEL_VERSION,
        predicted_at=now,
        generated_at=now,
        disclaimer=RESPONSIBLE_AI_DISCLAIMER,
    )

