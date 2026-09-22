# Data Minimization for Learning

Learning records must not carry unnecessary customer personal data.

## Must be removed (redacted) before a lesson/proposal is created

Customer name, email, phone, full address, ID documents, bank-card numbers,
payment-credential sensitive fields, platform login, API keys, passwords,
verification codes. Order numbers are replaced by the internal case reference by
default.

## May be retained

The minimum needed for business judgment: platform case reference (only when
explicitly allowed in config), case type, SOP code, knowledge references and
versions, the AI output and the anonymized human final decision.

## Anonymization failure

`DataMinimizationService` redacts deterministic patterns (email, phone, card,
credentials, verification codes, order refs). If a sensitive pattern remains
after redaction, the knowledge proposal submission is **blocked** and the lesson
is set to `NEED_INFORMATION` (or blocked), with an audit record.

## Audit rules

Every learning write is audited; the API never returns raw customer data; the
`learning_rules.yaml` privacy section drives the redaction (no real data, no API
keys).

## Case publication requirements

Approved-case knowledge and lessons must be anonymized before publication to
`CUCO-LESSONS` or any formal domain.
