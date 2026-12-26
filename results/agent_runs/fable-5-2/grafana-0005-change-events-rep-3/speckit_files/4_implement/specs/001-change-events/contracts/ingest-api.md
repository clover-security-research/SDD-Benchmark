# Contract: Ingest API (CI/CD tools → Grafana)

Covers FR-009 to FR-018, FR-020 to FR-022. Registered only when the `changeEvents` toggle is on; otherwise both routes return `404` like any unknown route.

No Grafana user, session, API key or service account token is needed or looked at. The delivery itself is the credential.

## Addresses

| Address | Used for |
|---|---|
| `POST {root_url}/api/change-events/ingest/{sourceUID}` | GitHub, GitLab, Generic |
| `POST {root_url}/api/change-events/ingest/{sourceUID}/argocd/{addressSecret}` | Argo CD only. `{addressSecret}` is a secret: shown once, rotatable, redacted in Grafana's logs and traces |

`{sourceUID}` is not a secret.

## Processing order

Each step either refuses the request or passes it on. Nothing is stored, queued, enriched or acted on before step 8.

1. **Rate limit.** Per source (default 600 per minute), or per client IP when the source is unknown. Over the limit → `429` with `Retry-After`.
2. **Body size.** Larger than `max_body_bytes` (default 1 MiB) → `413`.
3. **Recognise the format**, considering only formats enabled on the source, first match wins:
   1. `X-GitHub-Event` header present → GitHub
   2. `X-Gitlab-Event` header present → GitLab
   3. request arrived on the Argo CD address → Argo CD
   4. otherwise → Generic

   If no enabled format matches → `401`. `User-Agent` and body shape are never used. A request on the ordinary address is never Argo CD. A request that carries markers of two formats is handled as the first one in the list that the source accepts and must pass that format's authentication.
4. **Authenticate** (table below). Failure, or unknown source → `401` with one fixed body.
5. **Source state.** Disabled or in Recently deleted → `410`.
6. **Replay.** Same delivery identifier as an accepted delivery → `202` with `status: "duplicate"` and the original `eventId`; nothing else happens.
7. **Map and validate.** Unmapped event type → `202` with `status: "ignored"`, nothing stored. Invalid JSON → `400`. Field limits exceeded → `422` naming the field (see [data-model.md](../data-model.md)).
8. **Accept.** The delivery is stored and queued → `202` with `status: "accepted"` and `eventId`.

## Authentication per format

| Format | Credential | Check |
|---|---|---|
| GitHub | `X-Hub-Signature-256: sha256=<hex>` | HMAC-SHA256 of the raw body with the signing secret |
| GitLab | `X-Gitlab-Token: <token>` | Equal to the signing secret |
| Generic | `X-Grafana-Timestamp: <unix seconds>` and `X-Grafana-Signature: v1=<hex>` | HMAC-SHA256 of `<timestamp>.<raw body>` with the signing secret; timestamp within 5 minutes of server time |
| Argo CD | `{addressSecret}` path segment | Equal to the source's Argo CD address secret |

The current secret and, until it expires, the previous secret are both accepted. All comparisons are constant-time.

Delivery identifier used for replay protection: GitHub `X-GitHub-Delivery`; GitLab `X-Gitlab-Event-UUID` (body hash if absent); Generic signature plus timestamp; Argo CD body hash.

## Responses

| Status | Body | Meaning |
|---|---|---|
| `202` | `{"status":"accepted","eventId":"<uid>"}` | Stored; will be processed |
| `202` | `{"status":"duplicate","eventId":"<uid>"}` | Already accepted earlier |
| `202` | `{"status":"ignored"}` | Authenticated, event type not mapped |
| `400` | `{"message":"Invalid request body"}` | Not valid for the format |
| `401` | `{"message":"Unauthorized"}` | Unknown source, format not accepted, or credential missing, wrong or expired. The body never says which |
| `410` | `{"message":"Change source is not accepting deliveries"}` | Authenticated, but the source is disabled or deleted |
| `413` | `{"message":"Request body too large"}` | |
| `422` | `{"message":"Invalid field","field":"labels.team"}` | Limits exceeded; nothing truncated |
| `429` | `{"message":"Too many requests"}` + `Retry-After` | |

## Generic body

```json
{
  "kind": "deploy.started",
  "time": "2026-12-26T10:15:00Z",
  "message": "payments-api v2.14.3",
  "deploymentId": "payments-api-8841",
  "labels": { "service": "payments-api", "env": "prod" },
  "links": [{ "title": "Pipeline", "url": "https://ci.example.com/runs/8841" }],
  "commits": [{ "repoUrl": "https://github.com/acme/payments-api", "sha": "9f2c1e7" }]
}
```

`kind` and `message` are required. `kind` is one of `deploy.started`, `deploy.finished`, `deploy.failed`, `rollback`, `config.change`, `flag.change`, `custom`. `time` defaults to the time of receipt. Labels whose names start with `change_` are ignored. Unknown top-level properties are ignored.

## Mapping of tool events

| Format | Tool event | Kind | Deployment identifier |
|---|---|---|---|
| GitHub | `deployment` (created) | `deploy.started` | `deployment.id` |
| GitHub | `deployment_status`: `queued`, `pending`, `in_progress` | `deploy.started` | `deployment.id` |
| GitHub | `deployment_status`: `success` | `deploy.finished` | `deployment.id` |
| GitHub | `deployment_status`: `failure`, `error` | `deploy.failed` | `deployment.id` |
| GitHub | `push` to the repository's default branch | `custom` | none |
| GitHub | `release` (`published`) | `custom` | none |
| GitLab | `Deployment Hook`: `running` | `deploy.started` | `deployment_id` |
| GitLab | `Deployment Hook`: `success` | `deploy.finished` | `deployment_id` |
| GitLab | `Deployment Hook`: `failed`, `canceled` | `deploy.failed` | `deployment_id` |
| GitLab | `Push Hook` to the project's default branch | `custom` | none |
| GitLab | `Release Hook` (`create`) | `custom` | none |
| Argo CD | `sync-running` | `deploy.started` | `<app name>@<revision>` |
| Argo CD | `sync-succeeded`, `deployed` | `deploy.finished` | `<app name>@<revision>` |
| Argo CD | `sync-failed` | `deploy.failed` | `<app name>@<revision>` |
| Generic | as sent | as sent | as sent |

Everything else (other event types, other statuses, pushes to other branches, GitHub `workflow_run`) is acknowledged with `status: "ignored"`.

Derived labels (lowest precedence, see research R25): `env` from the deployment's environment (GitHub, GitLab); `service` from the repository short name (GitHub, GitLab) or the application name (Argo CD). Commit references come from the deployment SHA, the pushed commits or the synced revision together with the repository URL in the payload.

### Argo CD body

Argo CD notification templates are written by the user, so Grafana documents the template it expects in the setup instructions:

```json
{
  "event": "sync-running",
  "app": { "name": "payments-api", "namespace": "argocd" },
  "revision": "9f2c1e7c0d...",
  "repoUrl": "https://github.com/acme/payments-deploy",
  "time": "2026-12-26T10:15:00Z"
}
```

## Guarantees

- A refused delivery leaves no event, no annotation, no deploy-window change and no outgoing request (FR-013, SC-003).
- Processing re-checks the source state and each target organization at the time of writing; deliveries waiting for a source that was disabled or deleted are discarded (FR-015, FR-018).
- One log line per delivery: source UID, format, result. No body, secret, signature or Argo CD address (FR-064).
