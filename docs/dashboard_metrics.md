# Dashboard Metrics

Every metric carries `metric_code`, `display_name`, `value`, `unit`, `status`,
`trend` (null when no history), `trend_period`, `as_of`, `data_source` and
`is_demo`. All values come from database records — never random, never a fixed
fake, never a fabricated trend.

## Executive metrics (source: database)

- `open_cases` — count(Case where status != CLOSED)
- `l4_l5_cases` — count(Case where risk in L4/L5)
- `unassigned_cases` — count(Case where assigned_agent is null)
- `pending_approvals` — count(Approval status PENDING)
- `critical_approvals` — count(Approval PENDING + risk L5)
- `sla_breaches` — count(Workflow sla_level CRITICAL, not terminal)
- `blocked_workflows` — count(Workflow APPROVAL_PENDING)
- `pending_lessons` — count(Lesson PROPOSED/UNDER_REVIEW)
- `recurring_errors` — count(Lesson occurrence_count > 1)
- `knowledge_gaps` — count(Lesson knowledge_gap != NONE)
- `publication_failures` — count(Proposal PUBLICATION_FAILED)
- `rooms_out_of_sync` — count(CaseRoom sync FAILED/OUT_OF_SYNC)
- `failed_outbox` / `dead_letter` — count(Outbox FAILED / DEAD_LETTER)
- `active_agents` — count(Employee ACTIVE) — data_source `agent_registry`

## Integration health

Separates `business_system`, `knowledge` (WeKnora mode/available) and
`collaboration` (Cumora mode/available) so a single green state never hides a
partial outage.

## Empty / insufficient data

`trend` is `null` when there is no history; empty states render "no data"; demo
data is marked `is_demo=true`.
