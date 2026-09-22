# Controlled Learning System (Phase 6)

## Goal

Close the learning loop: Case → AI recommendation → human review → human final
decision → difference analysis → LessonCandidate → AI COO review → human
Knowledge Approval → controlled publication → WeKnora → knowledge version
record → effectiveness evaluation.

## Architecture

The learning system layers on top of Phases 3–5 and never re-implements them:

- **Difference Analyzer** — compares AI output vs. human decision (rule-based in
  this phase; `LLMDifferenceAnalyzer` is a placeholder interface only).
- **Lesson Generation** — creates a `PositiveExample` (approved unchanged) or a
  `LessonCandidate` (edited/rejected/etc.), after scope validation and data
  minimization.
- **Lesson Deduplication** — rule-based; L4/L5 never auto-merge.
- **Lesson Review** — the `LessonStatus` state machine, human-gated for
  approve/reject.
- **Knowledge Change Proposal** — bridges an approved lesson to a human-approved
  `KNOWLEDGE_APPROVAL` and then the Phase 4 `KnowledgePublicationService`.
- **Learning Metrics / Agent Profile / Effectiveness** — computed from DB records.

## LessonCandidate

Captures the minimal, anonymized evidence of the AI↔human difference: source
case/workflow/recommendation/approval, platform, case type, SOP code, original
AI output, human final output, human action + feedback + reason, detected
problem type, root cause, knowledge gap, proposed change, target scope, risk,
confidence, occurrence count and duplicate group.

## Difference Analyzer

`RuleBasedDifferenceAnalyzer` compares normalized AI vs. human output and maps
the human action + problem-type hint to a root cause / knowledge gap / change
type using `lesson_taxonomy.yaml`. It never guesses a root cause; unknown →
`UNKNOWN`. `LLMDifferenceAnalyzer` raises `UnsupportedOperationError` (no LLM).

## Human feedback

Only `APPROVED_WITH_EDIT`, `REJECTED`, `NEED_MORE_INFORMATION`, `ESCALATED` and
`EXECUTED_DIFFERENT_ACTION` trigger lesson evaluation. `APPROVED_UNCHANGED`
records a `PositiveExample` (never auto-published). Missing feedback → lesson
status `NEED_INFORMATION`.

## Agent Learning Profile

Objective counters recomputed from DB events (no random numbers, no subjective
labels, no ranking): reviewed / approved-unchanged / edited / rejected / need-info
/ escalated / lessons / missed escalations / unauthorized attempts / knowledge
gaps / classification / SOP / risk-assessment errors.

## Learning Metrics

All from DB: acceptance / edit / rejection rates, lesson-candidate rate,
recurring errors, knowledge gaps, missed escalations, unauthorized attempts,
lesson approval rate, proposal count, publication success rate. Demo data is
marked `DEMO`.

## WeKnora relationship

Lessons publish first to `CUCO-LESSONS`; promotion to a formal domain
(`CUCO-REFUNDS`, `CUCO-SOP`, …) requires a further human-approved publication.
A lesson in `CUCO-LESSONS` is never treated as a formal rule.

## Failure handling & permissions

- No human feedback → `NEED_INFORMATION`.
- Not enough case history → `INSUFFICIENT_DATA` (never a fabricated conclusion).
- Agents cannot approve lessons, approve knowledge, or publish; human-only.
- `RuleBasedDifferenceAnalyzer` + the Learning config enforce `RULE-LEARNING-001`.
