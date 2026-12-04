# FinBridge AI

**Integrated Real-Time FinTech Ecosystem & Business Automation Platform**

FinBridge AI is a full-stack FinTech application designed for individuals and small businesses (`owner`, `manager`, `staff`, and platform `admin` roles). It unifies five financial modules—**Digital Payments Sandbox**, **Financial Management**, **Expense Tracking**, **Business Automation**, and **Financial Inclusion**—with real-time WebSocket event streaming and local, privacy-preserving Scikit-learn AI analytics across both Web and Mobile apps.

> **Academic & Responsible Scope**: All digital payments use an isolated sandbox simulator (`is_sandbox=True`) with HMAC-signed webhooks and integer minor units (`INR` paise). FinBridge AI does not store UPI PINs, OTPs, CVVs, or real bank credentials, never sends personal records to external AI services, and never makes automated credit, lending, or investment decisions.

---

## Repository Structure

```text
FinBridge-AI/
├── backend/              # FastAPI REST & WebSocket API, SQLAlchemy 2.0, Alembic migrations, Pytest
├── web/                  # React 18 + TypeScript + Vite FinTech dashboard + Vitest suite
├── mobile/               # Expo React Native + TypeScript mobile app + Vitest suite
├── data_generator/       # Configurable synthetic financial event stream generator (CLI)
├── ai_engine/            # Pandas/NumPy/Scikit-learn preprocessing pipeline & trained models
├── docs/                 # Complete B.Tech Major Project documentation & test reports
├── docker-compose.yml    # Local PostgreSQL 16 Docker configuration
├── .env.example          # Root environment template
└── .gitignore
```

---

## Quick Start

Detailed step-by-step instructions are in [docs/SETUP_AND_RUN_GUIDE.md](docs/SETUP_AND_RUN_GUIDE.md).

### 1. Environment Configuration
```powershell
Copy-Item .env.example .env
Copy-Item backend\.env.example backend\.env
Copy-Item web\.env.example web\.env
Copy-Item mobile\.env.example mobile\.env
```
Set `JWT_SECRET_KEY`, `PAYMENT_WEBHOOK_SECRET`, and `DATABASE_URL` inside `backend/.env` before starting the backend.

### 2. Start Database & Run Migrations
```powershell
docker compose up -d postgres
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m alembic upgrade head
```

### 3. Run Backend, Web & Mobile
```powershell
# Terminal 1 — FastAPI API (http://127.0.0.1:8000 | Swagger: /docs)
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# Terminal 2 — React Web App (http://localhost:5173)
cd web
npm install
npm run dev -- --port 5173

# Terminal 3 — Expo Mobile App
cd mobile
npm install
npx expo start
```

### 4. Stream Synthetic Events (Optional Live Demo Feed)
```powershell
.\backend\.venv\Scripts\python.exe -m data_generator.runner `
  --user-id <USER_UUID> `
  --interval 2.0 `
  --max-events 10 `
  --token <JWT_ACCESS_TOKEN>
```

---

## Automated Verification Suites

| Stack | Command | Latest Observed Result |
|---|---|---|
| **Backend** | `cd backend; .\.venv\Scripts\python.exe -m pytest -q` | **39 passed** |
| **Web** | `cd web; npm run typecheck; npm test; npm run build` | **5 files, 11 tests passed** + Vite build clean |
| **Mobile** | `cd mobile; npm run typecheck; npm test` | **6 files, 12 tests passed** |

Run the 7-step end-to-end live demo scenario against the running backend:
```powershell
.\backend\.venv\Scripts\python.exe docs\run_demo_scenario.py
```

---

## Documentation Index (`/docs` & Root Guides)

- **[GitHub Private Setup Guide](GITHUB_SETUP.md)** — Initialize Git safely, verify `.gitignore`, check for secrets, and push to private `FinBridge-AI`.
- **[Zero-Cost Deployment Guide](DEPLOYMENT.md)** — Production deployment on **Supabase** (PostgreSQL), **Render** (FastAPI), **Cloudflare Pages** (React/Vite), and **Expo EAS** (Mobile) with free-tier caveats.
- **[B.Tech Major Project Report (24 Sections)](docs/BTECH_PROJECT_REPORT.md)** — Abstract, architecture, DFD, ER diagram across all 23 tables, API catalog, AI/ML metrics, test results, limitations, and references.
- **[Setup, Database, Generator & Test Guide](docs/SETUP_AND_RUN_GUIDE.md)** — Complete local installation, Docker PostgreSQL, Alembic, backend/web/mobile startup, synthetic event streaming, and test commands.
- **[Live Demo Script & 7-Step Scenario](docs/DEMO_SCRIPT_AND_SCENARIO.md)** — Presentation script paired with [docs/run_demo_scenario.py](docs/run_demo_scenario.py).
- **[Security Review & Phase 7 Test Report](docs/phase7-security-and-test-report.md)** — 12-point security review, fixed issues, complete test table (`62` passing tests), and documented limitations.
- **Phase Design Notes**: [Phase 1](docs/phase1-foundation.md) · [Phase 2](docs/phase2-auth-rbac.md) · [Phase 3](docs/phase3-financial-modules.md) · [Phase 4](docs/phase4-realtime-events.md) · [Phase 5](docs/phase5-ai-ml.md) · [Phase 6](docs/phase6-integration.md)
