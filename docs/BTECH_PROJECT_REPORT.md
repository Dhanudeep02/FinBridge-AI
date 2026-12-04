# FinBridge AI — Integrated Real-Time FinTech Ecosystem for Individuals and Small Businesses

**B.Tech Major Project Documentation Report**

> **Notice on Data & Scope**: FinBridge AI is an academic FinTech platform using a local zero-cost payment sandbox, synthetic data streaming, and local open-source Scikit-learn analytics. It does not connect to live bank accounts, store real UPI/PIN/OTP/CVV credentials, process real money, or issue automated credit/lending decisions.

---

## 1. Project Abstract

Micro-enterprises, kirana merchants, freelancers, and everyday households in emerging economies frequently manage personal cash flows and small business operations using fragmented spreadsheets, manual notebooks, or disconnected consumer payment apps. **FinBridge AI** addresses this gap with a unified, security-conscious, real-time financial platform spanning a **FastAPI + SQLAlchemy + PostgreSQL/Alembic** backend, a **React + TypeScript + Vite** responsive FinTech dashboard, an **Expo React Native** mobile companion application, a real-time event-processing pipeline, and an explainable local machine learning engine built with **Pandas, NumPy, and Scikit-learn**.

The system integrates five core modules under strict personal and organization-level role-based access control (RBAC): **Digital Payments Sandbox**, **Financial Management**, **Expense Tracking**, **Business Automation**, and **Financial Inclusion** (with English, Hindi, and Telugu guidance). All monetary quantities are persisted using integer minor units (`INR` paise), live updates propagate via single-use ticket-authenticated WebSockets, and local ML models assist users with category classification, statistical outlier review, expense forecasting, cash-flow projection, and inventory restock insights—always gating insufficient histories cleanly rather than fabricating predictions.

---

## 2. Introduction

Financial visibility is equally critical for salaried individuals managing household budgets and small shop owners tracking daily sales, inventory turnover, and supplier expenses. While enterprise ERP suites are costly and complex, standalone consumer expense trackers lack multi-user organization isolation, staff role separation, inventory/invoice records, real-time streaming ingestion, and localized literacy aids.

FinBridge AI bridges personal finance and small-business operations within one architecture. Both Web and Mobile clients communicate with the same versioned REST (`POST/GET/PUT/PATCH/DELETE /api/v1/*`) and WebSocket (`/api/v1/ws/dashboard`, `/api/v1/ws/transactions`) backend, ensuring consistent calculations, unified auditability, and cross-platform parity.

---

## 3. Problem Statement

Individuals and small business owners face five interconnected challenges:
1. **Fragmented Ledgers**: Income, daily expenses, sales, invoices, and sandbox/digital payments sit in silos without unified transaction history or automated balance calculation.
2. **Lack of Safe Access Isolation**: Sharing business records with staff or managers using a single shared login risks exposing sensitive owner profit/loss reports or mixing personal household expenses with business funds.
3. **Delayed Visibility**: Static periodic uploads fail to show transactions, low-stock warnings, or budget threshold crossings as events occur.
4. **Opaque or Cloud-Dependent Analytics**: Sending sensitive personal spending histories to external LLM APIs creates privacy risks, while opaque models fail silently or return misleading predictions on sparse cold-start accounts.
5. **Accessibility Barriers**: Financial software often assumes fluent English accounting terminology instead of accessible navigation and simple explanations.

---

## 4. Objectives

- Design and implement a modular backend API with **Argon2id password hashing**, short-lived **JWT access tokens**, rotating **refresh tokens**, and dual **personal vs. organization RBAC** (`individual`, `owner`, `manager`, `staff`, `admin`).
- Deliver five integrated financial modules with safe integer minor-unit arithmetic (`amount_minor`): Digital Payments Sandbox, Financial Management, Expense Tracking, Business Automation, and Financial Inclusion.
- Implement an idempotent **event inbox & WebSocket streaming architecture** supporting synthetic event generators, HMAC-signed sandbox webhooks, and user-originated events.
- Build a local, privacy-preserving **Scikit-learn / Pandas / NumPy** analytics module providing explainable expense classification (with human correction feedback), statistical anomaly review (never auto-labeling fraud), time-series forecasting, cash-flow outlook, and business inventory insights.
- Deliver synchronized, responsive **Web (React + TypeScript)** and **Mobile (React Native + Expo)** interfaces handling live updates, empty states, offline draft queuing, and error recovery.

