# Anthropic Claude Integration (Phase 8)

## Configuration

| Env var | Purpose |
|---------|---------|
| `ANTHROPIC_API_KEY` | API key (backend only, never logged) |
| `ANTHROPIC_BASE_URL` | `https://api.anthropic.com` |
| `ANTHROPIC_DEFAULT_MODEL` | fallback model id (empty = none) |
| `ANTHROPIC_API_VERSION` | `2023-06-01` |
| `ANTHROPIC_WORKSPACE_ID` | optional |

## API contract (verify against live API before production)

- **Messages**: `POST {base}/v1/messages` — `model`, `max_tokens`, `messages`,
  optional `system`, `temperature`, `stream`. Headers: `x-api-key`,
  `anthropic-version`, `content-type`.
- **Model discovery**: `GET {base}/v1/models` → `{ data: [{ id, display_name, created_at }], has_more }`.
- **Token count**: `POST {base}/v1/messages/count_tokens`.

The provider maps these into the unified `LLMRequest` / `LLMResponse`. Model ids
are never hardcoded; they come from `ANTHROPIC_DEFAULT_MODEL`, discovery, or the
router.

## Structured output

`generate_structured` appends a strict-JSON instruction (from the schema's JSON
Schema) to the system prompt; the server re-validates the parsed JSON against the
Pydantic schema — the model's self-report is never trusted.

## Error mapping

429 → `RateLimitExceeded`; 401/403 → `LLMConfigurationError`; 404 →
`ModelUnavailable`; 5xx → `ProviderUnavailable`; timeout → `LLMTimeout`.

## Notes

- No model id is hardcoded anywhere; if `ANTHROPIC_DEFAULT_MODEL` is empty and no
  router policy names a model, the provider raises a configuration error.
- Workspace id is stored in config but no admin-specific header is sent by the
  current provider.
