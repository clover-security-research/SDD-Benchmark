# Contract: Ingest API

Called by CI/CD tools. No Grafana session or token is used.

| Method and path | Accepts |
|---|---|
| `POST /api/change-events/ingest/{sourceUID}` | GitHub, GitLab, Generic |
| `POST /api/change-events/ingest/{sourceUID}/argocd/{credential}` | Argo CD only |

`Content-Type` must be `application/json`.

## Order of checks

1. Toggle off or source unknown: `404`.
2. Source disabled or deleted: `410`.
3. `Content-Length` over the limit: `413`. The limit is enforced again while reading.
4. Format recognised, first match wins:
   1. `X-GitHub-Event` header: GitHub
   2. `X-Gitlab-Event` header: GitLab
   3. Argo CD notification user agent, or a top-level `app` object: Argo CD
   4. Otherwise: Generic
5. Credential checked by the rule for that format: `401`.
6. Source rate limit: `429`.
7. Body validated and mapped: `400`.
8. Duplicate check, storage, `202`.

A request without the credential header its format needs is refused with `401` before its body is read, where the format is clear from the headers.

## Authentication

| Format | Rule |
|---|---|
| GitHub | `X-Hub-Signature-256: sha256=<hex>`; HMAC-SHA256 of the exact body with the signing secret |
| GitLab | `X-Gitlab-Token` equals the signing secret |
| Generic | `X-Grafana-Signature: t=<unix seconds>,v1=<hex>`; HMAC-SHA256 of `<t>.<body>`; `t` within 300 seconds |
| Argo CD | `{credential}` in the URL equals the Argo CD credential, and Argo CD deliveries are on |

The current credential and an unexpired previous one are both accepted.

## Responses

| Status | Body | Meaning |
|---|---|---|
| `202` | `{"eventId":"…","status":"accepted"}` | Stored |
| `202` | `{"eventId":"…","status":"duplicate"}` | Same delivery seen before. No effect |
| `202` | `{"eventId":"…","status":"merged"}` | New notification for a known step. No new marker; may extend the window |
| `202` | `{"status":"ignored"}` | Authenticated but unsupported event type |
| `400` | `{"message":"…"}` | Malformed JSON, unknown Generic kind or invalid field. Names the field, never its value |
| `401` | `{"message":"Unauthorized"}` | Any authentication failure |
| `404` | `{"message":"Not found"}` | |
| `410` | `{"message":"Gone"}` | |
| `413`, `415` | `{"message":"…"}` | Too large, or not JSON |
| `429` | `{"message":"Too many requests"}` with `Retry-After` | Over a limit |
| `503` | `{"message":"…"}` with `Retry-After` | Could not be stored; send again |

No response contains the source's name, org or settings.

## Mapping

"Window" shows the effect when quieting is on. Anything not listed is `ignored`.

| Format | Event | Kind | Window |
|---|---|---|---|
| GitHub | `deployment` | `deploy.started`; `rollback` when `deployment.task` is `rollback` | start |
| GitHub | `deployment_status`: `in_progress` | `deploy.started`, merged with the event above | start |
| GitHub | `deployment_status`: `success` | `deploy.finished` | finish |
| GitHub | `deployment_status`: `failure`, `error` | `deploy.failed` | finish |
| GitHub | `push` to the default branch | `config.change` | none |
| GitHub | `release`: `published` | `custom` | none |
| GitLab | Deployment: `running` | `deploy.started` | start |
| GitLab | Deployment: `success` | `deploy.finished` | finish |
| GitLab | Deployment: `failed`, `canceled` | `deploy.failed` | finish |
| GitLab | Push to the default branch | `config.change` | none |
| GitLab | Release: `create` | `custom` | none |
| Argo CD | `operationState.phase`: `Running` | `deploy.started` | start |
| Argo CD | `operationState.phase`: `Succeeded` | `deploy.finished` | finish |
| Argo CD | `operationState.phase`: `Failed`, `Error` | `deploy.failed` | finish |
| Generic | `deploy.started` | as sent | start |
| Generic | `deploy.finished`, `deploy.failed` | as sent | finish |
| Generic | Other valid kinds | as sent | none |

- Argo CD's `on-sync-succeeded` and `on-deployed` report the same finished sync and produce one marker.
- **Deployment ID**: GitHub `deployment.id`; GitLab `deployment_id`; Argo CD application name plus synced revision; Generic `deploymentId`.
- **Event time**: GitHub `created_at` of the deployment or status; GitLab `status_changed_at`; Argo CD operation `startedAt` or `finishedAt`; Generic `time`, or the received time.
- Argo CD ordering compares the operation's `startedAt`, which the start and finish of one sync share.
- Label sources are listed in [research.md, R8](../research.md#r8-mapping-provider-payloads-to-labels).

## Generic body

```json
{
  "id": "optional-idempotency-key",
  "kind": "deploy.started",
  "deploymentId": "payments-api-2.14.3",
  "message": "Deploy payments-api v2.14.3",
  "time": 1798156800000,
  "author": "luis.m",
  "labels": { "service": "payments-api", "env": "prod" },
  "repository": "https://github.com/example/payments",
  "commits": ["9fceb02d0ae598e95dc970b74767f19372d61af8"],
  "links": [{ "title": "Pipeline", "url": "https://ci.example.com/run/1" }]
}
```

Only `kind` is required. Unknown fields are ignored. A top-level `app` field is reserved for Argo CD and causes the delivery to be refused.

## Argo CD body

Argo CD lets users define the body. Grafana reads these fields, and the template in the setup instructions sends only them:

```json
{
  "app": {
    "metadata": { "name": "payments", "namespace": "argocd" },
    "spec": { "source": { "repoURL": "https://github.com/example/payments" } },
    "status": {
      "reconciledAt": "2026-12-20T10:00:10Z",
      "sync": { "revision": "9fceb02…" },
      "operationState": {}
    }
  },
  "labels": { "service": "payments-api" }
}
```

`labels` is optional. `spec.sources` replaces `spec.source` for applications with several sources. `app.status.operationState` and `app.status.reconciledAt` must be included; the second lets a repeated "sync running" notification be told apart from a replay.

The setup instructions also define the triggers, because Argo CD's own are sent once per revision. A running sync is reported once `syncResult` names the revision, which is part of the deployment ID:

```yaml
trigger.on-grafana-change: |
  - when: app.status?.operationState?.phase in ['Running'] and app.status.operationState.syncResult != nil
    oncePer: app.status.reconciledAt
    send: [grafana-change]
  - when: app.status?.operationState?.phase in ['Succeeded', 'Failed', 'Error']
    oncePer: app.status.operationState.finishedAt
    send: [grafana-change]
```
