# Phase 6: Integrated Web & Mobile FinTech Applications

FinBridge AI connects the React + TypeScript Web Dashboard and the Expo React Native Mobile App to the same FastAPI backend, enforcing identical JWT authentication, organization-scoped RBAC permissions, real-time WebSocket updates, and safe integer minor-unit (`INR`) financial reporting.

## 1. Web Application Navigation & Feature Parity

The Web shell (`web/src/layouts/MainLayout.tsx` and `web/src/components/layout/Sidebar.tsx`) provides responsive sidebar navigation across all financial, operational, and administrative workflows:

- **Overview Dashboard (`/`, `/dashboard`)** (`web/src/pages/DashboardPage.tsx`):
  - Calculated KPI cards: Total Recorded Income, Total Recorded Expenses, Available Balance, and Budgets at Risk.
  - Monthly financial trends bar chart (`MonthlyBarChart`), AI Expense Forecast & Anomaly Review card (explicitly displaying `Insufficient Data` when thresholds are unmet), Budget Utilization progress bars, Expense Breakdown by Category, and Recent Transactions list.
- **Digital Payments (`/payments`)**: Payment sandbox initiation, verification, search, and sandbox ledger.
- **Financial Management (`/finance`)**: Income recording, Budget creation/monitoring, and net summary.
- **Expense Tracking (`/expenses`)**: Add/edit/delete expenses, custom categories, date filters, monthly charts, and inline AI category classification suggestions.
- **Business Automation (`/business`)**: Organization-scoped sales, invoices, inventory stock levels, and recurring reminders.
- **Financial Inclusion (`/inclusion`)**: Multilingual (`en`, `hi`, `te`) simple dashboard, budget guidance, literacy lessons, and financial glossary.
- **AI Insights (`/ai-insights`)**: Local Scikit-learn / Pandas / NumPy expense classification with human feedback corrections, anomaly review queue, 30-day expense forecast, cash-flow outlook, and business insights.
- **Transaction History (`/transactions`)** (`web/src/pages/TransactionsPage.tsx`): Searchable unified ledger across `user`, `sandbox`, and `synthetic` sources with transaction type and source filtering.
- **Reports (`/reports`)** (`web/src/pages/ReportsPage.tsx`): Month/year calculated financial reports, income-by-source & expense-by-category summaries, organization P&L (for authorized roles), and CSV export.
- **User Profile (`/profile`)** & **Settings (`/settings`)** (`web/src/pages/SettingsPage.tsx`): Profile management, workspace switcher, language selection, High-Contrast Mode, Larger Readable Typography, and network/WebSocket diagnostics.
- **Administration (`/admin`)**: Restricted to `platform_role === "admin"`.

## 2. Mobile Application Feature Parity

The Expo Mobile App (`mobile/src/App.tsx`) mirrors all core Web workflows in responsive touch cards:

- **Login & Registration** (`AuthScreen`) with `expo-secure-store` token persistence.
- **Home Dashboard** (`HomeScreen`): Available Net Balance, Total Income/Expenses, quick-action shortcuts (`+ Income`, `+ Expense`, `History`, `AI`), 30-day AI Expense Outlook, Budget Progress, Recent Transactions, and queued offline draft sync banner.
- **Txns / Transaction History** (`TransactionsScreen`): Search, transaction type filter chips, source tags (`user` / `sandbox` / `synthetic`), and live WebSocket updates.
- **Pay** (`PaymentsScreen`), **Finance / Budgets** (`FinanceScreen`), **Expenses** (`ExpensesScreen` with offline fallback queue + AI category helper), **Business** (`BusinessScreen`), **Guide** (`InclusionScreen`), **AI** (`AiInsightsScreen`), and **Profile & Settings** (`ProfileScreen` with WS & API diagnostics).

## 3. Real-Time Updates & Offline Handling

- **Real-Time Sync**: Both Web (`RealtimeContext`) and Mobile (`useRealtime`) exchange an authenticated short-lived ticket via `POST /auth/ws-ticket` before opening `/ws/dashboard?ticket=...`, reconnecting safely with backoff and triggering state refreshes when `eventVersion` increments.
- **Web Offline Detection**: `useOnlineStatus()` surfaces an explicit offline banner in `MainLayout` and connection state in `Header` / `SettingsPage`.
- **Mobile Offline Draft Queue**: `mobile/src/services/offlineQueue.ts` persists failed/offline expense drafts cleanly in `expo-secure-store` and lets users sync queued items once connectivity returns (`flushOfflineQueue`), retaining any item whose upload fails for retry without silent data loss.

## 4. Data Integrity Rules

- No static or hardcoded fake financial figures are shown on production screens; empty or cold-start states explicitly show recorded `₹0.00` totals or `Insufficient Data` guidance.
- All monetary quantities are persisted and transferred in integer minor units (paise) and formatted consistently (`₹X.XX`).

