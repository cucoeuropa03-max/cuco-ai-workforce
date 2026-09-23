# DeepSeek Integration (Phase 8)

## Configuration

| Env var | Purpose |
|---------|---------|
| `DEEPSEEK_API_KEY` | API key (backend only, never logged) |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` |
| `DEEPSEEK_DEFAULT_MODEL` | fallback model id (empty = none) |
| `DEEPSEEK_API_FORMAT` | `openai` (OpenAI-compatible) |

## API contract (verify against live API before production)

- **Chat completions**: `POST {base}/chat/completions` — `model`, `messages`,
  `max_tokens`, optional `temperature`, `stream`, `response_format`. Header:
  `Authorization: Bearer <key>`.
- **Model discovery**: `GET {base}/models` → `{ data: [{ id, object, owned_by }] }`.

The provider maps these into the unified `LLMRequest` / `LLMResponse`. Model ids
are never hardcoded.

## Structured output

`generate_structured` sets `response_format={"type": "json_object"}` and injects a
strict-JSON instruction into the system message; the server re-validates the
parsed JSON against the Pydantic schema.

## Error mapping

429 → `RateLimitExceeded`; 401/403 → `LLMConfigurationError`; 404 →
`ModelUnavailable`; 5xx → `ProviderUnavailable`; timeout → `LLMTimeout`.

## Notes

- DeepSeek does not expose a standalone token-count endpoint in this contract, so
  token counts are deterministic estimates unless the provider reports them.
- No model id is hardcoded; empty `DEEPSEEK_DEFAULT_MODEL` plus no router policy
  raises a configuration error.
