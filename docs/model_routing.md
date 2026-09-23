# Model Routing (Phase 8)

## Agents and task types

| Agent     | Task types |
|-----------|-----------|
| AI COO    | `OPERATIONAL_SUMMARY`, `CASE_CLASSIFICATION`, `CASE_ROUTING`, `RISK_REVIEW`, `KNOWLEDGE_CONFLICT_ANALYSIS`, `LESSON_TRIAGE` |
| Return    | `RETURN_CLASSIFICATION`, `RETURN_EVIDENCE_ANALYSIS`, `RETURN_RECOMMENDATION`, `RETURN_REPLY_DRAFT` |
| Refund    | `REFUND_CLASSIFICATION`, `REFUND_RISK_ANALYSIS`, `REFUND_RECOMMENDATION`, `REFUND_REPLY_DRAFT` |
| Dispute   | `DISPUTE_CLASSIFICATION`, `EVIDENCE_GAP_ANALYSIS`, `EVIDENCE_PACKAGE_DRAFT`, `DEADLINE_RISK_SUMMARY`, `DISPUTE_RESPONSE_DRAFT` |

## Policy

`AgentModelPolicy` binds (agent, task_type) to a primary and fallback
provider/model, required capabilities, token limits, temperature, reasoning mode,
and `structured_output_required` / `knowledge_required` / `human_review_required`.

**All policies set `human_review_required=true`.** Model names are never hardcoded
in business logic — policies reference model ids, and the initial templates use
only the mock tiers (`mock-fast` / `mock-balanced` / `mock-advanced`).

## Suggested (config-driven) division of labour

Not hardcoded — expressed as policy configuration:

- **Fast / low-cost tier** for: high-frequency classification, language detection,
  simple summaries, routine reply drafts, initial evidence matching, low-risk
  structured extraction.
- **Advanced / reasoning tier** for: L4/L5 analysis, knowledge-conflict analysis,
  complex dispute evidence analysis, evidence-package review, multi-document
  synthesis, high-risk recommendation review, lesson/knowledge-change analysis.

## Routing priority

1. `AgentModelPolicy` (authoritative)
2. Required capabilities (must be satisfied by the provider)
3. Provider health / circuit state
4. Model enabled state
5. Context capacity (`max_input_tokens`)
6. Risk level (audit only — does not silently downgrade)
7. Budget policy (enforced upstream, never silently bypassed)
8. Fallback configuration

## Rules

- A user message can never override the routing policy.
- An agent can never modify its own model policy.
- Routing never trusts a model's self-reported capabilities.
- A missing model never silently degrades to an ungrounded answer; the router
  returns `NO_ELIGIBLE_MODEL`, writes an audit entry, and notifies the AI COO.
