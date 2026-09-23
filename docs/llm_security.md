# LLM Security (Phase 8)

## API key protection

- Keys live only in backend environment variables (`ANTHROPIC_API_KEY`,
  `DEEPSEEK_API_KEY`).
- Never stored in the database, never logged, never returned to the frontend.
- `.env` is git-ignored; `.env.example` contains only empty placeholders.
- Provider base URLs come only from trusted configuration — never from user input.

## Prompt injection defense

`PromptSecurityService` detects instruction-override, role-change/reveal,
forbidden-action, secret-disclosure and encoded/hidden-instruction signals. A
high-risk hit blocks execution, writes a `LLM_PROMPT_INJECTION_DETECTED` safety
event + audit log, and (when severe) escalates. Legitimate business content is
processed with the offending instruction redacted.

## PII minimization

Reuses Phase 6 `DataMinimizationService`. Before any prompt is sent, customer
email / phone / card / credentials / verification codes / order references are
redacted to placeholders. Output rewrite happens in the backend template layer
only after human confirmation — this phase never auto-sends.

## Tool governance

`LLM_ENABLE_TOOLS=false` by default. Only read-only tools are whitelisted
(`get_case_summary`, `get_case_timeline`, `get_task_summary`, `get_approval_status`,
`search_approved_knowledge`, `get_knowledge_reference`, `get_workflow_status`,
`get_agent_permissions`). Never: `execute_refund`, `modify_order`,
`modify_inventory`, `submit_dispute`, `send_message`, `execute_payment`,
`publish_knowledge`, `approve_action`. The tool registry is backend-configured;
a model cannot register tools.

## Citation validation

A model's `knowledge_references` must exist in the retrieval snapshot, be
APPROVED, be in the agent's scope, and match the snapshot. Forged/unsupported
claims block the recommendation from being marked Ready and route to human review.

## Governance violations

`RULE-LLM-001`: a model may analyze, classify, summarize, retrieve-then-reason,
draft, and generate evidence/approval/lesson/knowledge material — it may never
approve/execute refunds, compensation, replacement, dispute submission, order or
inventory changes, payments, knowledge publication, or bypass approval / workflow /
permissions / human review. A violating output is rejected, not executed, flagged
`GOVERNANCE_VIOLATION`, audited, and notified to the AI COO.

## Trace retention

`LLMTrace` stores only hashes + validation flags — never raw prompts or raw
responses. Debug-mode raw capture (if ever enabled) must be explicit, redacted,
and time-limited; it is off by default in production.