---

## 5. Existing System and Proposed System

| Dimension | Existing Disconnected Tools | Proposed System (FinBridge AI) |
|---|---|---|
| Account Model | Single-user consumer wallets OR expensive enterprise ERPs | Unified personal workspace + multi-member business organizations (`owner`, `manager`, `staff`) |
| Monetary Precision | Floating-point fields prone to rounding drift | Integer minor units (`amount_minor`, INR paise) end-to-end |
| Real-Time Updates | Manual page refresh / batch CSV imports | Idempotent event inbox + ticket-authenticated WebSockets |
| AI Analytics | External cloud APIs or uncalibrated rules | Local Scikit-learn/Pandas/NumPy models with causal evaluation metrics, uncertainty bounds, and insufficient-data gating |
| Accessibility | English-only finance jargon | Multi-language (`en`, `hi`, `te`) glossary, literacy lessons, High-Contrast & Large-Text toggles |

---

## 6. Scope of the Project

- **Included**: User registration/login/session rotation, personal & organization workspaces, all five core financial modules, event inbox with HMAC sandbox webhooks & Python synthetic stream generator, local ML classification/forecasting/anomaly/business insights, responsive React Web app, Expo Mobile app, Alembic database schema (`23` tables), and automated test suites (`pytest` + `vitest`).
- **Explicitly Excluded**: Live bank/UPI/card gateway processing, storage of UPI PINs/OTPs/CVVs/bank passwords, multi-currency FX conversion (enforced single-ledger `INR`), and automated lending/credit-scoring or investment decisions.

---

## 7. Functional Requirements

1. **Authentication & RBAC**: Register, login, refresh token rotation, logout revocation, profile & language updates, organization creation, staff/manager invitations, membership permission updates, and platform admin user/audit controls.
2. **Digital Payments Sandbox**: Create clearly marked sandbox orders (`is_sandbox=True`), verify outcomes (`captured`, `authorized`, `failed`), verify HMAC-signed webhooks, search unified `transactions`, and inspect payment summaries.
3. **Financial Management**: Record/delete income, create/update/delete monthly category budgets with utilization thresholds, compute real balance summaries, and generate monthly income/expense reports.
4. **Expense Tracking**: CRUD expenses, manage system/custom categories, filter by category/dates, view category & monthly charts, and request/correct AI category suggestions.
5. **Business Automation**: Manage product inventory (`current_stock`, `reorder_level`), stock adjustments, multi-item sales creating linked invoices and deducting inventory stock, recurring reminders, low-stock notifications, and role-gated P&L reports.
6. **Financial Inclusion**: Simple non-technical balance dashboard, budget guidance hints, literacy lessons with completion tracking, and localized glossary (`en`, `hi`, `te`).
7. **Real-Time & AI**: Idempotent event ingestion (`POST /api/v1/events/ingest`), retry failed events, authenticated WS streams, local expense classification, anomaly review, 7–90 day expense/cashflow forecasts, and business inventory insights.

---

## 8. Non-Functional Requirements

- **Security**: Argon2id password hashing, SHA-256 opaque token hashing, strict `extra="forbid"` Pydantic validation, parameterized SQLAlchemy queries, no secrets in git/source code, global sanitized HTTP 500 error handling, and security headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).
- **Data Integrity**: Idempotency keys `(source, external_event_id)` in `financial_events`; rollback-safe domain mutations; integer minor-unit storage.
- **Usability & Resilience**: Consistent FinTech typography/tokens on Web and Mobile, empty/loading/error/insufficient-data UI states, Web offline detection banner, Mobile offline expense draft queue (`expo-secure-store`).
- **Maintainability**: Modular router/service/schema/model separation per domain and documented schema migrations (`backend/migrations/versions/0001`–`0005`).

