# Autonomous Operations Center (Phase 12)

Transforms the AI workforce from connected agents into an autonomous operations
organization — observe → analyze → plan → execute → verify → learn → improve,
continuously. The loop NEVER bypasses the Approval Center, Execution Governance,
Human Interaction Hub, Knowledge Governance, or the audit layer.

## Agent organization

Uses only the existing agents (AI COO, Return Agent, Refund Agent, Dispute
Agent). **No new agents are created.**

- **AI COO** = operations coordinator, risk coordinator, goal owner, capacity
  planner, knowledge supervisor — NOT a refund approver, knowledge publisher, or
  financial authority.

## Components

| Component | What it does |
|-----------|--------------|
| Goal Engine | Business objectives (`NEW → ACTIVE → AT_RISK → BLOCKED → COMPLETED → ARCHIVED`) with owner, supporting agents, target/current metrics, deadline. AI COO may create goals but never modify governance rules. |
| Agent Contract Registry | Controls collaboration — which agent may request which other agent and what interactions. |
| Collaboration Hub | Task request, information request, case transfer, escalation, knowledge request, execution support — all auditable. |
| Operational Memory | Recent operations, open risks, recurring patterns, platform changes, failures, successes — separate from WeKnora (approved knowledge). |
| Planning Engine | Case / workflow / execution / risk-mitigation / knowledge-improvement / goal plans — **recommendations, never permissions**. |
| Queue Engine | Return / refund / dispute / approval / execution / learning / knowledge / marketplace queues (computed read-only). |
| Observation / Analysis | Backlog, SLA risk, approval bottleneck, execution failures, marketplace changes. |
| Strategy Engine | Marketplace trend recommendations (refund/dispute/penalty) — recommendations only. |
| Verification Coordinator | Reuses Phase 10 verification; a result is verified objectively before SUCCEEDED. |
| Daily / Weekly / Monthly Review | Generated operational reviews with findings. |
| Command Center | Goals, workload, queue status, health — aggregated from real DB records. |

## Governance

Human remains required for L5 execution, knowledge approval, financial decisions,
policy/governance changes, marketplace account changes, and permission changes.
There is **no autonomous business approval**, **no automatic knowledge
publication**, and **no automatic financial action**. Self-improvement produces
`LessonCandidate` / knowledge proposals that still go through the Phase 6
learning governance and human approval.

## Endpoints

`GET /api/v1/operations/command-center|goals|memory|contracts|collaborations|plans|queues|observation|strategy|reviews`,
`POST /api/v1/operations/goals|memory|collaborations|plans|reviews`,
`POST /api/v1/operations/goals/{id}/status`,
`POST /api/v1/operations/collaborations/{id}/resolve`.

UI: `/operations`.
