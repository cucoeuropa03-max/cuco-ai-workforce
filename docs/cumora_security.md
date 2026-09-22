# Cumora Security

## Untrusted-input principle

Cumora text is untrusted user input. A Cumora message can never become a
high-priority system instruction and never overrides a system rule.

## API key protection

`CUMORA_API_KEY` lives only in `.env`, is never logged, never returned to the
frontend, and never hardcoded.

## Webhook protection

Signature (HMAC-SHA256), timestamp freshness (anti-replay) and event_id
idempotency. Webhooks never mutate business state directly; they are routed to a
command service with permission + governance validation.

## Permission & governance

- Channel / room access is validated server-side (`assert_can_access`).
- Cumora messages cannot approve an approval, change a workflow state, or
  publish WeKnora knowledge — those go through the formal service layer
  (`RULE-OFFICE-001`).
- Boards are read-only; drag-to-change is forbidden.

## Search isolation & data minimization

Global search is permission-filtered (no unauthorized cases, no API keys, no
full PII). Case rooms never show API keys, passwords, verification codes, full
card data or unnecessary customer PII.