---

## 9. Technology Stack

| Layer | Technologies & Verified Package Versions |
|---|---|
| **Backend API** | Python `3.11.9`, FastAPI `>=0.115.0`, Uvicorn `>=0.32.0`, Pydantic `>=2.9.0`, Pydantic Settings `>=2.6.0` |
| **Database & ORM** | PostgreSQL `16` (Docker `postgres:16-alpine`) / SQLite (local/test), SQLAlchemy `>=2.0.35`, Alembic `>=1.13.3`, `psycopg[binary] >=3.2.3` |
| **Auth & Security** | `pwdlib[argon2] >=0.2.1` (Argon2id), `PyJWT >=2.9.0` (HS256), `hashlib` + `hmac` (SHA-256), `secrets` |
| **AI / ML Engine** | `pandas >=2.2.0`, `numpy >=1.26.0`, `scikit-learn >=1.5.0`, `joblib` |
| **Web Frontend** | React `^18.3.1`, TypeScript `^5.7.2`, React Router DOM `^6.28.0`, Vite `^6.0.3` |
| **Mobile Frontend** | React Native `0.76.5`, Expo `~52.0.0`, `expo-secure-store ~14.0.0`, TypeScript `~5.3.3` |
| **Testing & Stream** | `pytest >=8.3.3` (`8.4.2`), `httpx >=0.27.2`, `vitest ^2.1.8`, `@testing-library/react ^16.1.0`, `jsdom ^25.0.1` |

---

## 10. System Architecture

```mermaid
flowchart TB
    subgraph Clients["Client Applications"]
        WEB["Web App (React + Vite :5173)"]
        MOB["Mobile App (Expo React Native)"]
    end

    subgraph Ingestion["External & Stream Inputs"]
        GEN["Synthetic Event Generator (CLI / Python)"]
        SBX["Payment Sandbox Webhooks (HMAC-SHA256)"]
    end

    subgraph Backend["FastAPI Backend (:8000 /api/v1)"]
        AUTH["Auth, JWT & Dual-Context RBAC"]
        MODS["5 Core Modules: Payments | Finance | Expenses | Business | Inclusion"]
        INBOX["Unified Event Inbox & Idempotency Service"]
        WS["RealtimeManager (WS Tickets + Broadcast)"]
        ML["Local AI/ML Service (TF-IDF, Ridge, IsolationForest)"]
    end

    DB[("PostgreSQL / SQLAlchemy + Alembic (23 Tables)")]

    WEB <-->|HTTPS JSON + Bearer JWT| AUTH
    MOB <-->|HTTPS JSON + Bearer JWT| AUTH
    WEB <-->|WSS /ws/dashboard & /ws/transactions| WS
    MOB <-->|WSS /ws/dashboard & /ws/transactions| WS

    GEN -->|POST /events/ingest| INBOX
    SBX -->|POST /webhooks/payments/provider| INBOX

    AUTH --> MODS
    AUTH --> INBOX
    AUTH --> ML
    MODS --> INBOX
    INBOX -->|Trigger WS| WS
    MODS <--> DB
    INBOX <--> DB
    ML <--> DB
```

---

## 11. Use-Case Descriptions

| Use Case ID | Actor | Summary Flow | Preconditions & Security |
|---|---|---|---|
| UC-01 | Individual User | Registers account (`POST /auth/register`), receives JWT + refresh token, logs income & expenses, sets monthly category budget, monitors balance & AI forecast on Overview Dashboard. | Weak passwords & extra payload fields rejected (`422`); personal scope `organization_id=None`. |
| UC-02 | Business Owner | Creates organization (`POST /organizations`), adds inventory SKUs, records sale generating an invoice and stock deduction, invites staff/managers via expiring hashed invite tokens. | Caller granted `owner` membership; `operations:manage` & `members:invite` verified. |
| UC-03 | Business Staff | Accepts invitation (`POST /organizations/invitations/accept`), records POS sales/expenses for the organization, views operational workspace without access to restricted P&L tax/profit reports (`403`). | Enforced via `require_org_permission("operations:manage")` on `/business/{org_id}/reports`. |
| UC-04 | Event Producer / Sandbox Webhook | Streams synthetic transaction or signed sandbox payment webhook -> validated -> deduplicated by `(source, external_event_id)` -> canonical ledger updated -> authorized WS broadcast sent. | Bearer JWT authority verified or constant-time HMAC signature + order consistency checked. |
| UC-05 | Platform Admin | Inspects user accounts (`GET /admin/users`), activates/deactivates accounts (`PATCH /admin/users/{id}/status`, preventing self-deactivation), reviews audit logs (`GET /admin/audit-logs`). | Restricted via `require_platform_admin` (`platform_role == "admin"`). |

