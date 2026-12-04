# FinBridge AI — ML Methodology, Evaluation & Limitations

## 1. Local, Privacy-Preserving Execution
- All models use free, open-source Python libraries (`pandas`, `numpy`, `scikit-learn`, `joblib`).
- No personal or business financial data is sent to external AI APIs.

## 2. Leakage Prevention
- **Expense Classification**: Evaluated with a stratified 75/25 `train_test_split` (`random_state=42`) after text normalization.
- **Anomaly Detection**: Fit on the first 70% chronological window of synthetic spending and evaluated on the held-out future 30%.
- **Forecasting**: Uses strictly causal lags (`lag_1`, `lag_7`, past `rolling_mean_7`, past `rolling_std_7`) evaluated with chronological `TimeSeriesSplit(n_splits=4)`.

## 3. Handling Missing & Insufficient Data
- Missing `merchant_name` or empty `description` fields are safely stripped/ignored without crashing; if both are empty, the classifier falls back gracefully to `"Other"` with low confidence.
- **Insufficient Data Thresholds**:
  - Anomaly detection requires at least **5** user/org expenses (using robust MAD statistical checks for 5–14 records, and Scikit-learn `IsolationForest` when `>= 15` records).
  - Expense & cash-flow forecasting require at least **14 calendar days** of history; below 14 days, the API returns `insufficient_data: true` with an explicit explanation instead of guessing unreliable numbers.
  - Business inventory demand forecasts require at least **3** recorded sales or active product records.

## 4. Responsible AI Boundaries
- Unusual transactions are flagged for **user review** only — never automatically labeled as fraudulent.
- FinBridge AI does **not** make automated lending, credit eligibility, or investment decisions.
- Users can review and correct expense classifications (`POST /api/v1/ai/expenses/{id}/feedback`).

