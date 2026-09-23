# Marketplace Interaction Layer (Phase 11)

Browser-first interaction with **Miravia** and **AliExpress**. The browser agent
is the primary channel; API connectors are optional and secondary (verification /
lookups / supplemental data). **Execution Governance (Phase 10) remains the sole
authority** — the marketplace layer never executes an action directly.

## Architecture

```
Marketplace Interaction Layer
├── Browser Agent Engine    (Phase 10 Mock / agent-browser stub)
├── Marketplace Skills      (structured tasks, mapped to Phase 10 actions)
├── Marketplace Profiles    (MIRAVIA_MAIN / ALIEXPRESS_MAIN)
├── Session Manager         (named sessions, one platform/agent/case)
├── Marketplace APIs        (optional, secondary)
├── File Exchange           (CSV/Excel/PDF/ZIP/images)
├── Evidence Collector      (screenshots/documents/messages/tracking proof)
├── Browser Replay          (read-only)
├── Marketplace Monitoring  (login/session/download/upload/skill health)
└── Marketplace Health
```

## Platform abstraction

`MarketplaceProfile` and `MarketplaceSkill` are generic — no platform-specific
workflow logic is hardcoded. A skill invocation creates an `ExecutionRequest`
that routes through the Phase 10 governance chain (action registry → permission →
risk → policy → plan → dry run → approval → token → execution → verification).

## Skills

Each skill maps to a registered Phase 10 action:

- **Miravia**: Search Order, Open Order, Open Return, Open Refund, Open Dispute,
  Open Messages, Download Evidence, Download Images, Download PDF, Upload
  Evidence, Create Draft Reply.
- **AliExpress**: Search Order, Open Order, Open Dispute, Open Messages,
  Download Evidence, Upload Evidence, Create Draft Reply.

Skills **never execute** — they create structured tasks that route through
governance. L1/L2 are read/collect, L3 drafts (stop before submission), L4
supervised, L5 STOP_FOR_HUMAN.

## Governance integration

- Every action routes through Execution Governance (no bypass).
- Stop on MFA / OTP / Captcha — never attempt bypass.
- Domain whitelist — redirect outside the whitelist stops immediately.
- Downloads: source / hash / type / size validation, controlled storage.
- Uploads: only approved artifacts, hash + approval + scope + case validation.

## Change detection

`MarketplaceChangeEvent` records layout changes, missing buttons/fields, new
validation steps, unexpected modals, MFA requirements and domain changes. A
detected change stops execution and raises an alert.

## Config

`knowledge/config/marketplace.yaml` (profiles + skills + domains). The browser
connection is Mock by default; real Miravia/AliExpress domains are listed for
future configuration only.

## Endpoints

`GET /api/v1/marketplace/profiles|skills|changes|dashboard`,
`POST /api/v1/marketplace/skills/{code}/invoke`,
`POST /api/v1/marketplace/changes`.

UI: `/marketplace`.
