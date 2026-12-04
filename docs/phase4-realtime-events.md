# Phase 4 — Real-Time Data Ingestion & Event Processing

## Architecture Overview
- **Three Data Sources**:
  1. **Synthetic Generator** (`data_generator/generator.py`, `data_generator/runner.py`) streaming `EventEnvelope v1` payloads to `POST /api/v1/events/ingest`.
  2. **Payment Sandbox Webhooks** (`POST /api/v1/webhooks/payments/{provider}`) with HMAC-SHA256 verification (`X-Webhook-Signature` / `X-Razorpay-Signature`).
  3. **User-Generated Records** (`income.created`, `expense.created`, `sale.created`, `payment.captured`) persisted to `financial_events` and broadcast live.
- **Event Inbox & Idempotency**:
  - `financial_events` table (`0004_phase4_events_inbox.py`) enforces `UNIQUE(source, external_event_id)` and tracks `received` -> `processed` | `failed`, with safe retry via `POST /api/v1/events/{id}/retry`.
- **Authorized WebSockets**:
  - Clients exchange Bearer JWT for a 30-second single-use ticket (`POST /api/v1/auth/ws-ticket`) and connect to `/api/v1/ws/transactions` or `/api/v1/ws/dashboard`.
  - Server pushes only minimal trigger metadata to the owning user or active organization members.
  - Web and Mobile clients auto-refresh financial summaries, expenses, and transactions on incoming events and reconnect with bounded exponential backoff.

