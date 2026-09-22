# Cumora Integration (Phase 7)

## Positioning

Cumora is the **collaboration display + interaction entry** for the AI Agent
Office. It is NOT the source of truth for business facts. CUCO's database
remains the single source of truth for Case / Workflow / Approval / Task /
Lesson / Audit; WeKnora remains the single source of truth for formal knowledge.

## API adapter

`backend/app/integrations/cumora/` defines the `CumoraClient` interface (health,
workspace, channels, members, case rooms, activity, threads, messages,
notifications, operation status) with `Mock` and `API` transports.

- **MOCK** (default) — fixed, repeatable DEMO data.
- **LOCAL / REMOTE** — `APICumoraClient` implements an ASSUMED REST contract and
  raises `CumoraContractError` on any mismatch. It never fakes success. The
  real Cumora contract must be verified against the deployed version.
- **DISABLED** — every capability reports unavailable; CUCO still runs.

## Environment variables

`CUMORA_MODE` (default `MOCK`), `CUMORA_BASE_URL`, `CUMORA_API_KEY`,
`CUMORA_WORKSPACE_ID`, `CUMORA_TIMEOUT_SECONDS`, `CUMORA_MAX_RETRIES`,
`CUMORA_VERIFY_SSL`, `CUMORA_ENABLE_WRITE` (default `false`),
`CUMORA_ENABLE_AGENT_ENGINE` (default `false`), `CUMORA_WEBHOOK_SECRET`,
`CUMORA_WEBHOOK_ENABLED` (default `false`).

## Channel mapping

7 logical channels in `knowledge/config/cumora_channels.yaml`
(`ai-coo`, `return-agent`, `refund-agent`, `dispute-agent`, `knowledge-review`,
`workflow-monitor`, `approval-monitor`). Real `external_channel_id` values are
`REQUIRES_CONFIGURATION`.

## Case Room mapping

A `CaseRoom` (code `CASE-{case_number}`) is created after a case is created,
queued through the transactional outbox so a Cumora outage never blocks case
creation. On case close the room becomes `READ_ONLY` then `ARCHIVED`.

## Webhook

`POST /api/v1/integrations/cumora/webhook` verifies HMAC signature + timestamp
(replay guard) + event_id idempotency, and never mutates business state
directly. Disabled by default.

## Failure handling & version compatibility

Cumora failure never blocks core business; events stay in the outbox and retry
with backoff, then go to dead-letter. Dashboard reports integration degraded
separately from business/knowledge health. The assumed API contract must be
verified before production.
