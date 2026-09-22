# WeKnora Troubleshooting (Windows)

## Default mode is MOCK

`WEKNORA_MODE=MOCK` is the safe default. The Knowledge, Knowledge Search and
WeKnora Integration pages show a **MOCK KNOWLEDGE MODE** banner and serve fixed
DEMO data. No real WeKnora deployment is contacted.

## Symptom → cause → fix

| Symptom | Cause | Fix |
|---------|-------|-----|
| Knowledge page shows `KNOWLEDGE DISABLED` | `WEKNORA_MODE=DISABLED` | Set `WEKNORA_MODE=MOCK` (or configure LOCAL/REMOTE) in `.env` and restart. |
| Search returns "Service unavailable" | `TIMEOUT`/`UNAVAILABLE` scenario, or WeKnora is down | In MOCK this is the scenario keyword; in LOCAL/REMOTE check `WEKNORA_BASE_URL` reachability. |
| `WEKNORA_BASE_URL is required` error at startup | `WEKNORA_MODE=LOCAL/REMOTE` with empty base URL | Set `WEKNORA_BASE_URL` or switch back to `MOCK`. |
| Publication rejected (403) | A governance condition failed | Check: `WEKNORA_ENABLE_WRITE=true`, approval type/status, human actor, writable target scope, unchanged payload hash. |
| "Requires Configuration" on every domain | External ids are placeholders | Replace `REQUIRES_CONFIGURATION` in `knowledge/config/weknora_collections.yaml` with real WeKnora ids. |
| Frontend can't reach the API | Backend not running / wrong URL | Start the backend and set `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`). |

## Local WeKnora configuration

1. Start a local WeKnora instance.
2. In `.env`, set:
   ```
   WEKNORA_MODE=LOCAL
   WEKNORA_BASE_URL=http://localhost:8080
   WEKNORA_API_KEY=<token>
   WEKNORA_WORKSPACE_ID=<id>
   ```
3. Fill the real external ids in `knowledge/config/weknora_collections.yaml`.
4. Restart the backend and confirm the Knowledge page shows **LOCAL WEKNORA**.

## Python / git on PATH

After a fresh `winget` install, `python`/`git` may not be on PATH in the Claude
Code shell. Refresh per command:

```powershell
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
```

## Running the backend tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest
```

## Applying migrations

```powershell
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
```

## Security notes

- The API key is never logged or returned by any endpoint.
- `.env` is git-ignored; never commit it.
- `WEKNORA_ENABLE_WRITE` must stay `false` until a full governance review.
- A request can never override the configured base URL.
