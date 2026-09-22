# Knowledge Scope Matrix

The scope matrix is configured in
`knowledge/config/weknora_collections.yaml` (source of truth) and enforced by
`KnowledgeAccessService`. Agents are referenced by `employee_code`. A request
can narrow the applied scopes but can never widen them. `can_publish` is always
`false` for agents — only humans publish.

Legend: **S** = searchable, **V** = view source, **P** = propose change.

| Scope | AI COO (AGT-COO) | Return (AGT-RET) | Refund (AGT-RFD) | Dispute (AGT-DSP) | Writable |
|-------|:---:|:---:|:---:|:---:|:---:|
| CUCO-SOP | S·V·P | S·V·P | S·V·P | S·V·P | no |
| CUCO-MIRAVIA-RULES | S·V·P | S·V·P | S·V·P | S·V·P | no |
| CUCO-ALIEXPRESS-RULES | S·V·P | S·V·P | S·V·P | S·V·P | no |
| CUCO-RETURNS | S·V·P | S·V·P | — | — | no |
| CUCO-REFUNDS | S·V·P | — | S·V·P | — | no |
| CUCO-DISPUTES | S·V·P | — | — | S·V·P | no |
| CUCO-APPROVAL-POLICIES | S·V·P | — | S·V·P | — | no |
| CUCO-RISK-POLICIES | S·V·P | — | — | S·V·P | no |
| CUCO-APPROVED-CASES | S·V·P | S·V·P | S·V·P | S·V·P | yes |
| CUCO-LESSONS | S·V·P | S·V·P | S·V·P | S·V·P | yes |

Additional per-agent rules (beyond the matrix):

- **AI COO** may search all ten domains; may not publish, delete or overwrite
  history, or bypass Knowledge Approval.
- **Return Agent** may not search refund internal analysis, dispute strategy
  content, out-of-scope risk policy, or other sensitive domains.
- **Refund Agent** may additionally search `CUCO-APPROVAL-POLICIES` and
  approved refund cases/lessons.
- **Dispute Agent** may additionally search `CUCO-RISK-POLICIES` and approved
  dispute cases/lessons.

Case-type and platform filters narrow the matrix further at search time (e.g.
`CUCO-MIRAVIA-RULES` applies only to `Miravia`; `CUCO-RETURNS` only to `RETURN`
cases). Only `APPROVED` knowledge is returned as usable.