---

## 12. Data-Flow Diagrams

### DFD Level 0 (Context Diagram)

```mermaid
flowchart LR
    U["Individual / Business User"] <-->|Requests, Forms, Live UI| FB["FinBridge AI System"]
    S["Synthetic Stream / Sandbox Webhook"] -->|Signed Events| FB
    A["Platform Admin"] <-->|User Status & Audit Review| FB
    FB <-->|Persistent Ledger & Analytics| DB[("Relational DB")]
```

### DFD Level 1 (Transaction Ingestion to Dashboard & AI Flow)

```mermaid
flowchart TD
    INP["User Record / Synthetic Generator / Signed Webhook"] --> VAL["1.0 Validate Schema & Auth/HMAC"]
    VAL --> DEDUP["2.0 Check Event Inbox Idempotency"]
    DEDUP --> LEDGER["3.0 Update Canonical Transactions, Income, Expenses & Budgets"]
    LEDGER --> NOTIF["4.0 Check Low-Stock / Budget Thresholds -> Notifications"]
    LEDGER --> BROADCAST["5.0 Publish Minimal WS Event to Authorized Sockets"]
    LEDGER --> MLPIPE["6.0 Pandas Feature Pipeline & Scikit-learn Inference"]
    MLPIPE --> UI["7.0 Web Dashboard & Mobile Home Screens"]
    BROADCAST --> UI
```

---

## 13. Database ER Diagram (23 Implemented Tables)

```mermaid
erDiagram
    users ||--o{ refresh_tokens : holds
    users ||--o{ organization_memberships : belongs_to
    organizations ||--o{ organization_memberships : has
    organizations ||--o{ business_invitations : issues
    users ||--o{ transactions : owns
    organizations ||--o{ transactions : scopes
    transactions ||--o| payments : backs
    transactions ||--o| income_records : backs
    transactions ||--o| expenses : backs
    transactions ||--o| financial_events : created_by
    expense_categories ||--o{ expenses : categorizes
    organizations ||--o{ products : stocks
    products ||--o{ inventory_movements : tracks
    organizations ||--o{ sales : records
    organizations ||--o{ invoices : bills
    invoices ||--o{ invoice_items : contains
    users ||--o{ budgets : sets
    users ||--o{ notifications : receives
    users ||--o{ literacy_progress : tracks
    users ||--o{ recurring_expense_reminders : schedules
    users ||--o{ model_predictions : logs
    users ||--o{ audit_logs : audited_as
```

All 23 database tables managed via Alembic (`0001_phase1_foundation` -> `0005_phase5_ai_predictions`): `users`, `refresh_tokens`, `organizations`, `organization_memberships`, `business_invitations`, `audit_logs`, `system_metadata`, `transactions`, `payments`, `income_records`, `budgets`, `expense_categories`, `expenses`, `products`, `inventory_movements`, `sales`, `invoices`, `invoice_items`, `recurring_expense_reminders`, `notifications`, `literacy_progress`, `financial_events`, and `model_predictions`.

---

## 14. API Documentation (`/api/v1`)

All private endpoints enforce `Authorization: Bearer <access_token>`. Schema details are also served interactively at `/docs` (OpenAPI 3) and `/redoc`.

