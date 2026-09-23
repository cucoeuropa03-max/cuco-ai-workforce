# LLM Cost Governance (Phase 8)

## Token usage

Every provider call writes an `LLMUsageRecord` (input/output/cached tokens,
latency, cost, status, fallback-used) keyed by request and trace id. The dashboard
aggregates requests, tokens and estimated cost.

## Versioned pricing

`LLMPricingConfiguration` holds per-model input/output price per 1M tokens with
`effective_from` / `effective_to` dates and a `source`. Prices are administrator
maintained and versioned — never hardcoded in business logic. When no active price
exists for a model, cost is `None` (UNKNOWN), never fabricated.

## Budget policy

`LLMBudgetPolicy` supports scopes (daily / monthly / agent / task type) with
warning and blocking thresholds. Until a real budget is business-approved, `status`
is `REQUIRES_BUSINESS_APPROVAL` and the layer records usage WITHOUT blocking. The
`.env` values `LLM_DAILY_BUDGET_EUR` / `LLM_MONTHLY_BUDGET_EUR` stay empty until
approved — no invented numbers.

## Caching

Allowed to cache: model lists, token-count results, identical low-risk
non-sensitive requests, approved prompt templates.

Never cached: raw prompts containing sensitive data, L4/L5 final analysis,
chargeback/fraud material, un-anonymized cases, API keys, approval decisions.

A cache key must include provider, model, prompt-template version, knowledge
version, case-data hash, and output-schema version.

## Provider fallback

Fallback is only for transient failures and never lowers human review or risk.
Fallback usage is recorded (`fallback_used=true`) and surfaced in the dashboard.

## Alerts

Budget warnings and circuit openings create AI COO notifications and audit
entries. The LLM Operations page shows usage and safety at a glance.
