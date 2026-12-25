# Contract: Public ingest endpoint

`POST /api/change-events/ingest/{sourceUID}/{token}` — no Grafana session, API key or token. Route is registered only when toggle `changeEvents` is on (otherwise 404).

## Format detection (first match wins)
1. Header `X-GitHub-Event` → GitHub
2. Header `X-Gitlab-Event` → GitLab
3. User-Agent prefix `argocd-notifications` or top-level `app` object → Argo CD
4. Otherwise Generic

## Authentication (derived from detected format and source config; never relaxed)

| Format | Credential | Check |
|---|---|---|
| GitHub | `X-Hub-Signature-256: sha256=<hex>` | HMAC-SHA256(secret, raw body), constant time |
| GitLab | `X-Gitlab-Token` | equals secret, constant time |
| Generic | `X-Grafana-Timestamp`, `X-Grafana-Signature: <hex>` | HMAC-SHA256(secret, `<ts>.<body>`); ts within ±5 min |
| Argo CD | URL `token` only | allowed only if source type is `argocd` or `accept_argocd=true` |

All formats also require a valid URL `token`. Current secret, or previous secret within its 24 h validity, is accepted.

## Supported deliveries
- GitHub: `deployment`, `deployment_status`, `push` (default branch), `release`; other events → 200 ignored.
- GitLab: Deployment, Push (default branch), Release hooks.
- Argo CD: `on-sync-running`→deploy.started, `on-sync-succeeded`/`on-deployed`→deploy.finished, `on-sync-failed`→deploy.failed.
- Generic JSON: `kind`, `message`, `time` (RFC 3339 or unix s), `deployment_id`, `labels` (object), `links` (array of `{title,url}`), `commits` (array of `{sha, repo_url}`).

## Responses

| Status | Body | When |
|---|---|---|
| 202 | `{"status":"accepted","event_id":"..."}` | queued |
| 200 | `{"status":"ignored"}` | authenticated, recognised format, unsupported event |
| 400 | `{"message":"invalid request"}` | malformed/empty/non-JSON, stale Generic timestamp |
| 401 | `{"message":"unauthorized"}` | unknown source, wrong token, missing/bad signature (identical body and similar timing) |
| 410 | `{"message":"gone"}` | source disabled or deleted (after token match) |
| 413 | | body above `max_body_bytes` |
| 429 | `Retry-After` | per-source rate limit (authenticated only) or per-client failed-auth limit |

Side effects only on 202: queue row. No outbound request, event or silence on any other status.