| Domain | Endpoints | Auth / Permission |
|---|---|---|
| **Health** | `GET /`, `GET /api/v1/health`, `GET /api/v1/health/ready` | Public |
| **Auth & Users** | `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me`, `GET/PUT /users/profile`, `PUT /users/language` | Public (`register`/`login`/`refresh`) & Bearer User |
| **Organizations & Admin** | `GET/POST /organizations`, `GET/PUT /organizations/{org_id}`, `GET/POST /organizations/{org_id}/invitations`, `DELETE /organizations/{org_id}/invitations/{id}`, `GET /organizations/invitations/mine`, `POST /organizations/invitations/accept`, `GET /organizations/{org_id}/members`, `PUT/DELETE /organizations/{org_id}/members/{id}`, `GET /organizations/{org_id}/staff-workspace`, `GET /organizations/{org_id}/management-summary`; `GET /admin/users`, `PATCH /admin/users/{id}/status`, `POST /admin/organizations/{id}/members`, `GET /admin/audit-logs` | Org RBAC (`org:read`, `org:update`, `members:*`, `operations:manage`) & Platform `admin` |
| **Digital Payments & Webhooks** | `POST /payments/create-order`, `POST /payments/{id}/verify`, `GET /payments/history`, `GET /payments/summary`, `GET /payments/transactions`, `GET /payments/{id}`; `POST /webhooks/payments/{provider}` | Bearer User / Org scope; HMAC-SHA256 signature on webhooks |
| **Finance Management** | `GET/POST /finance/income`, `DELETE /finance/income/{id}`, `GET/POST /finance/budgets`, `PUT/DELETE /finance/budgets/{id}`, `GET /finance/summary`, `GET /finance/reports` | Bearer User / `resolve_finance_scope` |
| **Expenses** | `GET/POST /expenses/categories`, `GET/POST /expenses`, `GET/PUT/DELETE /expenses/{id}`, `GET /expenses/analytics` | Bearer User / `resolve_finance_scope` |
| **Business Automation** | `GET/POST /business/{org_id}/products`, `POST /business/{org_id}/products/{id}/adjust-stock`, `GET/POST /business/{org_id}/sales`, `GET/POST /business/{org_id}/invoices`, `PATCH /business/{org_id}/invoices/{id}/status`, `GET /business/{org_id}/dashboard`, `GET /business/{org_id}/reports`, `GET/POST /business/reminders`, `POST /business/reminders/check-due`, `DELETE /business/reminders/{id}` | Org `operations:record` / `operations:manage` |
| **Inclusion & Notifications** | `GET /inclusion/simple-dashboard`, `GET /inclusion/budget-guidance`, `GET /inclusion/lessons`, `POST /inclusion/lessons/{slug}/complete`, `GET /inclusion/glossary`, `GET /notifications`, `PATCH /notifications/{id}/read`, `POST /notifications/read-all` | Bearer User |
| **Events & Realtime** | `POST /events/ingest`, `GET /events/history`, `POST /events/{id}/retry`, `POST /auth/ws-ticket`, `WS /ws/dashboard`, `WS /ws/transactions` | Bearer User + Single-use WS Ticket |
| **AI / ML Insights** | `GET /ai/model-status`, `POST /ai/classify-expense`, `POST /ai/expenses/{id}/feedback`, `GET /ai/anomaly-alerts`, `GET /ai/expense-forecast`, `GET /ai/cashflow-forecast`, `GET /ai/business-insights/{organization_id}` | Bearer User / `resolve_finance_scope` |

---

## 15. Module Descriptions

