# Contract: Source Management and Event Read API

**Feature**: [spec.md](../spec.md) | **Plan**: [plan.md](../plan.md) | **Data model**: [data-model.md](../data-model.md)

HTTP API for the source UI, for scripts, and as the base for the Terraform provider (FR-002). All routes need an authenticated user and the `changesources:*` or `annotations:read` permission shown below. All routes are registered only when the `changeEvents` toggle is on, and are hidden from the API when it is off (spec Assumptions).

Responses are JSON. Error bodies use `{"message": "..."}`. Permission failures use `403`, and unknown IDs use `404`. A user who cannot read a source gets `404` for it, not `403`, so source existence is not disclosed.

## Source management

Permission: `changesources:read` for reads, `changesources:write` for writes (FR-041). Both are Org Admin by default (FR-042 fixed roles).

| Method | Path | Permission | Purpose |
|---|---|---|---|
| `GET` | `/api/change-sources` | read | List active and disabled sources in the org. Query: `state=active\|disabled`. |
| `POST` | `/api/change-sources` | write | Create a source. Returns the source and its one-time secrets (see below). |
| `GET` | `/api/change-sources/{uid}` | read | Source settings and **ingest URL**. Does not include secrets. |
| `PUT` | `/api/change-sources/{uid}` | write | Update name, type, default labels, linked dashboards and folders, Quiet during deploys, window, enrichment, and "Also post to". The source UID and org never change. |
| `POST` | `/api/change-sources/{uid}/disable` | write | Set state `disabled` (FR-026). |
| `POST` | `/api/change-sources/{uid}/enable` | write | Set state `active`. |
| `DELETE` | `/api/change-sources/{uid}` | write | Set state `deleted` (FR-027). Returns `202`. |
| `GET` | `/api/change-sources/recently-deleted` | read | List deleted sources in the org, with `deleted_at` and `purge_at`. |
| `POST` | `/api/change-sources/{uid}/restore` | write | Restore a deleted source. `409` if the name is taken or the source limit is reached (US7). |
| `GET` | `/api/change-sources/{uid}/secrets` | read | Returns the **signing secret**, and for Argo CD the **credential URL**. Source readers only (FR-041, FR-015). |
| `POST` | `/api/change-sources/{uid}/rotate-secret` | write | Create a new signing secret. The previous one stays valid for 24 h (FR-003). Returns the new secret (US8). |
| `POST` | `/api/change-sources/{uid}/test-event` | write | Send a synthetic delivery through the ingest path (US1). Returns the ingest result. |
| `GET` | `/api/change-sources/{uid}/deliveries` | read | Recent raw deliveries for troubleshooting (US4), newest first, paginated. Returns the event IDs, times and results. Each event's raw body comes from the event detail endpoint. |

### Source object

```json
{
  "uid": "src_01J...",
  "name": "payments-ci",
  "type": "github",
  "state": "active",
  "ingestUrl": "/api/change-events/v1/ingest/src_01J...",
  "defaultLabels": { "service": "payments-api", "env": "prod" },
  "linkedDashboards": ["dash-uid-1"],
  "linkedFolders": ["folder-uid-1"],
  "alsoPostOrgIds": [2, 3],
  "quietDuringDeploys": true,
  "deployWindowMinutes": 15,
  "enrichmentEnabled": true,
  "createdBy": 7,
  "updatedBy": 7,
  "created": "2026-12-24T10:00:00Z",
  "updated": "2026-12-24T10:00:00Z",
  "deletedAt": null
}
```

- `ingestUrl` is a relative path, resolved against the Grafana root URL by the UI. For `argocd` sources it is the credential URL, so it is returned only with `secrets` (see below), not in the source object.
- `signingSecret`, `argocdCredentialUrl` and `enrichmentToken` are never returned by any route except `/secrets`. The enrichment token is write-only: it is accepted on `PUT` and never returned.

### Create

Request: `name`, `type`, optional `defaultLabels`, `linkedDashboards`, `linkedFolders`, `alsoPostOrgIds`, `quietDuringDeploys`, `deployWindowMinutes`, `enrichmentEnabled`, and optional `enrichmentToken` (write-only).

