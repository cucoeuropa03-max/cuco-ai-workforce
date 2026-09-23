# CUCO AI Workforce

AI 员工工作台 for **CUCO EUROPA S.L.** — an AI-employee workbench that will
orchestrate AI employees across business functions (cases, approvals, tasks,
knowledge, learning) and integrate with external systems.

> **Current status: Phase 12 — Autonomous Operations Center.** The system has a
> Case → Task → Audit workflow, an AI-employee organization, an approval /
> governance layer, WeKnora knowledge, a rule-based workflow engine, a
> controlled-learning loop, a Cumora Agent Office, a governed LLM layer, a Human
> Interaction Hub, an Execution Governance Layer, a browser-first Marketplace
> Interaction Layer, and an Autonomous Operations Center (goals, contracts,
> collaboration, operational memory, planning, command center). No new agents,
> no autonomous business approval, no governance bypass. See [CLAUDE.md](CLAUDE.md).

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

## WeKnora Knowledge Integration (Phase 4)

WeKnora is the **single enterprise knowledge platform**. The workbench requests
retrieval, shows citations, saves minimal citation snapshots, controls each
agent's knowledge scope, and — only after a human-approved `KNOWLEDGE_APPROVAL`
— performs a controlled write. It never re-implements RAG/vector storage.

- **Run modes** — `WEKNORA_MODE=MOCK` (default, fixed demo data) · `LOCAL` ·
  `REMOTE` · `DISABLED` (safe degradation). See
  [docs/weknora_integration.md](docs/weknora_integration.md).
- **Client abstraction** — `WeKnoraClient` with Mock / API / MCP / Disabled
  transports in `backend/app/integrations/weknora/`.
- **Scope matrix** — 10 knowledge domains configured in
  `knowledge/config/weknora_collections.yaml`; enforced server-side. See
  [docs/knowledge_scope_matrix.md](docs/knowledge_scope_matrix.md).
- **Governance** — approval and publication are separate; agents can never
  publish. See [docs/knowledge_governance.md](docs/knowledge_governance.md).

API: `GET /api/v1/integrations/weknora/health|knowledge-bases`,
`POST /api/v1/knowledge/search`, `GET /api/v1/knowledge/queries`,
`GET /api/v1/knowledge/references/{id}`,
`GET /api/v1/cases/{id}/knowledge`,
`GET /api/v1/agents/{id}/knowledge-scopes`,
`POST /api/v1/knowledge/change-proposals|publications`,
`GET /api/v1/knowledge/publications/{id}`,
`POST /api/v1/knowledge/publications/{id}/retry`.

## AI Workflow Engine (Phase 5)

The Workflow Engine connects **Case · Knowledge · Approval · Agent** into one
rule-based pipeline (no AI reasoning, no external AI/platform calls):

- **13 workflow states** (`NEW → … → CLOSED`) tracked on a `Workflow` entity,
  independent of the Phase 1 `CaseStatus`.
- **Routing (RULE 001–004)** — `RETURN→AGT-RET`, `REFUND→AGT-RFD`,
  `DISPUTE→AGT-DSP`, `UNKNOWN/OTHER/KNOWLEDGE→AGT-COO`.
- **Config-driven** — `workflow_rules.yaml`, `workflow_states.yaml`,
  `sla_rules.yaml`, `evidence_templates.yaml` (zero hardcoded logic).
- **Recommendation** — advice only, never a decision/execution. A human
  modification produces a `LessonCandidate` (knowledge is never updated
  directly).
- **SLA engine** — RETURN 48h / REFUND 24h / DISPUTE 12h with YELLOW/RED/
  CRITICAL alerts.
- **Timeline + audit** — every transition/action is recorded.

See [docs/workflow_engine.md](docs/workflow_engine.md).

API: `POST/GET /api/v1/workflows`, `GET /api/v1/workflows/{id}`,
`POST .../{id}/transition|escalate|collect-evidence|evidence|complete-evidence|knowledge-review|recommendation|decision|decide-recommendation|execute|resolve-lesson|close|refresh-sla`,
`GET /api/v1/cases/{id}/workflow`, `GET /api/v1/lesson-candidates`,
`POST /api/v1/lesson-candidates/{id}/accept|reject`, `GET /api/v1/sla/overdue`.

## Controlled Learning System (Phase 6)

Closes the learning loop: Case → AI recommendation → human review/decision →
difference analysis → `LessonCandidate` → AI COO review → human
`KNOWLEDGE_APPROVAL` → controlled WeKnora publication → effectiveness
evaluation.

- **Rule-based difference analyzer** (LLM analyzer is a placeholder only).
- **Lesson lifecycle** (`PROPOSED → … → APPROVED_FOR_KNOWLEDGE_PROPOSAL`),
  rule-based de-duplication (L4/L5 never auto-merge), human-gated review.
- **Knowledge change proposal** — reuses Phase 3 Approval + Phase 4
  KnowledgePublicationService; approval and publication stay separate.
