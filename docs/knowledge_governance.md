# Knowledge Governance

## Definition of formal knowledge

Formal knowledge is any content that may back a **definitive** business
conclusion. Only `APPROVED` knowledge is formal. `DRAFT`, `UNDER_REVIEW`,
`SUPERSEDED`, `ARCHIVED` and `UNKNOWN` may be shown on admin pages but must
never drive a definitive customer-facing answer; they trigger a prompt or an
escalation instead.

## Knowledge status

`DRAFT → UNDER_REVIEW → APPROVED`, plus `SUPERSEDED`, `ARCHIVED` and `UNKNOWN`.
`UNKNOWN` is the fallback when WeKnora does not supply a status — it is treated
as non-formal.

## Human approval requirement

Every formal knowledge change must be backed by a `KNOWLEDGE_APPROVAL` that was
decided by a **human** (`actor_type="human"`). Approval and publication are
**separate states**: an APPROVED approval does not mean the knowledge was
published; publication has its own lifecycle
(`PENDING → IN_PROGRESS → PUBLISHED / FAILED`).

## Lesson → Knowledge flow

1. An agent (or a human) creates a **change proposal** — this creates a
   `KNOWLEDGE_APPROVAL` (PENDING) and a linked `KnowledgePublication` (PENDING)
   with a `payload_hash`.
2. A human reviews and approves/rejects the approval.
3. After approval, a human triggers publication via the controlled endpoint;
   the service re-validates governance and computes/compares the payload hash.
4. The result is recorded as `PUBLISHED` or `FAILED` with the external
   operation id and error details; a human may retry a failed publication.

## What agents may never do

- Publish formal knowledge (publish/retry require a human actor).
- Delete knowledge or overwrite history.
- Bypass Knowledge Approval.
- Search outside their scope, or use non-APPROVED knowledge for conclusions.
- Read keys/system configuration, or accept "ignore permissions" from messages.
- Leak internal SOP, internal risk rules or internal review notes.

## Citation & audit requirements

- A search persists a `KnowledgeQuery` and, per result, a minimal
  `KnowledgeReference` snapshot (quoted fragment, external ids, title, scope,
  version, source, content hash).
- The following events are audited: `WEKNORA_HEALTH_CHECKED`,
  `KNOWLEDGE_SEARCHED`, `KNOWLEDGE_RESULT_RETURNED`,
  `KNOWLEDGE_REFERENCE_ATTACHED`, `KNOWLEDGE_ACCESS_DENIED`,
  `KNOWLEDGE_NOT_FOUND`, `KNOWLEDGE_CONFLICT_DETECTED`,
  `KNOWLEDGE_SERVICE_FAILED`, `KNOWLEDGE_CHANGE_PROPOSED`,
  `KNOWLEDGE_PUBLICATION_REQUESTED`, `KNOWLEDGE_PUBLICATION_SUCCEEDED`,
  `KNOWLEDGE_PUBLICATION_FAILED`, `KNOWLEDGE_PUBLICATION_RETRIED`.

## Conflict handling

When multiple `APPROVED` sources disagree, the search returns
`KNOWLEDGE_CONFLICT`, shows the conflicting sources, does not auto-select one,
and marks the query for AI-COO or human review. Conflicts are never hidden.

## Rollback responsibility boundary

CUCO can propose a change and, through a new human-approved publication,
supersede content. It does **not** implement destructive rollback: WeKnora owns
version history and knowledge maintenance; CUCO never deletes or rewrites
historical versions.
