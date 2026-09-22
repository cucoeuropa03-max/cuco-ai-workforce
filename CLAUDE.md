# CLAUDE.md — Governance

This file governs how Claude Code (and any AI agent) may work in this repository.

## What this project is

**CUCO AI Workforce** is an AI-employee workbench for **CUCO EUROPA S.L.** It will
eventually orchestrate AI employees across business functions (cases, approvals,
tasks, knowledge, learning) and integrate with external systems.

## Non-negotiable rules

1. This project is an **AI Workforce Platform**. It is not a general-purpose
   playground.
2. **No production integrations** — Miravia, AliExpress, Odoo, Cumora and
   DingTalk remain off-limits. WeKnora is integrated but **Mock by default**
   (`WEKNORA_MODE=MOCK`); never connect to a real WeKnora deployment or enable
   knowledge writes without explicit approval.
3. **No automatic execution** of business actions.
4. **No refunds.**
5. **No dispute submission.**
6. **No inventory modifications.**
7. **No payment execution.**
8. **Human approval is required for all future business actions.** Any feature
   that triggers a real-world side effect (money, inventory, refunds, disputes,
   customer-facing messages) MUST require an explicit human confirmation step.

## Knowledge (WeKnora) rules

- **WeKnora is the single source of truth** for enterprise knowledge. Never add
  a second RAG/vector store, document parser, embedding or reranking service.
- **Never bypass the scope matrix.** An agent's knowledge access is defined in
  `knowledge/config/weknora_collections.yaml` and enforced server-side.
- **Never auto-publish knowledge.** Publishing is human-only and gated by
  `WEKNORA_ENABLE_WRITE`.
- **Every formal knowledge write must be linked to an APPROVED
  `KNOWLEDGE_APPROVAL`** decided by a human, with a matching payload hash.
- **After changing the WeKnora adapter**, run the integration tests and the full
  regression suite.

## Workflow (Phase 5) rules

- The Workflow Engine is **rule-based only** — no AI reasoning, no Claude /
  DeepSeek / Cumora / DingTalk / marketplace / Odoo calls.
- A **Recommendation is advice, never a decision or an execution.** Agents never
  approve or execute; human approval remains mandatory.
- **Never auto-update knowledge.** A human modification of a recommendation only
  produces a `LessonCandidate`; it never writes knowledge.
- Workflow logic lives in `backend/app/config/*.yaml` — never hardcode routing,
  state transitions, SLA or evidence rules.

## Learning (Phase 6) rules

- **AI must not directly modify formal knowledge** — no direct SOP edits, no
  direct WeKnora publication, no direct lesson/proposal approval.
- **AI must not directly approve lessons or publish WeKnora knowledge.**
- **A human correction is not automatically company policy** — it is a
  `LessonCandidate`, never an automatic general rule.
- **A single case must not auto-promote to a general rule.**
- **High-risk (L4/L5) lessons require human review.**
- **All learning data must be minimized** — customer PII is redacted before any
  lesson/proposal.
- **After changing the Lesson model**, create an Alembic migration.
- **After changing learning rules**, run the full regression suite.

## Agent Office (Phase 7) rules

- **Cumora is not a business fact source** — CUCO's DB stays the source of truth
  for Case/Workflow/Approval/Task/Lesson/Audit; WeKnora for formal knowledge.
- **Never modify the database directly from Cumora** — commands must flow through
  the formal service layer (`RULE-OFFICE-001`).
- **Boards are read-only** — drag-to-change state is forbidden.
- **Dashboard metrics must come from real database records** — no random data.
- **Never fabricate a trend** — `trend=null` when there is no history.
- **Cumora failure must not block core business** — use the transactional outbox.
- **Never bypass Approval / Workflow / WeKnora / Learning governance** from Cumora.
- **After changing the Cumora adapter**, run integration + regression tests.

## Architecture rules

- **Clean Architecture** only:
  - `Controller` (API endpoint) → `Service` (business logic) → `Repository`
    (persistence) → `Database`.
  - Controllers must never access the database directly.
  - Services contain business logic. Repositories contain persistence logic.
- Never hardcode configuration values. Everything comes from environment
  variables (see `.env.example`).
- Structured JSON logging for all backend logs (see `logs/`).

## Current phase

**Phase 7 — Cumora Agent Office & Executive Dashboard.** Phases 0–6 are
complete. Cumora is the collaboration layer (Mock by default); CUCO's DB and
WeKnora remain the sources of truth. Do not add AI reasoning or production
integrations without explicit instruction.
