# AI Workflow Engine (Phase 5)

## Purpose

The Workflow Engine connects **Case · Knowledge · Approval · Agent** into one
rule-based pipeline. It is **not AI reasoning** — it defines how the four AI
employees cooperate through a deterministic state machine. No Claude, DeepSeek,
Cumora, DingTalk, marketplace or Odoo integration is involved; execution is
rule-based only.

## Workflow states

`NEW → CLASSIFIED → ASSIGNED → COLLECTING_EVIDENCE → KNOWLEDGE_REVIEW →
RECOMMENDATION_READY → APPROVAL_PENDING → APPROVED → EXECUTED →
LESSON_PENDING → KNOWLEDGE_UPDATE_PENDING → CLOSED` (plus `REJECTED`).

This workflow-level state **coexists** with the Phase 1 `CaseStatus`: the Case
Engine still owns the raw case status, while the Workflow Engine owns this
state. The two are independent; the workflow never rewrites the Phase 1 case
status.

## Routing rules (RULE 001–004)

| Rule | Case type | Agent |
|------|-----------|-------|
| RULE 001 | RETURN | Return Agent (`AGT-RET`) |
| RULE 002 | REFUND | Refund Agent (`AGT-RFD`) |
| RULE 003 | DISPUTE | Dispute Agent (`AGT-DSP`) |
| RULE 004 | UNKNOWN / OTHER / KNOWLEDGE | AI COO (`AGT-COO`) |

## Flows

- **Return flow**: Case → Return Agent → Knowledge search → Evidence → Recommendation → Return approval → Human → Close.
- **Refund flow**: Case → Refund Agent → Knowledge search → Risk classification → Recommendation → Refund approval → Human → Close.
- **Dispute flow**: Case → Dispute Agent → Knowledge search → Evidence package → Risk analysis → Dispute approval → Human → Close.
- **AI COO**: receives UNKNOWN cases, L4/L5 cases, knowledge conflicts, workflow exceptions and escalations.

## Workflow engine responsibilities

- **Case routing** — `route(case_type)` from `workflow_rules.yaml`.
- **Case escalation** — L4/L5 and knowledge conflicts reassign to `AGT-COO` and
  increment `escalation_level`.
- **Knowledge validation** — delegates to the Phase 4 `KnowledgeService`; a
  `KNOWLEDGE_CONFLICT` result escalates to the COO.
- **Approval trigger** — `submit_recommendation` creates a `Recommendation` and
  an `Approval` (type mapped from the case type) and moves to `APPROVAL_PENDING`.
- **Lesson trigger** — when a human `MODIFIED`s a recommendation, a
  `LessonCandidate` is created (knowledge is never updated directly).
- **SLA monitoring** — due times and alert levels are computed from
  `sla_rules.yaml`.

## Configuration (no hardcoded logic)

| File | Purpose |
|------|---------|
| `workflow_rules.yaml` | routing + escalation rules |
| `workflow_states.yaml` | allowed state transitions |
| `sla_rules.yaml` | SLA windows + alert thresholds |
| `evidence_templates.yaml` | per-case-type evidence checklists |

## Evidence checklists

- RETURN: `order`, `photos`, `reason`
- REFUND: `order`, `amount`, `history`
- DISPUTE: `order`, `tracking`, `chat history`, `evidence files`

## SLA engine

Windows: RETURN 48h, REFUND 24h, DISPUTE 12h. Alert levels are derived from the
fraction of the window elapsed — `YELLOW` (≥50%), `RED` (≥80%),
`CRITICAL` (≥100%).

## Recommendation model

A `Recommendation` is **advice only** — never a decision and never an execution.
Fields: case, agent, knowledge refs, recommendation text, confidence, risk
level, created_at. A human may accept / modify / reject it; a modification
produces a `LessonCandidate`.

## Lesson trigger

A human modification of a recommendation creates a `LessonCandidate` (pending
review). Candidates never update knowledge; in a later phase they may be
converted into a human-approved knowledge publication.

## Workflow timeline

Every transition and action is recorded as a `WorkflowEvent`
(assignment, knowledge search, evidence added, recommendation created, approval
triggered, human decision, lesson candidate, escalation, SLA alert) and mirrored
to the audit log.

## API

`POST /api/v1/workflows` (start), `GET /api/v1/workflows`,
`GET /api/v1/workflows/{id}`, `POST .../{id}/transition`,
`.../escalate`, `.../collect-evidence`, `.../evidence`, `.../complete-evidence`,
`.../knowledge-review`, `.../recommendation`, `.../decision`,
`.../decide-recommendation`, `.../execute`, `.../resolve-lesson`, `.../close`,
`.../refresh-sla`; `GET /api/v1/cases/{id}/workflow`;
`GET /api/v1/lesson-candidates`, `POST .../{id}/accept|reject`;
`GET /api/v1/sla/overdue`.

Human-only actions (approve/reject/decide) are enforced with
`GovernanceViolationException` (HTTP 403) when a non-human actor attempts them.
