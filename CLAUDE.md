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

## LLM Intelligence Layer (Phase 8) rules

- **Never hardcode a model name** in business logic — every model flows through
  the Model Registry and `AgentModelPolicy`.
- **Every business model output must be structured-validated** against its schema.
- **Every business output requires Human Review** — a model can never approve,
  execute, or bypass governance (`RULE-LLM-001`).
- **Never expose the System Prompt**, and never request or store hidden reasoning.
- **Never call business-execution tools** from a model.
- **Never send un-minimized PII** to a model.
- **Never use unapproved WeKnora knowledge** — only APPROVED, in-scope knowledge
  may be injected.
- **Provider failure must not bypass governance** — never fall back on schema
  failure, governance violation, injection, PII failure, knowledge conflict, or
  permission denial.
- **API keys live only in backend env vars** — never in the DB, logs, or frontend.
- **After changing the Router, Prompt, or output Schema**, run the regression suite.

## Human Interaction Hub (Phase 9) rules

- **Human channels NEVER execute actions** — they only notify and carry a human
  decision back into the Approval / Task / Workflow engines.
- **No action may bypass the Governance layer** — inbound approval actions always
  flow through `ApprovalService` (which re-validates `actor_type == "human"`).
- **Channels are Mock by default** — never enable a real DingTalk / WhatsApp /
  Teams / Email connector without explicit approval.
- **No customer messaging** — WhatsApp (and every other channel) is for internal
  humans only in this phase.
- **Channel secrets live only in backend env vars** — never in the DB, logs, or
  frontend.
- **After changing channel routing / escalation rules**, run the regression suite.

## Execution Governance (Phase 10) rules

- **No AI employee may execute an unregistered action** (`RULE-EXECUTION-001`).
- **Every execution must be bound** to Case + Agent + Action + Policy + Plan +
  Risk + Audit.
- **L4 actions require human approval**; **L5 actions require human final
  confirmation** — the agent prepares the page but never completes the final click.
- **Approval binds a specific plan** — any critical change (amount, currency,
  order, action, upload hash, plan step) invalidates the approval and token.
- **The browser agent never expands its own scope or changes the URL whitelist.**
- **Never touch passwords, API keys, cards, or verification codes.**
- **Stop immediately on MFA / Captcha / page-identity / order / amount mismatch.**
- **Never mark an unverified result SUCCESS**; verification is mandatory.
- **Browser session and auth state are secrets** — never in git, logs, Cumora,
  or LLM prompts.
- **The LLM never emits a final shell command** — only the deterministic
  CommandBuilder (enumerated steps) produces commands.
- **Browser agent is Mock by default**; a real agent-browser / marketplace
  connection is never enabled without explicit approval.
- **After changing the router, policy, risk rules, or actions**, run the
  regression suite.

## Marketplace Interaction (Phase 11) rules

- **Execution Governance is the sole authority** — the marketplace layer never
  executes an action directly; every operation routes through the action
  registry, risk, policy, plan, dry-run, approval and token.
- **Browser-first**; API connectors are secondary (verification / lookups only).
- **No platform-specific workflow logic** — skills are generic, mapped to actions.
- **Stop on MFA / OTP / Captcha** — never attempt bypass.
- **Domain whitelist** — a redirect outside the whitelist stops immediately.
- **Skills create structured tasks, never execute.**
- **Browser connection is Mock by default** — no real Miravia/AliExpress login,
  cookie, or production data.
- **After changing skills, profiles, or the marketplace config**, run the
  regression suite.

## Autonomous Operations (Phase 12) rules

- **Do NOT create new AI agents** — only AI COO, Return, Refund, Dispute and
  Customer Service (AGT-CS).
- **The Customer Service agent (AGT-CS) is human-in-the-loop only** — it drafts
  replies to customer messages and never sends them, approves refunds/
  compensation/reships, modifies orders, or decides tax/legal/payment/fraud
  issues without an explicit human approval. Its SOP and knowledge live under
  `knowledge/config/weknora_collections.yaml` (CUCO-CS-* scopes).
- **The autonomous loop never bypasses** Approval, Execution Governance, Human
  Interaction Hub, Knowledge Governance, or the audit layer.
- **No autonomous business approval** and **no automatic financial action**.
- **No automatic knowledge publication** — self-improvement still flows through
  the Phase 6 learning governance and human approval.
- **Plans, strategy and decision support are recommendations, never permissions.**
- **Only Execution Governance may authorize execution.**
- **AI COO may create goals but never modify governance rules.**
- **Human remains required** for L5 execution, knowledge approval, financial,
  policy/governance, marketplace-account and permission changes.
- **After changing goals, contracts, or the operations config**, run the
  regression suite.

## Autonomous Worker (background scheduler) rules

The background worker (`backend/app/services/worker.py`) runs the loop
`poll → LLM draft → human approval → deterministic execution`. These rules
bound what it may automate:

- **The worker only automates two things** — (1) generating a draft/
  recommendation through the governed LLM pipeline, and (2) executing a
  human-approved plan through the deterministic service layer.
- **The worker never approves or rejects** — a human decision is mandatory.
- **The LLM never executes** — the LLM only drafts. After a human approves, a
  deterministic state transition performs the exact approved action; the LLM is
  not involved in the execution step.
- **The worker never bypasses** Approval, Execution Governance, Human
  Interaction Hub, Knowledge Governance, or the audit layer.
- **No automatic financial, inventory, payment, dispute or refund execution** —
  those remain off-limits regardless of approval state.
- **The worker is opt-in** (`WORKER_ENABLED=true`) and disabled by default.
- **After changing the worker loop or its config**, run the regression suite.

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

**Phase 12 — Autonomous Operations Center.** Phases 0–11 are complete. The
operations center runs the observe → analyze → plan → execute → verify → learn →
improve loop over the existing agents, without creating new agents and without
bypassing any governance layer. No autonomous business approval, no automatic
knowledge publication. See `docs/autonomous_operations.md`.