- **Module 1 — Digital Payments** (`backend/app/modules/payments`, `PaymentsPage`, `TransactionsPage`, `PaymentsScreen`, `TransactionsScreen`): Simulates payment orders through a `PaymentSandboxProvider` interface, tags all orders `is_sandbox=True`, indexes canonical `transactions`, and supports search/type/source filtering.
- **Module 2 — Financial Management** (`backend/app/modules/finance`, `FinancePage`, `DashboardPage`, `ReportsPage`, `FinanceScreen`, `HomeScreen`): Records income sources, sets monthly category budgets with threshold alerts (`ok`, `warning`, `exceeded`), computes aggregate net balances from recorded tables, and exports CSV reports.
- **Module 3 — Expense Tracking** (`backend/app/modules/expenses`, `ExpensesPage`, `ExpensesScreen`): Full expense CRUD, custom category creation, date/category filters, analytics charts, inline AI category prediction, and Mobile offline queue fallback.
- **Module 4 — Business Automation** (`backend/app/modules/business`, `BusinessPage`, `BusinessScreen`): Product catalog and stock movements, automated low-stock alerts, multi-item POS sales with atomic invoice generation, recurring expense reminders, and manager/owner P&L reporting.
- **Module 5 — Financial Inclusion** (`backend/app/modules/inclusion`, `InclusionPage`, `InclusionScreen`): Beginner-friendly summary, rule-based 50/30/20 guidance, multilingual (`en`/`hi`/`te`) financial literacy lessons with completion tracking, and searchable glossary.

---

## 16. AI/ML Methodology & Observed Evaluation Metrics

All ML inference executes locally inside `ai_engine/` and `backend/app/modules/ai/` using Pandas, NumPy, and Scikit-learn (zero personal data sent externally):

1. **Expense Classification**: TF-IDF unigram/bigram pipeline + `LogisticRegression` trained on `300` synthetic samples (`100` held-out test samples) across 8 categories (`Business Supplies`, `Education`, `Food`, `Healthcare`, `Rent`, `Shopping`, `Transport`, `Utilities`), with keyword fallback and user feedback logging (`POST /ai/expenses/{id}/feedback`).
   - Observed synthetic test metrics (`ai_engine/models/model_registry.json`): Accuracy `1.0`, Macro-F1 `1.0`.
2. **Unusual Spending / Anomaly Review**: Per-category statistical z-score + `IsolationForest` trained on `84` synthetic days and tested on `36` days (`precision: 0.5`, `recall: 1.0`, `f1: 0.6667`). Requires `>= 5` expense records (`insufficient_data=True` otherwise) and flags items as `review_recommended` without ever labeling fraud.
3. **Expense & Cash-Flow Forecasting**: Causal lag & rolling-window `Ridge` regressor trained with 4-split `TimeSeriesSplit` (`cv_splits: 4`, avoiding future leakage).
   - Observed synthetic CV metrics: Ridge `MAE = 17,715.69` minor units (`₹177.16`) vs. naive 7-day moving average baseline `MAE = 19,955.97` minor units (`₹199.56`), with `RMSE = 38,439.25` minor units.
   - Requires `>= 14` calendar days for ML/statistical projection (`insufficient_data=True` otherwise) and surfaces prediction range intervals + responsible AI disclaimers.
4. **Business Insights**: Aggregates sales, COGS, daily consumption velocity, and days-until-stockout restock recommendations for organizations.

---

## 17. Security and Privacy Measures

