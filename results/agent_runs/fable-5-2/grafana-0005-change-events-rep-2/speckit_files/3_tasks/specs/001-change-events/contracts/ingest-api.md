# Contract: Ingest API (deliveries from tools)

Unauthenticated in the Grafana sense: no session, API key or service-account token is required or
honoured (FR-024). The credential is the source's signing secret or its Argo CD ingest URL.
All routes answer 404 when the `changeEvents` toggle is off.

## Endpoints

| Method and path | Formats | Authentication |
|---|---|---|
| `POST /api/change-events/ingest/{sourceUID}` | GitHub, GitLab, Generic | signing secret |
| `POST /api/change-events/ingest/{sourceUID}/argocd/{token}` | Argo CD only | `{token}` path segment |

Request body: JSON, at most 1 MB.

## Format recognition (standard URL)

1. `X-GitHub-Event` header present → GitHub.
2. else `X-Gitlab-Event` header present → GitLab.
3. else → Generic.

The Argo CD format is never selected on the standard URL, whatever the request contains.

## Authentication per format

| Format | Material | Check |
|---|---|---|
| GitHub | `X-Hub-Signature-256: sha256=<hex>` | HMAC-SHA256(signing secret, raw body) |
| GitLab | `X-Gitlab-Token: <secret>` | equals signing secret |
| Generic | `X-Grafana-Timestamp: <unix seconds>`, `X-Grafana-Signature: sha256=<hex>` | timestamp within ±300 s of server time; HMAC-SHA256(signing secret, timestamp + "." + raw body) |
| Argo CD | `{token}` in the path | equals the source's Argo CD token |

Current and, during a grace period, previous credentials are accepted. Comparisons are constant
time. Authentication is performed on the raw bytes before the body is parsed.

## Generic body

```json
{
  "id": "optional delivery id, used for duplicate detection",
  "kind": "deploy.started | deploy.finished | deploy.failed | rollback | config.change | flag.change | custom",
  "time": "RFC 3339, optional (defaults to receive time)",
  "message": "string",
  "deploymentId": "string, optional",
  "labels": { "service": "payments-api", "env": "prod" },
  "links": [ { "title": "Pipeline", "url": "https://…" } ],
  "commits": [ { "repo": "https://github.com/org/repo", "sha": "abc1234" } ]
}
```

Unknown fields are ignored. A delivery cannot name organizations, sources or the test flag.

## Tool event mapping

| Format | Tool event | Kind | Deployment identifier |
|---|---|---|---|
| GitHub | `deployment` | `deploy.started` | deployment ID |
| GitHub | `deployment_status` (`success` / `failure`,`error` / `in_progress`,`queued`) | `deploy.finished` / `deploy.failed` / `deploy.started` | deployment ID |
| GitHub | `push` to the default branch | `custom` | — |
| GitHub | `release` (published) | `custom` | — |
| GitLab | `Deployment Hook` (`running` / `success` / `failed`,`canceled`) | `deploy.started` / `deploy.finished` / `deploy.failed` | deployment ID |
| GitLab | `Push Hook` to the default branch | `custom` | — |
| GitLab | `Release Hook` | `custom` | — |
| Argo CD | sync running | `deploy.started` | app name + sync revision |
| Argo CD | sync succeeded / deployed | `deploy.finished` | app name + sync revision |
| Argo CD | sync failed | `deploy.failed` | app name + sync revision |

Any other authenticated event of a recognised format is accepted and dropped.

## Responses

| Status | When | Body |
|---|---|---|
| 202 | accepted and queued | `{"status":"accepted","eventUid":"…"}` |
| 202 | duplicate of an accepted delivery | same, with the original `eventUid` |
| 202 | authenticated but unsupported event type | `{"status":"dropped"}` |
| 400 | body is not valid JSON, or required Generic fields missing (after authentication) | `{"message":"…"}` |
| 401 | authentication missing or wrong, timestamp outside the window, or format not accepted by the source | `{"message":"Unauthorized"}` (identical in all these cases) |
| 404 | unknown source UID, or toggle off | `{"message":"Not found"}` |
| 410 | source disabled or deleted | `{"message":"Gone"}` |
| 413 | body larger than 1 MB | — |
| 422 | label limits exceeded (after authentication) | `{"message":"too many labels"}` etc. |
| 429 | per-source rate limit, or failed-authentication throttle | `Retry-After` header |

Guarantees:

- Any response other than 202 `accepted` leaves no event, no enrichment request and no silence
  change (FR-020, SC-003).
- Error bodies never include the source name, organization, accepted formats or any credential.
- The `{token}` segment is replaced by a placeholder in Grafana's request logs and traces.
