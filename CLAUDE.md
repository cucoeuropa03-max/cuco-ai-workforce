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

**Phase 4 — WeKnora Knowledge Integration.** Phases 0–3 (foundation, Case
Engine, AI Organization, Approval Center) are complete. The knowledge layer
treats WeKnora as the single knowledge platform (Mock by default). Do not add
production knowledge connections or knowledge writes without explicit
instruction.
