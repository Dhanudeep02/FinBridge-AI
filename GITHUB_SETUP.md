# FinBridge AI — Private GitHub Repository Setup Guide

Follow this guide to initialize Git safely, verify that **no secrets or local caches** are staged, and push FinBridge AI to a **Private** GitHub repository named `FinBridge-AI`.

> **Security Rule**: Always keep this repository **Private**. Never commit `.env` files, database files (`*.db`, `*.sqlite`), `.venv/`, `node_modules/`, or real credentials.

---

## 1. Pre-Push Safety Checklist

Verify `.gitignore` excludes all local-only files while preserving `.env.example` templates:

- **Excluded**: `.env`, `backend/.env`, `web/.env`, `mobile/.env`, `backend/.venv/`, `node_modules/`, `web/dist/`, `*.db` (`backend/finbridge_dev.db`), `__pycache__/`, `.pytest_cache/`, `.expo/`, `*.log`, `*.pem`, `*.key`.
- **Included Templates**: `.env.example`, `backend/.env.example`, `web/.env.example`, `mobile/.env.example`.

---

## 2. Create the Private Repository on GitHub

1. Sign in to GitHub (`https://github.com/new`).
2. Set **Repository name**: `FinBridge-AI`.
3. Select **Visibility**: **Private** (do **not** choose Public).
4. Leave **Add a README**, **.gitignore**, and **license** unchecked (they already exist locally).
5. Click **Create repository**.

---

## 3. Initialize Git & Inspect Tracked Files Locally

Run these commands from `E:\FinBridge-AI`:

```powershell
cd E:\FinBridge-AI

# Initialize local git repo on main branch (if not already initialized)
git init -b main

# Preview all files that Git will track (verify NO .env, .db, .venv, or node_modules appear)
git status
```

Optional double-check for ignored files:
```powershell
git check-ignore -v backend\.env web\.env mobile\.env backend\finbridge_dev.db backend\.venv web\node_modules
```

---

## 4. Commit & Push After Verification

Once you have reviewed `git status` and confirmed only clean source files, configs, models, and docs are listed:

```powershell
git add .
git status

# Create initial commit
git commit -m "Initial private submission: FinBridge AI full-stack platform"

# Link your private GitHub repository (replace <YOUR_GITHUB_USERNAME>)
git remote add origin https://github.com/<YOUR_GITHUB_USERNAME>/FinBridge-AI.git

# Push main branch (authenticate via GitHub CLI / HTTPS credential manager or SSH)
git push -u origin main
```

If using GitHub CLI (`gh`):
```powershell
gh auth status
gh repo create FinBridge-AI --private --source=. --remote=origin --push
```

