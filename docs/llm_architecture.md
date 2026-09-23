# LLM Intelligence Layer — Architecture (Phase 8)

The Phase 8 LLM layer introduces a **unified, auditable, switchable, degradable**
intelligence layer on top of the existing Case / Workflow / Approval / Knowledge /
Learning stack. Every model call happens in the FastAPI backend; the browser never
calls a provider directly and never sees an API key.

## Provider architecture

```
Controller (API) → LLMService → AgentReasoningService
                                     ├── ModelRouter ──────── AgentModelPolicy + ModelRegistry
                                     ├── PromptSecurityService
                                     ├── DataMinimizationService
                                     ├── KnowledgeService (WeKnora) ── approved + scoped only
                                     ├── CitationValidator
                                     ├── StructuredOutputValidator
                                     └── ProviderRegistry ──── LLMProvider (mock | anthropic | deepseek)
```

`LLMProvider` is the single abstraction (`app/integrations/llm/base_provider.py`):

- `health_check()` / `list_models()` / `get_model()`
- `count_tokens()` / `generate()` / `generate_structured()` / `stream()`
- `supports_capability()` / `get_usage()`

Three providers implement it: `MockLLMProvider` (default, deterministic, DEMO),
`AnthropicLLMProvider`, `DeepSeekLLMProvider`. A capability a provider does not
support raises `UnsupportedCapability` — never a fabricated result.

### Run modes

`LLM_MODE` ∈ `MOCK | ANTHROPIC | DEEPSEEK | HYBRID | DISABLED` (default `MOCK`).
`DISABLED` keeps the platform up and fails reasoning safely.

## Model registry

- `ModelDiscoveryService` queries each provider for its current model list and
  reconciles it into `llm_model_configurations`.
- Discovery is cached, expires, is admin-refreshable, keeps the last-good cache on
  failure, and **never fabricates a model**.
- `LLMModelConfiguration` carries admin-set `quality_tier` / `cost_tier` /
  `latency_tier` (never guessed), allowed agents/task types, and a fallback model.

## Model router

`ModelRouter.route()` returns a `RouteResult` (provider, model, fallback chain,
human-review flag, policy id, config version). Routing order:

1. `AgentModelPolicy`  2. required capabilities  3. provider health
4. model enabled       5. context capacity       6. risk level (audit only)
7. budget (enforced upstream)                    8. fallback config

When no eligible model exists the result is `NO_ELIGIBLE_MODEL`; the caller must
not fabricate a business conclusion.

## Agent reasoning service

`AgentReasoningService` is the **only** path by which an agent produces an LLM
output. Agents never call a provider directly. Pipeline:

Case → Agent → Task type → Model policy → Prompt template → WeKnora retrieval →
Context builder → Data minimization → Prompt security → Router → Provider →
Structured-output validation (one repair) → Citation validation → Governance
validation → Recommendation → Human review → Audit.

## Structured output

All business reasoning returns structured JSON matching one of the ten governed
schemas in `app/integrations/llm/structured_output.py`. Schemas reject high-risk
action fields, validate enums / risk level / approval / human-review flags, and
validate `knowledge_references` / `missing_information` / `prohibited_actions`.

## WeKnora relationship

The model never holds WeKnora keys and never writes WeKnora. Retrieval is:
scope validation → approved filtering → citation snapshot → context builder.
Only APPROVED, in-scope knowledge is injected.

## Cumora relationship

Cumora surfaces reasoning activity (started / retrieved / model selected /
recommendation generated / validation failure / fallback / human review) without
ever showing the system prompt, raw prompt, or hidden reasoning.

## Human review relationship

Every business output is a `Recommendation` with `human_review_required=true`.
The governance layer overrides any model `false` back to `true` and records a
violation. A model can never approve, execute, or bypass governance.

## Failure & fallback

- **Fallback** is allowed only for transient errors (unavailable, 429, controlled
  5xx, timeout, model unavailable, circuit open). It never reduces human review
  or risk level.
- **Never fallback** on schema failure, governance violation, prompt injection,
  PII failure, knowledge conflict, unsupported claim, permission denied, budget.
- A per-provider **circuit breaker** (CLOSED/OPEN/HALF_OPEN) pauses requests and
  uses an allowed fallback after repeated failures.
