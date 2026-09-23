# Human Interaction Hub (Phase 9)

Connects the AI workforce (AI COO, Return / Refund / Dispute agents) to humans
over **DingTalk, WhatsApp Business, Microsoft Teams, Email and Internal
notifications**. All connectors are **Mock by default**; a real connector is
never enabled without explicit configuration.

## Core principle

**Human channels NEVER execute actions.** They only notify and carry a human
decision back into the Approval / Task / Workflow engines. No action bypasses
the Governance layer.

## Hubs

| Hub | Purpose |
|-----|---------|
| Notification Hub | Route a notification to the right channels (priority + escalation rules). |
| Approval Hub | Send approval requests; route approve / reject / need-info / defer / escalate back to `ApprovalService`. |
| Task Hub | Send task requests; route accept / reject / complete / clarify back to the Task engine. |
| Conversation Hub | Store approval / task / knowledge / escalation discussions (reuses `CaseDiscussion`/`DiscussionMessage`). |

## Channels

`ChannelProvider` abstraction (`app/integrations/human_channels/`):

- `MockChannelProvider` — deterministic, DEMO-marked, used by default.
- `InternalChannelProvider` — in-app notification (always delivered).

A channel that is `DISABLED` or `LIVE`-but-unconfigured raises a configuration
error; it never fakes a delivery.

## Identity model

- `HumanUser` — user code, name, email, phone, role, notification preferences,
  approval rights, knowledge rights.
- `HumanChannelIdentity` — maps a human to an external id per channel.

## Notification priorities

`INFO → LOW → MEDIUM → HIGH → CRITICAL`.

## Escalation rules

Configured in `knowledge/config/human_channel_rules.yaml`:

- **L4** → WhatsApp + Teams (+ Internal)
- **L5** → WhatsApp + Teams + DingTalk + Email (+ Internal)

Default channels per category (approval/task/knowledge → internal + email, etc.)
are also config-driven, never hardcoded.

## Audit

- `ChannelDelivery` records **who received** and **who clicked** each delivery.
- `ChannelInboundEvent` records **who approved / rejected / escalated / accepted
  / completed** and is append-only.
- Both are surfaced through the standard audit stream and the `/human-hub`
  endpoints.

## Endpoints

`GET /api/v1/human-hub/channels|users|notifications|inbound-events`,
`POST /api/v1/human-hub/users`,
`POST /api/v1/human-hub/notifications/{id}/clicked`,
`POST /api/v1/human-hub/approvals/{id}/request|action`,
`POST /api/v1/human-hub/tasks/{id}/request|action`,
`POST /api/v1/human-hub/conversations[...]`.

UI: `/human-hub`.

## Governance note

An inbound approval action is delegated to `ApprovalService`, whose engine
re-validates governance (`actor_type == "human"`) and workflow state before any
state change. A channel can therefore never approve on behalf of an agent or
bypass the approval lifecycle.
