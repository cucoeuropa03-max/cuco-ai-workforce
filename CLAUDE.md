# CLAUDE.md — Governance

This file governs how Claude Code (and any AI agent) may work in this repository.

## What this project is

**CUCO AI Workforce** is an AI-employee workbench for **CUCO EUROPA S.L.** It will
eventually orchestrate AI employees across business functions (cases, approvals,
tasks, knowledge, learning) and integrate with external systems.

## Non-negotiable rules

1. This project is an **AI Workforce Platform**. It is not a general-purpose
   playground.
2. **No production integrations** in Phase 0 (or until explicitly approved) —
   this includes Miravia, AliExpress, Odoo, WeKnora, Cumora and DingTalk.
3. **No automatic execution** of business actions.
4. **No refunds.**
5. **No dispute submission.**
6. **No inventory modifications.**
7. **No payment execution.**
8. **Human approval is required for all future business actions.** Any feature
   that triggers a real-world side effect (money, inventory, refunds, disputes,
   customer-facing messages) MUST require an explicit human confirmation step.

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

**Phase 0 — Foundation.** Only architecture scaffolding exists. No business
models, no integrations, no AI-agent logic. Do not add business features without
explicit instruction to move to the next phase.
