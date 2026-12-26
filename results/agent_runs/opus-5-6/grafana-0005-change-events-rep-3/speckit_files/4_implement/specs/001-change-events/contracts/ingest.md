# Contract: Ingest

Used by CI/CD tools. Needs no Grafana credentials. Available only while the `changeEvents` toggle is on; otherwise `404`.

## Endpoints

| Method and path | Accepts |
| --- | --- |
| `POST /api/change-events/ingest/:sourceUid` | GitHub, GitLab, Generic |
| `POST /api/change-events/ingest/:sourceUid/argocd/:credential` | Argo CD only |

The body must be JSON, at most `max_body_size` (default 1 MB). GitHub webhooks must use the `application/json` content type.

## Recognising the format

On the ordinary URL, the first match wins:

1. `X-GitHub-Event` header → GitHub
2. `X-Gitlab-Event` header → GitLab
3. User agent containing `argocd` or `argo-cd`, or a top-level `app` object → Argo CD → **`401`**
4. Otherwise → Generic

On the Argo CD URL, anything not recognised as Argo CD gets `401`.

## Authentication

| Format | Check |
| --- | --- |
| GitHub | `X-Hub-Signature-256: sha256=<hex>`, HMAC-SHA256 of the raw body |
| GitLab | `X-Gitlab-Token` equals the signing secret |
| Generic | `X-Grafana-Signature: t=<unix seconds>,v1=<hex>`, HMAC-SHA256 of `<t>.<raw body>`, `t` within 300 seconds |
| Argo CD | `:credential` in the URL |

Any current or unexpired previous credential is accepted. `X-Hub-Signature` (SHA-1) is never accepted.

## Responses

Checks run in this order:

| Status | `messageId` | When |
| --- | --- | --- |
| `404` | `change-events.source-not-found` | Unknown or purged source, or toggle off |
| `410` | `change-events.source-gone` | Source disabled or deleted |
| `413` | `change-events.body-too-large` | Body over the limit |
| `401` | `change-events.unauthorized` | Missing, wrong or expired credential. The same message for every cause |
| `429` | `change-events.rate-limited` | Over a limit; includes `Retry-After` |
| `400` | `change-events.malformed` | Not valid JSON, unknown kind, or labels over the limits. The message names the field |
| `202` | – | Accepted, or authenticated but unsupported |

`413` can also be returned after header checks, when the size was not declared.

```json
{ "status": "accepted", "eventUid": "ce3k9x2m1a" }
{ "status": "duplicate", "eventUid": "ce3k9x2m1a" }
{ "status": "ignored", "reason": "unsupported_event" }
```

Error bodies never contain any part of a credential, signature or body.

## Mapping

| Format | Delivery | Kind | Time |
| --- | --- | --- | --- |
| GitHub | `deployment` | `deploy.started` | `deployment.created_at` |
| GitHub | `deployment_status`: `in_progress` / `success` / `failure`, `error` | `deploy.started` / `deploy.finished` / `deploy.failed` | `deployment_status.created_at` |
| GitHub | `push` to the default branch | `custom` | `repository.pushed_at` |
| GitHub | `release`, action `published` | `custom` | `release.published_at` |
| GitLab | Deployment Hook: `running` / `success` / `failed`, `canceled` | `deploy.started` / `deploy.finished` / `deploy.failed` | `status_changed_at` |
| GitLab | Push Hook to the default branch | `custom` | Received time |
| GitLab | Release Hook, action `create` | `custom` | `released_at` |
| Argo CD | `on-sync-running` | `deploy.started` | `operationState.startedAt` |
| Argo CD | `on-deployed` / `on-sync-failed` | `deploy.finished` / `deploy.failed` | `operationState.finishedAt` |
| Argo CD | `on-sync-succeeded` | `custom` | `operationState.finishedAt` |

Everything else, including GitHub `ping`, `star` and `workflow_run`, is `ignored`. Commit timestamps are not used for pushes, because they can be days old.

The environment reported by GitHub (`deployment.environment`) and GitLab (`environment`) becomes the `env` label. No other label is derived.

## Argo CD body

The setup instructions provide this template for all four notifications, with `event` set for each:

```json
{
  "event": "on-deployed",
  "argocdUrl": "https://argocd.example.com",
  "labels": { "service": "payments-api" },
  "app": { "metadata": {}, "spec": {}, "status": {} }
}
```

`app` and `event` are required. `labels` is optional.

## Generic body

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `kind` | string | yes | One of the seven kinds |
| `message` | string | yes | At most 1,000 characters |
| `time` | string | no | RFC 3339 |
| `labels` | object of strings | no | |
| `deployment.id` | string | no | At most 200 characters. The same for start and finish, and different for each deployment |
| `deployment.system` | string | no | Separates tools that use the same IDs |
| `repository` | string | no | URL of the repository |
| `commits` | array of strings | no | At most 20 hashes |
| `links` | array of `{title, url}` | no | `http` or `https`, at most 10 |
| `test` | boolean | no | Own org only; never opens a deploy window |

Unknown fields are ignored.

```bash
BODY='{"kind":"deploy.started","message":"payments-api v2.14.3","labels":{"service":"payments-api","env":"prod"},"deployment":{"id":"4412"}}'
T=$(date +%s)
SIG=$(printf '%s.%s' "$T" "$BODY" | openssl dgst -sha256 -hmac "$CHANGE_SOURCE_SECRET" | sed 's/^.* //')
printf '%s' "$BODY" | curl -sS -X POST "$INGEST_URL" \
  -H 'Content-Type: application/json' \
  -H "X-Grafana-Signature: t=$T,v1=$SIG" --data-binary @-
```

## Contract tests

- Each format: a valid delivery; then missing, wrong and expired credentials. Nothing is stored for the last three.
- An Argo CD body on the ordinary URL is refused for every source type, including `argocd`.
- A GitHub delivery on the Argo CD URL is refused.
- An unsupported event with a bad signature is `401`, not `202`.
- The Argo CD credential does not appear in captured logs, spans, metrics or error bodies, including with a sub-path.
- 1,000 failed attempts do not cause `429` for a valid delivery from the same address.
