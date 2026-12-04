# Phase 5 — AI & Machine Learning Insights

## Implemented ML Modules (`ai_engine/` & `backend/app/modules/ai/`)
- **Expense Classification**: `TfidfVectorizer` + `LogisticRegression` trained on `ai_engine/datasets/synthetic_dataset.py` with missing-text handling, rules fallback, probability confidence, token explanation, and human correction feedback (`POST /api/v1/ai/expenses/{id}/feedback`).
- **Anomaly Detection**: `IsolationForest` (>= 15 expenses) and robust MAD threshold fallback (5–14 expenses), flagging unusual spending as `review_recommended` without ever labeling transactions as fraudulent.
- **Expense & Cash-Flow Forecasting**: Causal lag/calendar `Ridge` regression evaluated with `TimeSeriesSplit(n_splits=4)`, uncertainty bounds, and explicit `insufficient_data: true` responses when history is under 14 days.
- **Business Insights**: Revenue, gross margin, inventory velocity/burn-rate, and reorder recommendations per organization.
- **Documentation**: See [limitations.md](file:///E:/FinBridge-AI/ai_engine/evaluation/limitations.md) and `ai_engine/models/model_registry.json`.