- **Data minimization** — customer PII is redacted before any lesson/proposal.
- **Learning metrics / agent profile / effectiveness** — computed from DB, marked
  `DEMO` for seeded data.

See [docs/learning_system.md](docs/learning_system.md),
[docs/lesson_governance.md](docs/lesson_governance.md),
[docs/knowledge_improvement_lifecycle.md](docs/knowledge_improvement_lifecycle.md).

API: `GET /api/v1/learning/summary|metrics|agents/{id}/profile`,
`POST /api/v1/lessons/generate/{case_id}`, `GET/POST /api/v1/lessons[/{id}]`,
`GET/PUT/POST /api/v1/knowledge-change-proposals[/{id}]`,
`GET /api/v1/knowledge-effectiveness[/{id}]`.

## Cumora Agent Office & Executive Dashboard (Phase 7)

Cumora is the collaboration layer; CUCO's DB stays the source of truth and
WeKnora stays the source of knowledge. The Agent Office adds channels, case
rooms, discussions, an activity feed, notifications and a transactional outbox
for safe Cumora sync. Role-based dashboards aggregate real DB metrics.

- **CumoraClient abstraction** (Mock / API / Disabled), `CUMORA_MODE=MOCK`.
- **Transactional outbox** — retry/backoff/dead-letter, idempotent, never blocks
  core business.
- **RULE-OFFICE-001** — Cumora messages never mutate business state directly.
- **Role-based dashboards** — executive / return / refund / dispute / reviewer /
  integration-health, metrics from DB with `as_of` + `data_source`.

See [docs/cumora_integration.md](docs/cumora_integration.md),
[docs/agent_office.md](docs/agent_office.md),
[docs/integration_outbox.md](docs/integration_outbox.md).

API: `GET /api/v1/integrations/cumora/health|channels`,
`POST /api/v1/integrations/cumora/channels/sync|webhook`,
`GET/POST /api/v1/agent-office/...`, `GET /api/v1/dashboard/*`,
`GET/POST /api/v1/integration-outbox[...]`.

## Claude + DeepSeek Intelligence Layer (Phase 8)

A unified, auditable, switchable, degradable LLM layer on top of the existing
stack. **Mock by default** (`LLM_MODE=MOCK`); Anthropic Claude and DeepSeek are
wired behind one `LLMProvider` abstraction and activated only with real keys.

- **Provider abstraction** — `LLMProvider` interface + Mock / Anthropic / DeepSeek
  providers + `MOCK | ANTHROPIC | DEEPSEEK | HYBRID | DISABLED` modes.
- **Model discovery & registry** — dynamic discovery (never a hardcoded model
  id), cached, admin-refreshable, last-good cache on failure, never fabricated.
- **Model router** — `AgentModelPolicy`-driven routing with fallback,
  circuit breaker, retry, rate-limit/concurrency control, `NO_ELIGIBLE_MODEL`.
- **Prompt governance** — versioned `PromptTemplate` (17 templates, DEMO
  APPROVED), non-overridable system rules, prompt-injection defense.
- **Structured output** — 10 governed Pydantic schemas + single-repair validation.
- **WeKnora injection** — approved + in-scope knowledge only, citation validation.
- **Agent reasoning service** — the only path an agent uses to reason; every
  output is a human-reviewed `Recommendation`; a model can never approve/execute.
- **Governance** — `RULE-LLM-001`, PII minimization, tool governance (off by
  default), full trace/usage/safety audit.

See [docs/llm_architecture.md](docs/llm_architecture.md),
[docs/model_routing.md](docs/model_routing.md),
[docs/prompt_governance.md](docs/prompt_governance.md),
[docs/llm_security.md](docs/llm_security.md),
[docs/llm_cost_governance.md](docs/llm_cost_governance.md),
[docs/anthropic_integration.md](docs/anthropic_integration.md),
[docs/deepseek_integration.md](docs/deepseek_integration.md).

API: `GET /api/v1/llm/providers|models|routing-policies|prompt-templates|traces|usage|safety-events`,
`POST /api/v1/llm/models/refresh`, `POST /api/v1/cases/{id}/analyze|generate-recommendation|generate-reply-draft|review-recommendation`.

UI: `/settings/providers`, `/settings/models`, `/settings/model-routing`,
`/settings/prompts`, `/integrations/llm`, `/llm-operations`.

## Human Interaction Hub (Phase 9)

Connects the AI workforce to humans over **DingTalk, WhatsApp Business, Microsoft
Teams, Email and Internal notifications** — all Mock by default. Human channels
**never execute actions**: they only notify and carry human decisions back into
the Approval / Task / Workflow engines. Nothing bypasses the Governance layer.

- **Notification Hub** — routes notifications by priority + escalation rules
  (L4 → WhatsApp + Teams; L5 → WhatsApp + Teams + DingTalk + Email).
- **Approval Hub** — approve / reject / need-info / defer / escalate, delegated
  to the governed `ApprovalService`.
