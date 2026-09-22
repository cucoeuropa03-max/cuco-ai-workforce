# Transactional Outbox

The Cumora sync uses the transactional outbox pattern: a business transaction
writes an `IntegrationOutboxEvent` in the **same** DB transaction, and a worker
later dispatches it to Cumora.

## States

`PENDING → PROCESSING → SUCCEEDED / FAILED`, plus `DEAD_LETTER` and
`CANCELLED`.

## Retry

Failures increment `attempt_count` and schedule `next_attempt_at` with
configurable exponential backoff (`knowledge/config/integration_retry_rules.yaml`).
After `max_attempts` (5), the event goes `DEAD_LETTER`.

## Idempotency

`event_id` is unique; the same event is never processed twice. Room creation is
also idempotent (one room per case). Mock mode still goes through the outbox.

## Dead letter & manual recovery

Dead-letter events are surfaced on the Integration Health page and can be
manually retried or cancelled (`POST /integration-outbox/{id}/retry|cancel`),
each writing an audit log. Cumora failure never rolls back the core business
transaction.
