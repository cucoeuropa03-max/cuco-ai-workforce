# Cumora Troubleshooting (Windows)

## Default mode is MOCK

`CUMORA_MODE=MOCK` is the safe default. The Agent Office page shows `MOCK` and
serves fixed DEMO data; no real Cumora is contacted.

## Symptom → fix

| Symptom | Fix |
|---------|-----|
| Agent Office shows `DISABLED` | Set `CUMORA_MODE=MOCK` (or configure LOCAL/REMOTE) and restart. |
| Rooms stay "Out of Sync" | Cumora unavailable — the outbox keeps retrying; check the Integration Health page. |
| Outbox events in Dead Letter | Retry manually via `POST /api/v1/integration-outbox/{id}/retry`. |
| Startup error "CUMORA_BASE_URL required" | Set `CUMORA_BASE_URL` or switch back to `MOCK`. |
| Webhook rejected | `CUMORA_WEBHOOK_ENABLED=false` by default; enable + set `CUMORA_WEBHOOK_SECRET`. |

## Local Cumora configuration

```
CUMORA_MODE=LOCAL
CUMORA_BASE_URL=http://localhost:8080
CUMORA_API_KEY=<token>
```
Fill real `external_channel_id` in `knowledge/config/cumora_channels.yaml`.

## Security notes

- API key never logged or returned; `.env` is git-ignored.
- `CUMORA_ENABLE_WRITE` and `CUMORA_ENABLE_AGENT_ENGINE` must stay `false` until
  a full governance review.
