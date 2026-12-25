# Contract: Ingest API

Used by CI/CD tools. No Grafana session, API key or service account token is needed or looked at. Registered only when the `changeEvents` toggle is on.

## Endpoints

| Method | Path | Credential |
|---|---|---|
| `POST` | `/api/change-events/ingest/:sourceUid` | Signature or token of a signed format (GitHub, GitLab, Generic) |
| `POST` | `/api/change-events/ingest/:sourceUid/argocd/:token` | The `:token` path segment (Argo CD URL secret); only when the source has Argo CD deliveries switched on |

The standard URL alone is never a credential. The Argo CD URL accepts only Argo CD-format bodies.

## Authentication (decided before the body is parsed)

On the standard URL the mechanism is chosen from headers only:

| Condition | Required | Check |
|---|---|---|
| `X-GitHub-Event` header present | `X-Hub-Signature-256: sha256=<hex>` | HMAC-SHA256 of the raw body with the signing secret |
| else `X-Gitlab-Event` header present | `X-Gitlab-Token: <secret>` | Equal to the signing secret |
| else | `X-Grafana-Signature: t=<unix>,v1=<hex>` | `v1` = HMAC-SHA256 of `<t>.<raw body>`; `t` within 5 minutes of server time |

- The current secret is accepted, and the previous one until the rotation grace period ends.
- Comparisons are constant time and do not depend on the length of the presented value.
- All failures give the same response: `401` with body `{"message":"Unauthorized"}`.

## Format recognition (after authentication, picks the parser)

1. `X-GitHub-Event` header → GitHub
2. `X-Gitlab-Event` header → GitLab
3. `User-Agent` starting with `argocd-notifications`, or a JSON body with a top-level `app` object → Argo CD
4. otherwise → Generic

## Responses

| Status | When | Body |
|---|---|---|
| `202` | Authenticated and recorded (or held for a source in Recently deleted) | `{"status":"accepted","eventId":"<uid>"}` |
| `202` | Authenticated repeat of an earlier delivery | `{"status":"accepted","eventId":"<original uid>"}` |
| `202` | Authenticated, event type not mapped | `{"status":"accepted"}` |
| `400` | Authenticated, but not valid JSON, not the recognised shape, or over a label/field limit | `{"message":"<what is wrong>"}` |
| `401` | Authentication failed, for any reason | `{"message":"Unauthorized"}` |
| `404` | Unknown or permanently removed source; toggle off | `{"message":"Not found"}` |
| `410` | Source disabled | `{"message":"Gone"}` |
| `413` | Body larger than `max_body_bytes` | `{"message":"Payload too large"}` |
| `429` | Source over its per-minute limit, or caller over the failed-attempt limit | `{"message":"Too many requests"}`, with `Retry-After` |

Nothing is stored and no deploy window is touched for any status other than `202` with an `eventId`.

Error bodies never echo request content.

## Generic format body

```json
{
  "kind": "deploy.started",
  "message": "payments-api v2.14.3",
  "time": "2026-12-24T10:15:00Z",
  "deploymentId": "run-88213",
  "labels": { "service": "payments-api", "env": "prod" },
  "links": [{ "title": "Pipeline", "url": "https://ci.example.com/run/88213" }],
  "commits": [{ "repoUrl": "https://github.com/acme/payments-api", "sha": "9f2c1e7" }]
}
```

- Every field is optional. A missing or unknown `kind` becomes `custom`.
- `time` more than 5 minutes in the future is replaced by the receive time.
- Labels starting with `change_` are dropped. Limits are in [data-model.md](../data-model.md#limits-single-place-of-truth-for-validation).
- Unknown fields are ignored. No field can mark an event as a test or make it eligible for a deploy window.

## Provider mappings

| Format | Provider event | Kind | Deployment ID |
|---|---|---|---|
| GitHub | `deployment` | `deploy.started` | `deployment.id` |
| GitHub | `deployment_status` (`in_progress`, `queued`, `pending`) | `deploy.started` | `deployment.id` |
| GitHub | `deployment_status` (`success`) | `deploy.finished` | `deployment.id` |
| GitHub | `deployment_status` (`failure`, `error`) | `deploy.failed` | `deployment.id` |
| GitHub | `push` to the default branch | `custom` | none |
| GitHub | `release` (`published`) | `custom` | none |
| GitLab | `Deployment Hook` (`running`) | `deploy.started` | `deployment_id` |
| GitLab | `Deployment Hook` (`success`) | `deploy.finished` | `deployment_id` |
| GitLab | `Deployment Hook` (`failed`, `canceled`) | `deploy.failed` | `deployment_id` |
| GitLab | `Push Hook` to the default branch | `custom` | none |
| GitLab | `Release Hook` (`create`) | `custom` | none |
| Argo CD | `on-sync-running` | `deploy.started` | `<app name>:<sync revision>` |
| Argo CD | `on-sync-succeeded`, `on-deployed` | `deploy.finished` | `<app name>:<sync revision>` |
| Argo CD | `on-sync-failed` | `deploy.failed` | `<app name>:<sync revision>` |

Derived labels (only when the delivery does not set them, and after the source's defaults): `service` from the repository name (GitHub, GitLab) or application name (Argo CD); `env` from the deployment environment (GitHub, GitLab). Any other authenticated event type is acknowledged and dropped.

The Argo CD notification template that produces the expected body (`app`, `trigger`, `revision`) is part of the setup instructions shown for the source.