- **Task Hub** — accept / reject / complete / request-clarification.
- **Conversation Hub** — approval / task / knowledge / escalation discussions.
- **Identity model** — human users, channel identities, preferences, approval
  and knowledge rights.
- **Audit** — who received, who clicked, who approved/rejected/escalated.

See [docs/human_interaction_hub.md](docs/human_interaction_hub.md).

API: `GET /api/v1/human-hub/channels|users|notifications|inbound-events`,
`POST /api/v1/human-hub/users`, `POST /api/v1/human-hub/approvals/{id}/request|action`,
`POST /api/v1/human-hub/tasks/{id}/request|action`,
`POST /api/v1/human-hub/conversations[...]`.

UI: `/human-hub`.

## Execution Governance Layer (Phase 10)

A unified, strict, auditable, revocable governance system for every future
execution channel (Browser / API / File / Desktop / Odoo) — **Mock by default**
(`BROWSER_AGENT_MODE=MOCK`), no real marketplace connection.

- **Execution maturity levels** — `LEVEL_0_DISABLED → LEVEL_5_AUTONOMOUS_LOW_RISK`
  (all agents start at `LEVEL_1_OBSERVE`, promoted one level at a time by a human).
- **Action registry** — 45+ governed actions loaded from
  `knowledge/config/execution_actions.yaml`.
- **Risk + policy engines** — risk escalates only; a 23-step policy check blocks
  any violation.
- **Full execution chain** — request → plan → dry run → approval → one-time token
  → execution → verification → audit.
- **Browser agent adapter** — deterministic Mock + honest agent-browser stub +
  enumerated-command builder (never free-form shell).

See [docs/execution_governance.md](docs/execution_governance.md).

API: `GET /api/v1/execution/actions`, `POST /api/v1/execution/requests[...]`,
`GET /api/v1/execution/dashboard`, `GET /api/v1/browser/health|sessions`.

UI: `/execution`.

## Marketplace Interaction Layer (Phase 11)

Browser-first interaction with **Miravia** and **AliExpress** — Mock by default.
Every operation routes through the Execution Governance layer (no bypass).

- **Marketplace profiles** — `MIRAVIA_MAIN` / `ALIEXPRESS_MAIN`.
- **Marketplace skills** — reusable structured tasks mapped to governed actions
  (Search/Open Order, Dispute, Messages, Download/Upload Evidence, Draft Reply).
- **Change detection** — page layout / missing button / MFA / domain alerts.
- **Evidence collection + read-only replay + health monitoring**.

See [docs/marketplace_interaction.md](docs/marketplace_interaction.md).

API: `GET /api/v1/marketplace/profiles|skills|changes|dashboard`,
`POST /api/v1/marketplace/skills/{code}/invoke`.

UI: `/marketplace`.

## Autonomous Operations Center (Phase 12)

Transforms the AI workforce into an autonomous operations organization via the
observe → analyze → plan → execute → verify → learn → improve loop. No new agents,
no governance bypass, no autonomous business approval or knowledge publication.

- **Goal Engine** — business objectives with owner, metrics, status lifecycle.
- **Agent Contract Registry + Collaboration Hub** — governed, auditable agent
  collaboration.
- **Operational Memory** — recent operations / risks / patterns (separate from
  WeKnora approved knowledge).
- **Planning / Queue / Observation / Strategy engines** — recommendations and
  read-only aggregations only.
- **Command Center** — goals, workload, queues and health.

See [docs/autonomous_operations.md](docs/autonomous_operations.md).

API: `GET /api/v1/operations/command-center|goals|queues|observation|strategy|contracts|collaborations|plans|reviews`,
`POST /api/v1/operations/goals|memory|collaborations|plans|reviews`.

UI: `/operations`.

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
│       ├── integrations/ # Third-party connectors (WeKnora in Phase 4)
│       └── audit/     # Audit trail (future)
├── knowledge/         # Knowledge base content + scope matrix (WeKnora)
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
# Backend (includes Phase 8 LLM tests + full Phase 0–7 regression)
cd backend
.\.venv\Scripts\python.exe -m pytest

# Frontend type-check and production build
cd ../frontend
npx tsc --noEmit
npm run build
```

## Environment Variables

All configuration is read from environment variables (see `.env.example`). Never
commit real secrets; copy `.env.example` to `.env` and fill in values.

WeKnora settings (Phase 4): `WEKNORA_MODE` (default `MOCK`), `WEKNORA_BASE_URL`,
`WEKNORA_API_KEY`, `WEKNORA_WORKSPACE_ID`, `WEKNORA_TIMEOUT_SECONDS`,
`WEKNORA_MAX_RETRIES`, `WEKNORA_VERIFY_SSL`, `WEKNORA_DEFAULT_LANGUAGE`,
`WEKNORA_ENABLE_WRITE` (default `false`) and `WEKNORA_ENABLE_MCP`.
See [docs/weknora_troubleshooting_windows.md](docs/weknora_troubleshooting_windows.md).
