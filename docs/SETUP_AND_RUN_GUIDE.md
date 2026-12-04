# FinBridge AI — Local Installation, Startup, Generator & Test Guide

## 1. Local Installation Guide

### Prerequisites
- **Python**: `3.11+` (`python --version`)
- **Node.js & npm**: Node `20+` LTS (`node --version`, `npm --version`)
- **PostgreSQL 16** (either via Docker Desktop + `docker-compose.yml` or local PostgreSQL server)
- **Mobile Testing (Optional)**: Expo Go app on Android/iOS or Android Emulator / iOS Simulator

### Clone & Environment Templates
Never store real passwords, JWT secrets, or webhook secrets in source code. Copy the provided `.env.example` templates locally:

```powershell
# 1. Root template (for Docker Compose PostgreSQL)
Copy-Item .env.example .env

# 2. Backend template
Copy-Item backend\.env.example backend\.env

# 3. Web & Mobile optional API URL templates
Copy-Item web\.env.example web\.env
Copy-Item mobile\.env.example mobile\.env
```

Generate a strong local secret for `JWT_SECRET_KEY` and `PAYMENT_WEBHOOK_SECRET` inside `backend/.env`:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

---

## 2. Database Setup Guide

### Option A: PostgreSQL 16 via Docker Compose (Recommended)
1. Set `POSTGRES_PASSWORD` inside root `.env`.
2. Start PostgreSQL:
   ```powershell
   docker compose up -d postgres
   ```
3. Configure `backend/.env` `DATABASE_URL`:
   ```text
   DATABASE_URL=postgresql+psycopg://finbridge_user:<YOUR_PASSWORD>@localhost:5432/finbridge_ai
   ```

### Option B: Local SQLite Development Fallback
For single-machine academic testing without PostgreSQL:
```text
DATABASE_URL=sqlite:///./finbridge_dev.db
```

### Apply Alembic Schema Migrations
```powershell
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
```

This creates all 23 schema tables (`0001_phase1_foundation` through `0005_phase5_ai_predictions`).

---

## 3. Backend Startup Guide

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Apply migrations
alembic upgrade head

# (Optional) Train / refresh local Scikit-learn models from synthetic data
cd ..
.\backend\.venv\Scripts\python.exe -m ai_engine.models.train_and_evaluate

# Start FastAPI backend
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- Health Endpoint: `http://127.0.0.1:8000/api/v1/health`
- Interactive OpenAPI Docs: `http://127.0.0.1:8000/docs`

---

## 4. Web Startup Guide

```powershell
cd web
npm install
npm run dev -- --port 5173
```

- Web URL: `http://localhost:5173/`
- Production Build Verification: `npm run build`

---

## 5. Mobile Startup Guide

```powershell
cd mobile
npm install
npx expo start
```

- Update `mobile/.env` (`EXPO_PUBLIC_API_BASE_URL`):
  - **Android Emulator**: `http://10.0.2.2:8000/api/v1`
  - **Physical Phone on Wi-Fi/LAN**: `http://<YOUR_PC_LAN_IP>:8000/api/v1` (ensure backend binds `--host 0.0.0.0 --port 8000`)
  - **Expo Web Preview**: `http://localhost:8000/api/v1`

---

## 6. Synthetic Event Generator Guide

`data_generator/runner.py` streams synthetic personal and business income/expense events to `POST /api/v1/events/ingest`, triggering live WebSocket updates across connected Web & Mobile dashboards.

```powershell
# 1. Authenticate and grab an access token + user_id (or pass via environment variables)
# 2. Stream 10 synthetic events spaced 1.5s apart:
.\backend\.venv\Scripts\python.exe -m data_generator.runner `
  --user-id <USER_UUID> `
  --org-id <OPTIONAL_ORG_UUID> `
  --interval 1.5 `
  --max-events 10 `
  --token <JWT_ACCESS_TOKEN>
```

- Press `Ctrl+C` (or send `SIGINT`/`SIGTERM`) at any time for graceful interruptible shutdown.

---

## 7. Test Execution Guide

### Backend (`pytest`)
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

### Web (`tsc`, `vitest`, `vite build`)
```powershell
cd web
npm run typecheck
npm test
npm run build
```

### Mobile (`tsc`, `vitest`)
```powershell
cd mobile
npm run typecheck
npm test
```

