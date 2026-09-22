# CUCO AI Workforce

AI 员工工作台 for **CUCO EUROPA S.L.** — an AI-employee workbench that will
orchestrate AI employees across business functions (cases, approvals, tasks,
knowledge, learning) and integrate with external systems.

> **Current status: Phase 3 — Approval Center & Governance Engine.** The system
> has a Case → Task → Audit Log workflow, an AI-employee organization, and an
> approval/governance layer under `/api/v1/*`. No AI reasoning engines or
> third-party integrations yet. See [CLAUDE.md](CLAUDE.md) for governance rules.

---

## Project Purpose

CUCO AI Workforce is the operating platform for CUCO EUROPA's AI workforce. It
will eventually:

- Manage **AI employees** and assign them to business functions.
- Handle **cases**, **approvals**, **tasks**, **knowledge** and **learning**.
- Integrate with external systems (Miravia, AliExpress, Odoo, WeKnora, Cumora,
  DingTalk) — **only after explicit approval**, and always with human
  confirmation for any real-world side effect.

## Architecture

The project follows **Clean Architecture**:

```
Controller (FastAPI endpoint) → Service (business logic) → Repository (persistence) → Database
```

- Controllers never access the database directly.
- Services contain business logic; repositories contain persistence logic.
- SQLite today, PostgreSQL-ready (SQLAlchemy 2 + Alembic).

See [docs/architecture.md](docs/architecture.md) for details.

## Tech Stack

| Layer    | Technology                                          |
|----------|-----------------------------------------------------|
| Frontend | Next.js 15 · TypeScript · Tailwind CSS · App Router |
| Backend  | Python 3.12 · FastAPI · SQLAlchemy 2 · Alembic · Pydantic 2 |
| Database | SQLite (PostgreSQL-ready)                           |

## Languages

The UI is trilingual — **中文 (zh) · Español (es) · English (en)**:

- **Default:** Chinese (`zh`), falling back to the browser's `Accept-Language`
  for first-time visitors.
- **Switching:** the language selector in the top bar persists the choice in a
  `locale` cookie.
- Translation strings live in [`frontend/messages/`](frontend/messages/) and are
  wired through [`frontend/lib/i18n/`](frontend/lib/i18n/).

## Case Management Engine (Phase 1)

The core workflow is **Case → Task → Audit Log**:

- **Cases** — every event (return, refund, dispute, knowledge) becomes a case
  with a status pipeline (`NEW → CLASSIFIED → ASSIGNED → … → CLOSED/REJECTED`),
  risk levels (L1–L5), priorities and platforms.
- **Tasks** — work items attached to a case, with their own status flow.
- **Audit Log** — every case/task change is recorded as immutable history.

API: `POST/GET /api/v1/cases`, `PUT /api/v1/cases/{id}`,
`POST /api/v1/cases/{id}/assign|close`, `GET /api/v1/cases/{id}/audit`, plus the
equivalent `/api/v1/tasks` and `/api/v1/audit` endpoints.

Seed deterministic demo data (20 cases / 40 tasks / 100 audit logs):

```powershell
.\scripts\seed.ps1
```

## AI Organization Layer (Phase 2)

The org layer is the "HR system for AI employees" — no AI reasoning yet:

- **Employees (agents)** — AI COO (`AGT-COO`), Return Agent (`AGT-RET`),
  Refund Agent (`AGT-RFD`), Dispute Agent (`AGT-DSP`), each with a department,
  manager, status (`ACTIVE/PAUSED/TRAINING/DISABLED/ERROR`), mode
  (`HUMAN_CONTROLLED` by default), responsibilities and restrictions.
- **Permissions** — 9 base permissions mapped to agents via a permission matrix.
- **Assignment Engine** — maps case type → agent (`RETURN→AGT-RET`,
  `REFUND→AGT-RFD`, `DISPUTE→AGT-DSP`, otherwise `AGT-COO`); configurable via
  `backend/app/config/assignment_rules.json`.
