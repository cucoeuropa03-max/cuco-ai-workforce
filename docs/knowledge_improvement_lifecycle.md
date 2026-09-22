# Knowledge Improvement Lifecycle

```
Case
 → AI Recommendation
 → Human Review / Final Decision
 → Difference Analysis
 → LessonCandidate (or PositiveExample)
 → AI COO triage / dedup / review
 → Knowledge Change Proposal (DRAFT)
 → payload_hash + KNOWLEDGE_APPROVAL
 → Human Decision (approve / reject)
 → payload_hash verification
 → Phase 4 KnowledgePublicationService
 → WeKnora write
 → Proposal status = PUBLISHED / PUBLICATION_FAILED
 → Lesson status = MERGED
 → Knowledge Effectiveness Evaluation
```

## Key rules

- Approval and publication are separate. `APPROVED` never implies `PUBLISHED`.
- Editing a proposal after submission invalidates its approval: the proposal
  returns to `READY_FOR_REVIEW`, the old approval is unlinked, and a new
  `KNOWLEDGE_APPROVAL` is required.
- The proposal payload hash is computed from target scope + operation + title +
  content; it must match before publication.
- A lesson first publishes to `CUCO-LESSONS`; promotion to a formal domain is a
  second human-approved publication.
- Effectiveness evaluation returns `INSUFFICIENT_DATA` unless there is enough
  before/after case history.
