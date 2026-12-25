# Contract: Collection Git Links API

**Feature**: `001-git-collection-sync` | **Data model**: [data-model.md](../data-model.md)

RPC-style endpoints under `/api/`, following the existing `collections.*` and `integrations.*` routes. Request bodies are validated with the validation middleware and `zod` schemas in `server/routes/api/collectionGitLinks/schema.ts`. Responses use the presenter in `server/presenters/collectionGitLink.ts`. Every endpoint except the webhook requires an authenticated user.

## Authorization

| Action | Required ability |
|--------|------------------|
| `info`, `syncRuns` | `read` on the collection (FR-009, FR-010) |
| `create`, `update`, `testConnection`, `rotateToken`, `takeOver`, `delete` | `manage` on the collection (FR-035) |

Users without `manage` who call a mutating endpoint get `403` with the standard error body. Secrets are never included in `info` or `syncRuns`, for any caller (FR-011).

## Feature gate

When the workspace `GitSync` preference is off (FR-008), mutating endpoints return `400` with `errorCode: "git_sync_disabled"`. Read endpoints still return the stored link with `enabled: false`.

## Endpoints

### `POST /api/collectionGitLinks.info`

Request: `{ "collectionId": uuid }`

Response `200`:

```json
{
  "data": {
    "id": "uuid",
    "collectionId": "uuid",
    "provider": "github | gitlab | gitea | generic",
    "repositoryUrl": "https://example.com/org/repo.git",
    "branch": "main",
    "folder": "docs/",
    "direction": "two_way | from_git",
    "owner": { "id": "uuid", "name": "string" },
    "lastSyncedCommit": "sha | null",
    "lastSyncedAt": "iso-8601 | null",
    "lastError": { "at": "iso-8601", "request": { "method": "string", "url": "string" }, "response": { "status": 0, "message": "string" } } | null,
    "paused": false,
    "webhookUrl": "https://outline.example.com/api/collectionGitLinks.webhook/uuid",
    "webhookSecret": "string | null (managers only)",
    "hasToken": true,
    "enabled": true
  }
}
```

`404` when the collection has no link. `repositoryUrl` has credentials removed (FR-011).

### `POST /api/collectionGitLinks.create`

Request:

```json
{
  "collectionId": "uuid",
  "provider": "github | gitlab | gitea | generic",
  "repositoryUrl": "https://user:token@host/org/repo.git",
  "token": "string (optional when repositoryUrl embeds one)",
  "branch": "main",
  "folder": "docs/",
  "direction": "two_way | from_git"
}
```

Response `201`: the presenter output from `info`, including `webhookSecret` once (FR-006).

Side effects: stores the link, makes the first full import from the branch head a `GitSyncRun` with `kind: "import"` (FR-007), and enqueues it. Returns `409` if the collection already has a link. Returns `400` with the repository's status and message if the connection test fails, without the token (FR-004).

### `POST /api/collectionGitLinks.update`

Request: `{ "id": uuid, ...partial fields from create }`

Response `200`: presenter output. Changing `branch`, `folder`, `direction`, `repositoryUrl` or `token` is allowed for any manager (FR-035, Story 8). Changing `branch` or `folder` enqueues a fresh import run.

### `POST /api/collectionGitLinks.testConnection`

Request: `{ "provider", "repositoryUrl", "token?", "branch" }`

Response `200`:

```json
{ "data": { "ok": true } }
```

Failure response `200` (the test ran, the repository refused):

```json
{ "data": { "ok": false, "response": { "status": 401, "message": "Bad credentials" } } }
```

The token is never echoed (FR-004, SC-008). A `response.message` is truncated to 500 characters and stripped of any text matching the token.

### `POST /api/collectionGitLinks.rotateToken`

Request: `{ "id": uuid, "token": "string" }`. Response `200`: presenter output. Replaces the token and resumes a link that stopped on an auth error (Edge Cases).

### `POST /api/collectionGitLinks.takeOver`

Request: `{ "id": uuid }`. Response `200`: presenter output with `owner` set to the caller and `paused: false`. Only valid when the link is paused or the caller is a manager (FR-037). Resumes processing of queued runs in order (Story 8, scenario 2).

### `POST /api/collectionGitLinks.syncRuns`

Request: `{ "id": uuid, "limit": 1..50 (default 20), "offset": 0 }`

Response `200`: `{ "data": [SyncRun], "pagination": {...} }` where each `SyncRun` is `{ id, kind, status, sequence, commits: [{ id, authorName, authorEmail }], commitReached, filesChanged, warnings: string[], error, startedAt, finishedAt }`. Credentials are removed from `error` (FR-010, FR-040).

### `POST /api/collectionGitLinks.delete`

Request: `{ "id": uuid }`. Response `200`: `{ "success": true }`. Stops syncing at once and discards queued runs. Documents remain in the collection (FR-036). Writes an audit event (FR-039).

### `POST /api/collectionGitLinks.dismissConflict`

Request: `{ "documentId": uuid }`. Response `200`: `{ "success": true }`. Clears the conflict notice for that document (FR-031). Requires `manage`.

## Events

Each create, update and delete is recorded (FR-039) as `collections.git_link_created`, `collections.git_link_updated` and `collections.git_link_deleted`. Each finished run is recorded as `collections.git_sync_completed` with link, commit, files changed and duration. Each changed document still emits its usual document events.
