# Contract: Ingest API

`POST /api/change-events/ingest/{sourceUid}`

No Grafana session or token. Implements FR-010 to FR-020.

## Checks, in order

| # | Check | Failure |
|---|---|---|
| 1 | `changeEvents` is on | `404` |
| 2 | Body is at most 1 MiB | `413` |
| 3 | Source exists | `404` |
| 4 | Source is active | `410` |
| 5 | Detected format is enabled on the source | `403` |
| 6 | Credential for that format is valid | `401`, or `429` once the failure allowance is used up |
| 7 | Source is within its allowance (600 per minute) | `429` with `Retry-After` |
| 8 | JSON content type | `415` |
| 9 | Body is valid JSON for the format | `400` |

Failing any check stores nothing. A valid delivery is never refused because of other callers' failures.

## Format detection

1. `X-GitHub-Event` present → GitHub
2. `X-Gitlab-Event` present → GitLab
3. `User-Agent` starts with `argocd-notifications`, or the body has a top-level `app` object → Argo CD
4. Otherwise → Generic

## Credentials

| Format | Requirement |
|---|---|
| GitHub | `X-Hub-Signature-256: sha256=<hex>`, HMAC-SHA256 of the exact body with the signing secret |
| GitLab | `X-Gitlab-Token` equals the signing secret |
| Generic | `X-Grafana-Signature: t=<unix seconds>,v1=<hex>`, HMAC-SHA256 of `<t>.<body>`; `t` within 5 minutes |
| Argo CD | `?key=<ingest key>` in the URL |

- During rotation the previous credential is accepted until it expires.
- A format with no configured credential is refused.
- Repeated signature headers are refused.
- `key` is honoured only for Argo CD. It is removed from the request before tracing and logging.

## Responses

| Status | Body |
|---|---|
| `202` accepted | `{"status":"accepted","eventId":"<uid>"}` |
| `202` duplicate | `{"status":"duplicate","eventId":"<original uid>"}` |
| `202` unsupported event type | `{"status":"ignored"}` |
| Error | `{"message":"<fixed text>"}`. No credential, expected signature or body content |

## Mapping

| Format | Delivery | Kind | Deployment ID | Event time |
|---|---|---|---|---|
| GitHub | `deployment` (`created`) | `deploy.started` | `deployment.id` | `deployment.created_at` |
| | `deployment_status` `in_progress` | `deploy.started` | `deployment.id` | `deployment_status.created_at` |
| | `deployment_status` `success` | `deploy.finished` | same | same |
| | `deployment_status` `failure`, `error` | `deploy.failed` | same | same |
| | `push` to the default branch | `custom` | – | time received, since commits can be much older than the push |
| | `release` `published` | `custom` | – | `release.published_at` |
| GitLab | Deployment Hook `running` | `deploy.started` | `deployment_id` | `status_changed_at` |
| | Deployment Hook `success` | `deploy.finished` | same | same |
| | Deployment Hook `failed`, `canceled` | `deploy.failed` | same | same |
| | Push Hook to the default branch | `custom` | – | time received |
| | Release Hook `create` | `custom` | – | `released_at` |
| Argo CD | `on-sync-running` | `deploy.started` | `<app>@<revision>` | template `time` |
| | `on-sync-succeeded`, `on-deployed` | `deploy.finished` | same | same |
| | `on-sync-failed` | `deploy.failed` | same | same |

Every other type, action or status is ignored. A branch deletion push is ignored.

Labels taken from the delivery: GitHub and GitLab deployments supply `env` from the environment name. `service` comes from `deployment.payload.service` when it is a string, otherwise from the default labels. Argo CD labels come from the template's `labels` object.

## Generic format

```json
{
  "kind": "deploy.started",
  "time": "2026-12-25T10:00:00Z",
  "message": "payments-api v2.14.3",
  "deploymentId": "build-812",
  "labels": { "service": "payments-api", "env": "prod" },
  "links": [{ "title": "Pipeline", "url": "https://ci.example.com/812" }],
  "commits": [{ "repository": "https://github.com/acme/payments", "sha": "<40 hex>" }],
  "author": "luis.m"
}
```

Only `kind` and `message` are required. `kind` is one of the seven in FR-021. Unknown fields are ignored. Limits are in the [data model](../data-model.md#event-validation).

## Argo CD template

The setup instructions supply this template, which Argo CD does not send by default:

```json
{
  "id": "<app uid>/<trigger>/<operation started at>",
  "trigger": "on-sync-running",
  "time": "<RFC 3339>",
  "app": { "name": "payments-api", "namespace": "argocd", "repoURL": "https://…", "revision": "<sha>" },
  "labels": { "service": "payments-api", "env": "prod" },
  "message": "…"
}
```
