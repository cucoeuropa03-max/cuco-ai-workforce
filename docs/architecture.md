# Architecture

## Overview

CUCO AI Workforce follows **Clean Architecture** with a strict layering rule:

```
Controller (FastAPI endpoint)
        ↓
Service (business logic)
        ↓
Repository (persistence logic)
        ↓
Database (SQLite now, PostgreSQL later)
```

Controllers never touch the database directly. This keeps future integrations
(Miravia, AliExpress, Odoo, WeKnora, Cumora, DingTalk) and AI-agent logic
pluggable without breaking the core.

## Components

| Layer       | Location            | Responsibility                              |
|-------------|---------------------|---------------------------------------------|
| Frontend    | `frontend/`         | Next.js 15 UI (App Router, Tailwind)        |
| Controllers | `backend/app/api/`  | HTTP endpoints, request validation          |
| Services    | `backend/app/services/` | Business logic                           |
| Repositories| `backend/app/repositories/` | Persistence access                 |
| Models      | `backend/app/models/` | ORM models (business models — Phase 1+)  |
| Schemas     | `backend/app/schemas/` | Pydantic request/response models          |
| Providers   | `backend/app/providers/` | External/AI providers (future)           |
| Agents      | `backend/app/agents/` | AI-agent logic (future)                    |
| Integrations| `backend/app/integrations/` | Third-party connectors (future)        |
| Audit       | `backend/app/audit/` | Audit trail (future)                       |

## Database

- **Engine:** SQLite (Phase 0), PostgreSQL-ready (SQLAlchemy 2 + Alembic).
- **Migrations:** Alembic (`backend/migrations/`).
- **Foundation model:** `BaseModel` provides `id`, `created_at`, `updated_at`,
  `deleted_at` (soft delete) and `version` (optimistic concurrency) to every
  future business model.

## Configuration

All configuration is read from environment variables / `.env` via
`app/core/config.py` (Pydantic Settings). See `.env.example`.

## Logging

Structured JSON logs (one JSON object per line) with fields:
`timestamp`, `request_id`, `user`, `action`, `entity`, `entity_id`, `status`,
`message`. Written to `logs/backend.jsonl` and stdout.
