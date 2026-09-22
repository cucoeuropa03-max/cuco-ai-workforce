# Agent Office

The Agent Office is the AI employees' unified digital workplace: channels, case
rooms, discussions, an activity feed, boards, notifications and global search.
Cumora messages never change business state directly — every state change flows
through the CUCO backend service layer with permission + governance validation
(`RULE-OFFICE-001`).

## Channels

7 logical channels (ai-coo, return-agent, refund-agent, dispute-agent,
knowledge-review, workflow-monitor, approval-monitor). Each agent sees only its
authorized channels; the AI COO can see all.

## Case Rooms

A room per case (`CASE-{case_number}`), type CASE/APPROVAL/KNOWLEDGE_REVIEW/
WORKFLOW_EXCEPTION, status ACTIVE/READ_ONLY/CLOSING/ARCHIVED/ERROR, sync_status
PENDING/SYNCED/FAILED/OUT_OF_SYNC/DISABLED. Rooms show the full business
timeline (case summary, workflow, evidence, knowledge refs, recommendation,
approval, human decision, tasks, lessons, proposal, publication, audit).

## Discussions

Threads (CASE_ANALYSIS/EVIDENCE/KNOWLEDGE/WORKFLOW/APPROVAL/LESSON/HUMAN_REVIEW/
SYSTEM) and messages (AGENT/HUMAN/SYSTEM author, COMMENT/STATUS_UPDATE/… type).
Cumora keeps the collaboration copy; CUCO keeps the minimal business record.

## Activity Feed

Domain events generate activities (CASE_CREATED, CASE_ASSIGNED, SLA_WARNING,
LESSON_CREATED, KNOWLEDGE_PUBLISHED, …) — no duplicated feed logic across
services.

## Boards

Workflow / Approval / Knowledge / Case boards are **read-only**. Drag-to-change
is forbidden; state moves only via the corresponding engine.

## Notifications

In-app + Cumora notifications (INFO/WARNING/HIGH/CRITICAL) for case assignment,
approval, SLA, knowledge conflict, lesson review, publication failure, workflow
block, integration failure.

## Agent permissions

Room access is enforced server-side (`assert_can_access`): an agent can access
only its own cases' rooms; the AI COO can access all. Hiding a UI element is
never the access control.
