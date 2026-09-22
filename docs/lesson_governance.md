# Lesson Governance

## What AI may learn

AI may discover likely errors, compare its output with the human result, propose
lesson candidates, propose SOP / knowledge / response-template improvements,
identify recurring errors, knowledge gaps, classification errors and missed
escalations.

## What AI may never do

Directly modify formal SOP or approved knowledge, publish to WeKnora, approve a
lesson or a knowledge change proposal, delete knowledge or overwrite history,
lower a risk level, widen its own knowledge access, turn a single case into a
general rule, or write un-anonymized customer material into the case base.

Any attempt is rejected, raises `GovernanceViolationException`, writes an audit
log and a `LEARNING_GOVERNANCE_VIOLATION` event.

## Lesson states

`PROPOSED → TRIAGED → UNDER_REVIEW → APPROVED_FOR_KNOWLEDGE_PROPOSAL`, with
bypasses `PROPOSED → NEED_INFORMATION` / `PROPOSED → DUPLICATE` /
`UNDER_REVIEW → REJECTED` / `UNDER_REVIEW → NEED_INFORMATION`, plus `MERGED`
and `ARCHIVED`. `APPROVED_FOR_KNOWLEDGE_PROPOSAL` does NOT mean published.

## Review flow

`Lesson Review → Knowledge Change Proposal → KNOWLEDGE_APPROVAL → Human Approval
→ Phase 4 KnowledgePublicationService → WeKnora`. A lesson never calls WeKnora
directly.

## Duplicate handling

Rule-based (no vector/LLM): platform, case type, problem type, root cause,
target scope, proposed change type, normalized title/change hashes. Duplicates
keep their own audit trail, point at the master, are never physically deleted,
and increment the master's `occurrence_count`. L4/L5 lessons require a human to
confirm a merge — never auto-merged.

## High-risk lessons

L4/L5 lesson approval and merging require a human reviewer.

## Human approval

Final knowledge approval is always human. Approval status and publication
status are strictly separate; `APPROVED` ≠ `PUBLISHED`.

## Auto-publish forbidden

Agents never publish; publication flows only through the Phase 4
`KnowledgePublicationService` after a human-approved `KNOWLEDGE_APPROVAL` with a
verified payload hash.
