# Webhook delivery contract

`POST /api/change-events/ingest/{token}` accepts JSON, with a 2 MiB request limit. The opaque URL is a credential. Use HTTPS outside local development and redact the URL path in access logs and traces. Delivery requires provider authentication below.

| Detection order | Authentication | Normalization |
| --- | --- | --- |
| `X-GitHub-Event` present | `X-Hub-Signature-256: sha256=<hex>`, HMAC-SHA256 over exact body | `deployment` starts. `deployment_status` uses the deployment ID and maps queued, pending and in-progress to start, success to finish, and failure/error to failure. Inactive is ignored. Default-branch push and release are custom. |
| `X-Gitlab-Event` present | Constant-time match of `X-Gitlab-Token` | Deployment Hook uses deployment ID and maps running to start, success to finish, failed/canceled to failure. Other states are ignored. Default-branch Push Hook and Release Hook are custom. |
| Argo CD notification user agent or top-level `application` object | URL credential | Supply a top-level `trigger` and `application` in the setup template. `sync-running` starts, `sync-succeeded` and `deployed` finish, and `sync-failed` fails. Use application name and sync revision as the deployment key when both exist. |
| Generic | `X-Grafana-Change-Timestamp` (Unix seconds) and `X-Grafana-Change-Signature: sha256=<hex>`. HMAC-SHA256 over ASCII timestamp, a literal dot and exact body bytes. Require absolute clock skew at most 300 seconds. | Accept one of the seven kinds in FR-008. |

Headers are case insensitive. Detect before choosing the credential verifier and reject invalid credentials without fallback. For signed formats accept the current key or the previous key while its grace deadline is in the future. For provider pushes use the named default branch from repository/project metadata and an exact `refs/heads/` match. Take provider timestamps and repository/revision from their respective event fields when available. Unsupported actions and non-default pushes are ignored after authentication. Missing deployment identity never blocks a valid base event.

Generic example body:

```json
{"kind":"deploy.started","message":"Rolling out checkout","occurredAt":"2026-12-08T12:00:00Z","deploymentId":"run-123","labels":{"service":"checkout","environment":"prod"},"commits":[{"repository":"https://github.com/example/checkout","revision":"abc123"}]}
```

Require kind and nonempty message. Optional fields include `occurredAt` (RFC 3339), `deploymentId`, string-valued `labels`, `commits` and `links` (display title and HTTP(S) URL). Reject malformed supported deliveries, invalid typed fields and reserved label keys. Render external links with scheme validation and normal text escaping.

| Result | HTTP | Response |
| --- | --- | --- |
| Durable acceptance | 202 | `{"eventId":"…"}` |
| Authenticated unsupported event | 202 | `{"ignored":true}` |
| Invalid credentials | 401 | Generic authentication error |
| Malformed supported delivery | 400 | Safe validation error |
| Oversized body | 413 | Safe validation error |
| Unknown or purged URL | 404 | Generic missing-source error |
| Disabled source or elapsed delete retention | 410 | Generic unavailable-source error |
| Source quota exceeded | 429 | Include `Retry-After` |
| Cannot durably accept | 503 | Retriable failure |

Reuse the accepted event ID for matching native provider delivery IDs or an optional Generic `Idempotency-Key`, scoped by source and format, while the acceptance record is retained. A reused key with conflicting body returns 409. Explicit replay omits the idempotency key (or uses a fresh native delivery ID).