Covered in full in [phase7-security-and-test-report.md](file:///e:/FinBridge-AI/docs/phase7-security-and-test-report.md): Argon2id password hashing, HS256 JWT + rotating SHA-256 refresh tokens, strict organization RBAC isolation, single-currency (`INR`) validation, SQL injection resistance via ORM parameterization, HMAC webhook signature & order tampering verification, idempotent duplicate event protection, sanitized global exceptions, security response headers, CSV formula-injection neutralization, and non-sensitive audit logging.

---

## 18. Testing Methodology

- **Backend Integration & Unit Testing (`Pytest` + FastAPI `TestClient`)**: Each test runs against an isolated in-memory SQLite relational schema seeded fresh per test via SQLAlchemy `Base.metadata.create_all()` with ephemeral test secrets.
- **Web Frontend Testing (`Vitest` + React Testing Library + `jsdom`)**: Component, routing, RBAC guard, WebSocket mock reconnect, offline event simulation, and complete multi-page user journeys verified alongside `tsc --noEmit` and `vite build`.
- **Mobile Testing (`Vitest` + `tsc --noEmit`)**: API clients, `expo-secure-store` mocked persistence, WebSocket ticket handshake/reconnect, and offline queue flush/recovery logic tested under strict TypeScript.

---

## 19. Test Results

Observed across the final Phase 7 post-edit verification run:
- **Backend (`pytest -q`)**: **39 passed, 0 failed** in `8.30s` across 12 test modules (`test_health`, `test_config`, `test_auth`, `test_rbac_organizations`, `test_payments`, `test_finance_and_expenses`, `test_business_and_notifications`, `test_inclusion`, `test_events_and_realtime`, `test_synthetic_generator`, `test_ai_ml`, `test_security_and_edge_cases`).
- **Web (`tsc --noEmit`, `vitest run`, `vite build`)**: **5 test files, 11 tests passed, 0 failed** in `5.56s`; production bundle compiled (`65 modules`).
- **Mobile (`tsc --noEmit`, `vitest run`)**: **6 test files, 12 tests passed, 0 failed** in `1.03s`.
- **Live Stack Verification**: Confirmed live `http://127.0.0.1:8000/api/v1/health` (`status: ok`), `http://localhost:5173/` (`HTTP 200`), seeded login, finance report aggregation, transaction listing, and AI forecast gating.

---

## 20. Screenshots of the Working Application

In accordance with project integrity rules, no synthetic or edited screenshots are included. All implemented screens are live-runnable locally using the instructions in [SETUP_AND_RUN_GUIDE.md](file:///e:/FinBridge-AI/docs/SETUP_AND_RUN_GUIDE.md):
- **Web Dashboard & Modules**: `http://localhost:5173/` (`/dashboard`, `/payments`, `/finance`, `/expenses`, `/business`, `/inclusion`, `/ai-insights`, `/transactions`, `/reports`, `/profile`, `/settings`).
- **Interactive API Docs (Swagger UI)**: `http://localhost:8000/docs`.
- **Mobile Companion Tabs**: Expo Go / Web (`Overview`, `Txns`, `Pay`, `Finance`, `Expenses`, `Business`, `Guide`, `AI`, `Profile`).

---

## 21. Limitations

1. Trained ML metrics (`1.0` classifier accuracy, Ridge MAE improvements) are evaluated on synthetic transaction templates; unseen merchant descriptions require human review via the UI feedback workflow.
2. In-memory WebSocket ticket & connection registry assumes a single FastAPI worker process (multi-worker scale requires Redis pub/sub).
3. Single-ledger `INR` enforcement excludes foreign-exchange transactions.
4. No application-layer IP/account rate-limiting middleware is configured.
5. Local Windows sandbox verification executed Mobile tests via Vitest + `tsc` without launching a physical device Expo Go UI session.

---

## 22. Future Enhancements

- Redis-backed WebSocket pub/sub and rate-limiting middleware for multi-instance deployment.
- Multi-currency FX ledger support with historical exchange-rate snapshots.
- HttpOnly + SameSite cookie auth flow for hardened browser deployments.
- Incremental online retraining pipeline incorporating verified user category corrections (`expenses.user_corrected`).
- Native Android/iOS Detox or Maestro UI end-to-end test automation alongside Expo EAS builds.

---

## 23. Conclusion

FinBridge AI successfully demonstrates an integrated, full-stack financial management and business automation platform built exclusively with free and open-source tools. By combining strong domain isolation, real-time idempotent event streaming, localized financial literacy content, explainable local ML analytics, and synchronized Web/Mobile clients backed by `62` passing automated tests, the project fulfills all B.Tech Major Project architectural, functional, security, and documentation goals.

---

## 24. References

1. FastAPI Documentation — https://fastapi.tiangolo.com/
2. SQLAlchemy 2.0 ORM Documentation — https://docs.sqlalchemy.org/
3. Alembic Database Migrations — https://alembic.sqlalchemy.org/
4. OWASP Password Storage & JWT Cheat Sheets (Argon2id / Token Rotation) — https://cheatsheetseries.owasp.org/
5. Scikit-learn User Guide (`TfidfVectorizer`, `LogisticRegression`, `IsolationForest`, `Ridge`, `TimeSeriesSplit`) — https://scikit-learn.org/stable/user_guide.html
6. React 18 & React Router 6 Documentation — https://react.dev/
7. Expo & `expo-secure-store` Documentation — https://docs.expo.dev/