- **KPI definitions** and **timeline** records; every agent change is audited.

API: `GET /api/v1/agents`, `GET /api/v1/agents/{id}`,
`GET /api/v1/agents/{id}/permissions|capabilities|timeline|kpis`,
`PUT /api/v1/agents/{id}/status`.

## Approval Center (Phase 3)

The governance layer — every critical business action must pass through an
approval:

- **Approvals** — return / refund / dispute / knowledge approvals with a
  workflow (`PENDING → UNDER_REVIEW → APPROVED / REJECTED / NEED_INFORMATION`),
  auto-expiration, risk (L1–L5) and monetary thresholds.
- **Governance (RULE-0001)** — AI agents can never approve/execute critical
  actions (refunds, compensation, replacements, disputes, order/inventory
  changes, payments); attempts raise `GovernanceViolationException` (HTTP 403)
  and are audited.
- **Engines** — payload validation, risk (high-value product → L4, dispute
  escalation → L5), thresholds, governance and expiration, all configurable
  via `backend/app/config/*.json`.

API: `POST/GET /api/v1/approvals`, `GET /api/v1/approvals/{id}`,
`POST /api/v1/approvals/{id}/approve|reject|need-info`,
`GET /api/v1/approvals/{id}/history`.

## Folders

```
cuco-ai-workforce/
├── frontend/          # Next.js 15 UI (App Router, Tailwind)
├── backend/           # FastAPI + SQLAlchemy (Clean Architecture)
│   └── app/
│       ├── api/       # Controllers (endpoints)
│       ├── core/      # Config, logging, middleware
│       ├── config/    # Configuration package
│       ├── database/  # Engine, session, BaseModel
│       ├── models/    # ORM models (business models — Phase 1+)
│       ├── schemas/   # Pydantic schemas
│       ├── repositories/ # Persistence logic
│       ├── services/  # Business logic
│       ├── providers/ # External/AI providers (future)
│       ├── agents/    # AI-agent logic (future)
│       ├── integrations/ # Third-party connectors (future)
│       └── audit/     # Audit trail (future)
├── knowledge/         # Knowledge base content (future WeKnora)
├── data/              # SQLite database file
├── logs/              # Structured JSON logs
├── scripts/           # PowerShell automation
├── docs/              # Architecture & documentation
├── .env.example       # Environment configuration template
└── CLAUDE.md          # AI-agent governance rules
```

## Prerequisites

- **Python 3.12** (install via `winget install Python.Python.3.12`)
- **Node.js 18+** (npm)
- **Git**

## How To Install

```powershell
.\scripts\setup_windows.ps1
```

This script:

1. Creates the backend virtualenv (`backend\.venv`).
2. Installs backend Python requirements.
3. Installs frontend npm packages.
4. Creates `.env` from `.env.example`.
5. Creates `data/` and `logs/` directories.
6. Runs Alembic migrations against SQLite.

## How To Start

```powershell
# Backend only  → http://localhost:8000
.\scripts\start_backend.ps1

# Frontend only → http://localhost:3000
.\scripts\start_frontend.ps1

# Both (separate windows)
.\scripts\start_all.ps1
```

Verify the backend is healthy:

```powershell
.\scripts\health_check.ps1
# or:  Invoke-RestMethod http://localhost:8000/health
```

## How To Stop

```powershell
.\scripts\stop_all.ps1
```

## How To Upgrade

```powershell
# 1. Pull the latest code
git pull

# 2. Reinstall dependencies and apply new migrations
.\scripts\setup_windows.ps1
```

Alembic migrations are forward-compatible; `alembic upgrade head` in the setup
script applies any new migrations without touching existing data.

## Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest
```

## Environment Variables

All configuration is read from environment variables (see `.env.example`). Never
commit real secrets; copy `.env.example` to `.env` and fill in values.
