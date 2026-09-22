# WeKnora Integration (Phase 4)

## Integration goal

WeKnora is the **single source of truth** for enterprise knowledge. The CUCO
workbench does not re-implement vector databases, document parsing, RAG,
embedding, reranking, wikis, knowledge graphs or chunking. It only:

1. Requests knowledge retrieval through a single client abstraction.
2. Displays citations (source, version, snippet, score).
3. Persists a minimal, audit-safe **citation snapshot** (never the full body).
4. Controls which scopes each agent may search.
5. Classifies knowledge as usable (APPROVED) or not for formal advice.
6. Creates change proposals and, after human approval, performs a controlled write.
7. Records a full audit trail.
8. Degrades safely when WeKnora is unavailable.

CUCO's database stores only external references, retrieval records, snapshots,
access scopes, version identifiers, approval mappings, sync state, errors and
audit records — never a second copy of the knowledge corpus.

## Architecture

```
Controller (FastAPI endpoint)
    → KnowledgeService (facade)
        → KnowledgeSearchService / KnowledgePublicationService / ...
            → WeKnoraClient interface
                → MockClient | APIClient | MCPClient | DisabledClient
```

The client interface lives in `backend/app/integrations/weknora/base_client.py`
(`WeKnoraClient`). Every transport implements the same methods:

- `health_check()`
- `list_workspaces()`
- `list_knowledge_bases()`
- `get_knowledge_base(knowledge_base_id)`
- `search_knowledge(request)`
- `get_knowledge_item(knowledge_id)`
- `get_source_reference(reference_id)`
- `create_knowledge_draft(request)`
- `publish_approved_knowledge(request)`
- `get_operation_status(operation_id)`

Capabilities a backend does not support raise `UnsupportedOperationError` — the
client never fakes a result. The search pipeline is
`Case → Agent → Scope validation → Query → WeKnora → mapping → status
validation (APPROVED only) → citation snapshot → reference → audit`.

## Adapter design

| File | Responsibility |
|------|----------------|
| `base_client.py` | `WeKnoraClient` ABC + `DisabledWeKnoraClient` |
| `api_client.py` | HTTP transport for LOCAL/REMOTE (assumed REST contract) |
| `mcp_client.py` | MCP transport (interface only; not wired in this build) |
| `mock_client.py` | Deterministic DEMO data + the 12 test scenarios |
| `models.py` | Contract models shared by all transports |
| `mapper.py` | Raw payload → normalized hit; missing field → null/UNKNOWN |
| `exceptions.py` | `WeKnoraError` hierarchy |
| `health.py` | `HealthStatus` model |
| `factory.py` | Selects the transport from `WEKNORA_MODE` |

The API path/field shapes are **encapsulated in the adapter**, never in the
service layer. If the deployed WeKnora version differs from the assumed
contract, the API client raises `WeKnoraContractError` rather than faking a
success.

## API mode (`WEKNORA_MODE=REMOTE` / `LOCAL`)

`APIWeKnoraClient` talks to a real WeKnora REST deployment over HTTP. The
assumed contract (endpoints and field names) is documented inline in
`api_client.py` and **must be verified against the deployed WeKnora version**
before production use. `LOCAL` and `REMOTE` behave identically in code; the
distinction is operational (a local dev instance vs. a remote one).

## MCP mode

WeKnora exposes an MCP server for RAG over tool calls. `MCPWeKnoraClient`
implements the same interface but the MCP transport requires an MCP client
runtime that is **not bundled in this build**. Until it is wired in, every
method raises `UnsupportedOperationError` honestly. Enable with
`WEKNORA_ENABLE_MCP=true` (only alongside LOCAL/REMOTE).

## Mock mode (`WEKNORA_MODE=MOCK`, the default)

`MockWeKnoraClient` returns fixed, repeatable, DEMO-ONLY results marked
`DEMO — NOT PRODUCTION KNOWLEDGE`. It implements all 12 spec scenarios via
reserved query/payload keywords: `EMPTY`, `CONFLICT`, `UNDERREVIEW`,
`FORBIDDEN`, `TIMEOUT`, `UNAVAILABLE`, `DUPLICATE`, `NOVERSION`, plus write
scenarios `FAIL` and idempotent re-publish.

## Environment variables

See `.env.example`. Key variables: `WEKNORA_MODE` (default `MOCK`),
`WEKNORA_BASE_URL`, `WEKNORA_API_KEY`, `WEKNORA_WORKSPACE_ID`,
`WEKNORA_TIMEOUT_SECONDS`, `WEKNORA_MAX_RETRIES`, `WEKNORA_VERIFY_SSL`,
`WEKNORA_DEFAULT_LANGUAGE`, `WEKNORA_ENABLE_WRITE` (default `false`),
`WEKNORA_ENABLE_MCP` (default `false`).

## Connection configuration

The base URL is read **only** from configuration — a request can never override
it (SSRF guard). The API key is held in memory, never logged and never returned
to the frontend. External `source_url` values are shown as clickable links only
after validation.

## Data mapping

`mapper.py` is the single place where a raw WeKnora item is normalized into the
18 metadata fields (`external_knowledge_id`, `external_knowledge_base_id`,
`external_workspace_id`, `title`, `category`, `scope_code`, `platform`,
`case_type`, `language`, `version`, `status`, `effective_date`, `expiry_date`,
`owner`, `approved_by`, `source_url`, `source_type`, `tags`, `content_hash`,
`last_synced_at`). Missing fields map to `null`/`UNKNOWN` — never invented.
Only `APPROVED` knowledge may back a formal recommendation.

## Failure handling

- No approved knowledge → `NO_RELIABLE_KNOWLEDGE` (no fabricated conclusion).
- Conflicting sources → `KNOWLEDGE_CONFLICT` (escalate, never auto-pick).
- WeKnora down / timeout → `KNOWLEDGE_SERVICE_UNAVAILABLE` (no fake result;
  case and approval modules keep running).
- `DISABLED` mode → the platform starts, knowledge features report unavailable.

## Write control

Writes are OFF by default. A publication runs only when **all** of the following
hold: `WEKNORA_ENABLE_WRITE=true`; a `KNOWLEDGE_APPROVAL` exists and is
`APPROVED`; the decision was made by a human; the target scope is `writable`;
the `payload_hash` matches the approved payload; it has not already been
published (idempotent); and the actor is human. Any missing condition raises a
governance violation. Agents can never publish. Deletion of formal knowledge is
not supported.

## Version compatibility

The adapter assumes a specific WeKnora REST contract. If the deployed version
diverges, `WeKnoraContractError` surfaces the mismatch so it can be fixed in the
adapter — the system never silently fabricates success.
