# Contract: Ingest endpoint

**Endpoint**: `POST /api/change-events/ingest/{sourceUID}`
**Auth**: none from Grafana; the delivery authenticates with the source's signing secret (format-specific).
**Implemented in**: `pkg/services/changeevents/ingest/` (handler) and `pkg/services/changeevents/formats/`
(detection, authentication, mapping).

## Processing order and responses

| Step | Condition | Status | Body (JSON) | Written |
|---|---|---|---|---|
| 1 | `changeEvents` toggle off | 404 | `{"message":"not found"}` | nothing |
| 2 | body > 5 MiB (`MaxBytesReader`, before any HMAC over the full body) | 413 | `{"message":"payload too large"}` | metric only |
| 3 | unknown `sourceUID` | 404 | `{"message":"not found"}` | metric only |
| 3 | source `disabled` or `deleted` | 410 | `{"message":"gone"}` | delivery row (rejected, `source_gone`) |
| 4 | per-source rate limit exceeded | 429 + `Retry-After: <s>` | `{"message":"rate limited"}` | delivery row (rejected, `rate_limited`), metric |
| 5 | detect format (below) | — | — | — |
| 6 | authentication fails | 401 | `{"message":"unauthorized"}` | delivery row (rejected, reason code) |
| 7 | malformed JSON for detected format | 400 | `{"message":"invalid payload: <short reason>"}` | delivery row (rejected) |
| 7 | Generic with unknown `kind` | 400 | `{"message":"unknown kind","validKinds":[…]}` | delivery row (rejected) |
| 7 | unsupported event type / non-default-branch push | 202 | `{"result":"ignored","reason":"…"}` | delivery row (ignored) |
| 8 | duplicate (dedup key seen) | 202 | `{"result":"duplicate"}` | delivery row (duplicate) |
| 9 | accepted | 202 | `{"result":"accepted","eventUid":"…"}` | delivery row + job rows (one transaction) |

Response bodies never echo request content, secrets, or whether a 404 source exists in another state.
Rejected bodies are never persisted.

## Format detection (FR-010, first match wins)

1. Header `X-GitHub-Event` present → **github**
2. Header `X-Gitlab-Event` present → **gitlab**
3. `User-Agent` starts with `argocd-notifications` **or** JSON body has a top-level object `app` → **argocd**
4. Otherwise → **generic**

## Authentication (FR-011, FR-012, FR-013)

Each check is tried against the current secret, then the previous secret if `now < previous_secret_expires`.
All comparisons are constant-time.

| Format | Required headers | Check |
|---|---|---|
| github | `X-Hub-Signature-256: sha256=<hex>` | `hex(HMAC-SHA256(secret, body))` |
| gitlab | `X-Gitlab-Token: <secret>` | equality |
| generic | `X-Grafana-Change-Timestamp: <unix seconds>`, `X-Grafana-Change-Signature: v1=<hex>` | `|now − ts| ≤ 300 s` and `hex(HMAC-SHA256(secret, ts + "." + body))` |
| argocd | `X-Grafana-Change-Secret: <secret>` | equality; if header absent **and** `allowUnverifiedArgoCD=true` → accepted with `verified=false` |

Reason codes (stored on the delivery, shown in recent deliveries): `missing_signature`,
`invalid_signature`, `timestamp_out_of_window`, `missing_token`, `invalid_token`,
`unverified_not_allowed`.

The URL-only opt-in applies to the **argocd** format only. A request detected as github/gitlab/generic is
never authenticated by the Argo CD rule, and a request detected as argocd still needs the secret unless the
opt-in is on (US5-AC3/AC5).

## Mapping (FR-021)

| Format | Event (header / field) | Condition | Kind | deployment_id | Commit refs |
|---|---|---|---|---|---|
| github | `deployment` | — | `deploy.started` | `deployment.id` | `repository.html_url` + `deployment.sha` |
| github | `deployment_status` | `state` ∈ {`in_progress`,`queued`,`pending`} | `deploy.started` | `deployment.id` | same |
| github | `deployment_status` | `state=success` | `deploy.finished` | `deployment.id` | same |
| github | `deployment_status` | `state` ∈ {`failure`,`error`} | `deploy.failed` | `deployment.id` | same |
| github | `push` | `ref == refs/heads/<repository.default_branch>` | `custom` (`data.changeEvent.subtype=push`) | — | `repository.html_url` + each `commits[].id` (≤100) |
| github | `release` | `action=published` | `custom` | — | `repository.html_url` + tag's `target_commitish` if a SHA |
| gitlab | `Deployment Hook` | `status=running` / `success` / `failed`,`canceled` | `deploy.started` / `deploy.finished` / `deploy.failed` | `deployment_id` | `project.web_url` + `commit_url`'s SHA / `short_sha` resolved by enrichment |
| gitlab | `Push Hook` | `ref == refs/heads/<project.default_branch>` | `custom` | — | `project.web_url` + `commits[].id` |
| gitlab | `Release Hook` | `action=create` | `custom` | — | `project.web_url` + `commit.id` |
| argocd | `trigger`/`event` field: `on-sync-running` | — | `deploy.started` | `<app.metadata.name>@<app.status.operationState.syncResult.revision>` | `app.spec.source.repoURL` + revision |
| argocd | `on-sync-succeeded`, `on-deployed` | — | `deploy.finished` | same | same |
| argocd | `on-sync-failed` | — | `deploy.failed` | same | same |
| generic | body | — | as sent | as sent | as sent |

Anything else for a recognised format → 202 ignored. Delivery labels: generic `labels`, argocd `labels`
object in the template body; github/gitlab deliveries contribute `service` = repository name when the
source has no `service` default label (documented so users can override with default labels), and `env` =
`deployment.environment` / `environment` when present.

### Generic payload (JSON)

```json
{
  "kind": "deploy.started",
  "time": "2026-12-13T10:00:00Z",
  "message": "payments-api v2.14.3",
  "deploymentId": "payments-api-2.14.3-prod",
  "author": "luis.m",
  "labels": { "service": "payments-api", "env": "prod" },
  "links": [{ "title": "Pipeline", "url": "https://ci.example.com/run/123" }],
  "commits": [{ "repoUrl": "https://github.com/acme/payments", "sha": "a1b2c3d" }]
}
```

`kind` and `message` required; `time` defaults to receive time; unknown fields ignored.

### Argo CD notification template (documented in setup instructions)

```yaml
service.webhook.grafana-changes: |
  url: https://grafana.example.com/api/change-events/ingest/<sourceUID>
  headers:
  - name: X-Grafana-Change-Secret
    value: $grafana-change-secret   # read from argocd-notifications-secret
  - name: Content-Type
    value: application/json
# one template per trigger; the trigger name is a literal because Argo CD templates do not expose it
template.grafana-change-sync-running: |
  webhook:
    grafana-changes:
      method: POST
      body: |
        {"trigger":"on-sync-running","app":{{toJson .app}},"labels":{"service":"{{.app.metadata.name}}"}}
# …same for on-sync-succeeded, on-sync-failed, on-deployed
```