Response `201`: the source object, plus `secrets`:

```json
{
  "source": { "...": "as above" },
  "secrets": {
    "signingSecret": "shown once",
    "argocdCredentialUrl": "shown once, only for argocd type"
  }
}
```

After this response, secrets are retrievable only through `GET /secrets` by source readers (US1 says "shown once", and FR-041 keeps them visible to readers, so the UI shows them once on creation and offers a reveal action to readers).

### Errors specific to sources

| Status | Case |
|---|---|
| `400` | Validation failure (name, type, labels, window range) |
| `403` | `alsoPostOrgIds` contains an org the user is not Org Admin in (spec Assumptions) |
| `409` | Name in use in the org, including by a deleted source (Edge Cases) |
| `409` | Restore refused: name taken or source limit reached |
| `422` | Max sources per org reached (FR-046) |
| `404` | Unknown UID, or a source the user cannot read |

## Event read API

| Method | Path | Permission | Purpose |
|---|---|---|---|
| `GET` | `/api/change-events` | `annotations:read` | Events in a time range for the Changes drawer and the built-in Changes query. Query: `from`, `to`, `service`, `env`, `q` (free text), `limit`, `continue`. Applies FR-009 service matching (research.md, decision 3). |
| `GET` | `/api/change-events/{annotationId}` | `annotations:read` on that annotation | Event detail (FR-011): message, author, kind, labels, source name, received time, commit refs, enrichment or enrichment error, silence error, the raw body, and the ingest path. |

### Event detail object

```json
{
  "annotationId": 1234,
  "kind": "deploy.started",
  "time": "2026-12-24T10:00:00Z",
  "receivedAt": "2026-12-24T10:00:00.120Z",
  "message": "Deploy payments-api to prod",
  "deploymentId": "d-42",
  "labels": { "service": "payments-api", "env": "prod" },
  "source": { "uid": "src_01J...", "name": "payments-ci", "type": "github" },
  "commitRefs": [ { "host": "github.com", "repository": "org/payments", "commit": "abc123" } ],
  "enrichmentStatus": "done",
  "enrichment": {
    "commitTitle": "Fix timeout",
    "author": "a.user",
    "additions": 12,
    "deletions": 3,
    "pullRequest": { "number": 88, "title": "Retry payments" }
  },
  "enrichmentError": null,
  "silenceError": null,
  "rawBody": "{ \"...\": \"...\" }",
  "ingest": {
    "url": "/api/change-events/v1/ingest/src_01J...",
    "secretPlaceholder": "<SIGNING_SECRET>",
    "argocd": false
  }
}
```

Field rules, which the UI and the API both follow:
- `rawBody` is the exact received body. The frontend pretty-prints it for display (FR-011), and shows it as text, never as HTML.
- `ingest.secretPlaceholder` is always a placeholder. The signing secret is never included in any event response (spec Assumptions, Copy as curl).
- `ingest.argocd` is `true` for Argo CD sources. For annotation readers who are not source readers, the UI hides "Copy as curl" for Argo CD sources, because the command would contain the credential (FR-015, US4 scenario 3).
- For Argo CD sources, `ingest.url` is omitted, not replaced with the source UID URL.

## Copy as curl (client-side, FR-011)

Built in the frontend from the event detail. The generated command contains:
- The ingest URL (GitHub, GitLab, Generic).
- The original body, shell-escaped.
- The signature or token header, with `<SIGNING_SECRET>` where the secret goes. For Generic, the timestamp is regenerated by the user's command, and the command shows where to compute `v1=`.
- For Argo CD, only for source readers: the credential URL.

The command never includes the signing secret.

## Compatibility and versioning

- Paths are under `/api/change-sources` (management) and `/api/change-events` (reads). They are not versioned in the path during the public preview. Changes before GA are allowed and must be listed in the release notes.
- Swagger annotations are added to each handler, and `make swagger-gen` regenerates the spec.
