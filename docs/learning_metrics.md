# Learning Metrics

All metrics are computed from database records — never randomized, never a fixed
fake. Demo seed data is marked `DEMO`.

## Metrics

- Recommendation review count
- Human acceptance rate / edit rate / rejection rate
- Lesson-candidate rate
- Recurring error count
- Knowledge gap count
- Missed escalation count
- Unauthorized action attempt count
- Lesson approval rate
- Knowledge proposal count
- Knowledge publication success rate

## Agent learning profile

Per-agent objective counters (reviewed / approved-unchanged / edited / rejected
/ need-info / escalated / lessons / approved lessons / rejected lessons / missed
escalations / unauthorized attempts / knowledge gaps / classification errors /
SOP-selection errors / risk-assessment errors). No ranking, no subjective
performance scores, no emotional labels.

## Knowledge effectiveness

For a knowledge publication, compares error recurrence before vs. after the
update (based on lesson records matching the problem type). Returns
`INSUFFICIENT_DATA` when there is not enough case history; never claims
effectiveness without supporting records.
