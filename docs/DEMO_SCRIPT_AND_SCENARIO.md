# FinBridge AI — Live Demo Presentation Script & Scenario

This guide provides both a **presenter walkthrough** for B.Tech viva/project demonstrations and an **automated 7-step live verification script** (`docs/run_demo_scenario.py`) proving end-to-end integration against the running FastAPI backend.

---

## Live Presentation Walkthrough (~6 Minutes)

### Step 1: Individual Registration & Login
- Open **Web App** (`http://localhost:5173/register`) or **Mobile App** (`AuthScreen`).
- Register a new individual account (or sign in as `owner@example.com`).
- Point out Argon2id hashing, strong password enforcement, short-lived JWT access tokens, and `expo-secure-store` persistence on Mobile.

### Step 2: Recording Income & Expenses
- Open **Financial Management (`/finance`)** -> add Salary or Freelance income (e.g., `₹50,000.00`).
- Open **Expense Tracking (`/expenses`)** -> type `"Monthly Kirana Groceries"`, click **Suggest Category (AI)** (`Food`), and save (`₹1,800.00`).
- Highlight that monetary values are persisted strictly in integer minor units (paise).

### Step 3: Setting a Monthly Budget & Viewing Overview Dashboard
- On `/finance`, create a monthly `Food` budget (`₹5,000.00`, `80%` threshold).
- Navigate via Sidebar to **Overview Dashboard (`/dashboard`)** to show recalculated **Total Recorded Income**, **Total Recorded Expenses**, **Net Balance**, **Budget Utilization Progress**, and **Recent Transactions**.

### Step 4: Live Synthetic Transaction Arrival (No Manual Refresh)
- Run the synthetic generator CLI (`python -m data_generator.runner --user-id <ID> --max-events 2 --interval 1 --token <TOKEN>`).
- Observe the **Live** WebSocket badge in the header (`WS /api/v1/ws/dashboard`) automatically updating Overview Dashboard and **Transaction History (`/transactions`)** without refreshing the browser.

### Step 5: Business Owner Viewing Business Transactions & Inventory
- Use the **Workspace Switcher** in the header to switch into an Organization workspace (or create one under `/profile`).
- Open **Business Automation (`/business`)** -> view inventory items, record a POS sale (`POST /business/{org_id}/sales`), verify stock decrements and low-stock notifications, and inspect organization-scoped transactions in `/transactions`.
- Contrast permissions: **Staff** cannot access `/business/{org_id}/reports` P&L totals (`403`).

### Step 6: AI Generating Expense & Forecast Insights
- Open **AI Insights (`/ai-insights`)**.
- Show `classify-expense` category suggestion + human explanation, **User Feedback Correction** (`POST /ai/expenses/{id}/feedback`), and explainable **Insufficient Data** gating for accounts with fewer than 14 days of history.

### Step 7: Cross-Platform Parity Across Web & Mobile
- Show the **Mobile Home Dashboard** and **Txns** tab hitting the exact same backend endpoints (`/finance/summary`, `/payments/transactions`, `/ai/expense-forecast`).
- Verify identical `INR` totals appear across Web (`Overview`) and Mobile (`HomeScreen`), plus Mobile offline draft queueing when offline.

---

## Automated End-to-End 7-Step Demo Runner

With the backend running on `http://127.0.0.1:8000`, execute:

```powershell
.\backend\.venv\Scripts\python.exe docs\run_demo_scenario.py
```

Every assertion checks live persisted backend records and prints step-by-step output covering all 7 demo steps without dummy UI values.

