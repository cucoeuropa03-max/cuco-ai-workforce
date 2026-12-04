# Deploying the customer-service workbench (agent.tiojose.es)

This repository is deployed by `.github/workflows/deploy-ai-workforce.yml` in
[`cucoeuropa03-max/tiojose-commerce`](https://github.com/cucoeuropa03-max/tiojose-commerce)
because the Azure OIDC app registration only trusts that repository.

- Workbench: `https://agent.tiojose.es/customer-service` (custom domain pending DNS)
- Azure FQDN: `https://ca-cuco-agent-web-prod.agreeableground-8223215b.spaincentral.azurecontainerapps.io/customer-service`
- Only customer service is enabled: `APP_MODULES=customer_service`; the frontend
  nav is a single **客服工作台** entry and the backend routes only `/api/v1/cs/*`
  plus `/health`.

## Runtime

| Piece | Detail |
|---|---|
| Web | Next.js 15, public Container App, HTTP Basic auth |
| API | FastAPI, **internal** Container App, not internet-reachable |
| DB | PostgreSQL `cuco_agent` on `psql-tiojose-prod` (Alembic at startup) |
| Secrets | DeepSeek key read from the existing TIO JOSE API app; Basic auth password in `kv-tiojose-prod` |
| Knowledge | WeKnora `http://101.33.227.20`, KB `39f05ffa-71aa-4589-ac60-29018beda152` |

The browser only calls same-origin `/api/*`; Next.js rewrites those requests to
the internal API FQDN. CORS is never involved and the API has no public ingress.

## Customer-service flow

1. Staff paste the buyer message from the marketplace seller backend.
2. **AI 生成回复草稿** (DeepSeek + approved CUCO knowledge).
3. **打开卖家后台** opens Miravia/AliExpress; the human sends the reply there.
4. **我已在卖家后台发送** records the final text and syncs the redacted Q&A to
   WeKnora. Drafts never reach the knowledge base.

## WeKnora API key

The running deployment is `WEKNORA_MODE=DISABLED` until a valid API key is
supplied. Create one in WeKnora (Settings → API keys) with `retrieve` + `ingest`
scope and run the deployment workflow with the `weknora_api_key` input. The
value previously provided (`9f05ffa-...`) is the knowledge-base ID with the
leading `3` missing, not an API key.

## CI

`.github/workflows/ci.yml` runs the backend tests and a production frontend
build on every push.
