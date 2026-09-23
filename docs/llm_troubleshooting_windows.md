# LLM Troubleshooting (Windows)

## Python / git not on PATH

After a winget install, `python`/`git` may not be on PATH in the Claude Code
shell. Refresh per command:

```powershell
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
```

Or call the venv interpreter directly: `backend\.venv\Scripts\python.exe`.

## Run migrations

```powershell
cd backend
.venv\Scripts\python.exe -m alembic upgrade head
.venv\Scripts\python.exe -m app.seed
```

## Run tests

```powershell
cd backend
.venv\Scripts\python.exe -m pytest -q
```

## "Agent lacks KNOWLEDGE_VIEW permission"

The knowledge layer gates retrieval on the `KNOWLEDGE_VIEW` permission. If a
long-lived dev DB was seeded before Phase 4, its agents may lack it. Re-seed, or
grant it once:

```python
from app.database.session import SessionLocal
from app.repositories.agent import SQLAlchemyAgentRepository
from app.models.permission import Permission
from sqlalchemy import select

with SessionLocal() as db:
    kv = db.scalar(select(Permission).where(Permission.permission_code == "KNOWLEDGE_VIEW"))
    for code in ["AGT-RET", "AGT-RFD", "AGT-DSP", "AGT-COO"]:
        agt = SQLAlchemyAgentRepository().get_by_code(db, code)
        if agt and kv not in agt.permissions:
            agt.permissions.append(kv)
    db.commit()
```

## "ANTHROPIC_API_KEY not configured"

The provider raises `LLMConfigurationError` when a key is missing. This is
expected in `MOCK` mode — the mock provider needs no key. Only switch
`LLM_MODE=ANTHROPIC`/`DEEPSEEK`/`HYBRID` after adding the key to `.env`.

## Endpoints

- `GET /api/v1/llm/providers` — provider health (no secrets).
- `POST /api/v1/llm/models/refresh` — re-run discovery.
- `POST /api/v1/cases/{id}/analyze` — run governed reasoning.

## Frontend build

```powershell
cd frontend
npx tsc --noEmit
npm run build
```

`next lint` has no ESLint config in this repo (pre-existing); the TypeScript check
and production build are the authoritative gates.
