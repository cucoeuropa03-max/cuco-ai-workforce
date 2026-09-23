# Execution Governance Layer (Phase 10)

A unified, strict, auditable, revocable governance system for every execution
channel — Browser Agent, Marketplace API, File Exchange, Desktop Automation and
future Odoo actions. This phase is **not** about building a marketplace browser
agent; it is about the governance that any execution must pass through.

## Core principle

`RULE-EXECUTION-001 .. 012`: no AI employee can execute an unregistered action;
every execution is bound to Case + Agent + Action + Policy + Plan + Risk + Audit;
L4 needs approval; L5 needs human final confirmation; approval binds a specific
plan and is invalidated by any critical change; the browser agent never expands
its own scope, never changes the URL whitelist, never touches secrets, and stops
on MFA/Captcha/identity mismatch.

## Execution maturity levels

`LEVEL_0_DISABLED → LEVEL_1_OBSERVE → LEVEL_2_COLLECT → LEVEL_3_DRAFT →
LEVEL_4_SUPERVISED → LEVEL_5_AUTONOMOUS_LOW_RISK`. All agents start at
`LEVEL_1_OBSERVE`; only a human administrator promotes them, one level at a time.

## Action registry

`ExecutionActionDefinition` loaded from `knowledge/config/execution_actions.yaml`
(45+ actions across READ / DOWNLOAD / DRAFT / UPLOAD / SUBMIT / CHANGE /
FINANCIAL / DELETE / CLOSE). Each action carries domain, channel, risk,
minimum maturity, approval/final-confirmation/dry-run/snapshot/verification
requirements, and reversibility.

## Execution chain

```
Recommendation → Execution Request → Registered Action → Permission →
Maturity → Risk → Policy (23 checks) → Plan → Dry Run → Approval →
One-time Token → Controlled Execution → Verification → Audit →
Case/Workflow update → Human review → Lesson candidate
```

- **Risk engine** escalates only (never downgrades); L4 minimum for upload /
  financial / submit; L5 for final confirmation / irreversible / dispute submit.
- **Policy engine** runs 23 ordered checks; any failure blocks with a reason.
- **Dry run** (Mock) never changes external state, never clicks the final button.
- **One-time token** is hashed, short-lived, single-use, and bound to session,
  plan hash, input hash, case, agent and action.
- **Verification** — a click is never business success; only `VERIFIED_SUCCESS`
  marks a request SUCCEEDED.

## Browser agent adapter

`integrations/browser_agent/` — `MockBrowserAgentClient` (default, deterministic,
DEMO), `AgentBrowserClient` (honest stub that reports unavailable because
`agent-browser` is not installed), and a deterministic `CommandBuilder` that
accepts only enumerated step types (never free-form shell commands).

## LLM ↔ Browser isolation

The Phase 8 LLM emits Recommendation / request / plan / target drafts and
verification suggestions. It never emits a final shell command; the
`CommandBuilder` maps enumerated steps to safe commands only.

## Config

`knowledge/config/execution_actions.yaml`, `execution_policies.yaml`,
`browser_governance.yaml`, `execution_risk_rules.yaml`,
`execution_verification_rules.yaml`, `browser_allowed_domains.yaml`,
`browser_download_rules.yaml`, `browser_session_rules.yaml`.

## Defaults

`BROWSER_AGENT_MODE=MOCK`, `BROWSER_PROFILE_REUSE=false`. Only localhost /
127.0.0.1 / mock domains are whitelisted. No real Miravia/AliExpress domains
(Phase 11), no production account, no production cookie.

## Endpoints

`GET /api/v1/execution/actions`, `POST /api/v1/execution/requests`,
`POST /api/v1/execution/requests/{id}/evaluate|generate-plan|dry-run|authorize|execute|verify|cancel|human-confirm`,
`GET /api/v1/execution/dashboard`, `GET /api/v1/browser/health|sessions`.

UI: `/execution`.
