# Contract: Git sync API

**Feature**: [spec.md](../spec.md) | **Data model**: [data-model.md](../data-model.md)

RPC-style `POST` endpoints under `/api/`, following the existing API conventions: JSON body, `{ data, policies }` responses, validation with Zod schemas, errors from `server/errors.ts`. Registered by the `gitsync` plugin; when the plugin is disabled the routes do not exist.

## Common rules

- All endpoints here require authentication as a workspace member. None accept share or anonymous access.
- `collectionId` accepts a UUID or a collection slug. After loading, the collection's canonical `id` is used for every query and write and is what responses contain.
- "Manager" means `can(user, "update", collection)` at the time of the request.
- When `TeamPreference.GitSync` is off, `gitSync.info`, `gitSync.runs` and `gitSync.delete` still work on an existing link; every other endpoint fails with `403`.
- No response ever contains the access token. The webhook secret appears only where stated.
- `repositoryUrl` in responses never contains credentials.

## Objects

### GitSync

Fields for everyone who can read the collection:

| Field | Type | Notes |
|---|---|---|
| `id` | string | |
| `collectionId` | string | |
| `provider` | `github` \| `gitlab` \| `gitea` \| `other` | |
| `repositoryUrl` | string | no credentials |
| `branch` | string | |
| `folder` | string | |
| `direction` | `two_way` \| `from_git` | |
| `state` | `active` \| `paused` \| `failing` | |
| `pausedReason` | string \| null | |
| `enabled` | boolean | false while the workspace switch is off |
| `owner` | User (public presenter) | |
| `lastSyncedCommit` | string \| null | |
| `lastSyncedAt` | string \| null | ISO 8601 |
| `lastSyncFailed` | boolean | |
| `url` | string \| null | *Open in Git* link to the folder on the branch; null for `other` when it cannot be derived |
| `createdAt`, `updatedAt` | string | |

Additional fields for managers only:

| Field | Type | Notes |
|---|---|---|
| `webhookUrl` | string | |
| `showOnPublicShares` | boolean | |
| `authorEmailMode` | `personal` \| `anonymous` | |
| `lastError` | SyncError \| null | |

### GitSyncRun

| Field | Type | Audience |
|---|---|---|
| `id`, `direction`, `trigger`, `status` | string | all |
| `commit` | string \| null | all |
| `filesChanged` | number | all |
| `truncated` | boolean | all |
| `startedAt`, `finishedAt`, `createdAt` | string \| null | all |
| `skipped` | `{ path, reason }[]` | managers |
| `error` | SyncError \| null | managers |

### SyncError

| Field | Type | Notes |
|---|---|---|
| `category` | `authentication` \| `not_found` \| `unreachable` \| `not_permitted` \| `unexpected_response` \| `limit_exceeded` \| `commit_not_on_branch` | |
| `status` | number \| null | HTTP status when there was a response |
| `method`, `url` | string \| null | the request that failed, credentials redacted |
| `excerpt` | string \| null | plain text, at most 500 characters, credentials redacted |

## Endpoints

### `gitSync.info`

| | |
|---|---|
| Body | `{ collectionId }` |
| Authorisation | can read the collection |
| Response | `{ data: GitSync \| null, policies }` |

Returns `null` when the collection has no link. Manager fields are present only for managers.

### `gitSync.test`

| | |
|---|---|
| Body | `{ collectionId, provider, repositoryUrl, accessToken?, branch, folder? }` |
| Authorisation | manager |
| Rate limit | 10 per minute per user |
| Response | `{ data: { ok: boolean, error?: SyncError } }` |

Makes one request to the repository with the entered settings (FR-007). When `accessToken` is omitted and the collection already has a link with the same provider and repository URL, the stored token is used; if either differs, `accessToken` is required. The result is returned to the caller only and is not stored.

### `gitSync.create`

| | |
|---|---|
| Body | `{ collectionId, provider, repositoryUrl, accessToken?, branch, folder = "docs/", direction = "two_way", showOnPublicShares = false, authorEmailMode = "personal" }` |
| Authorisation | manager |
| Response | `{ data: GitSync, webhookSecret: string, policies }` |

- `repositoryUrl` must be HTTPS. Credentials embedded in it are removed and used as the token when `accessToken` is absent (FR-005). A request with neither is rejected with `400`.
- Fails with `400` when the collection already has a link, is archived, or is a personal collection.
- Creates the link with the caller as owner, generates `webhookId` and `webhookSecret`, sets `collections.gitSyncDirection`, and after commit queues an `initial` run (FR-009).
- Emits `gitSync.created`.

### `gitSync.update`

| | |
|---|---|
| Body | `{ id, provider?, repositoryUrl?, accessToken?, branch?, folder?, direction?, showOnPublicShares?, authorEmailMode? }` |
| Authorisation | manager |
| Response | `{ data: GitSync, policies }` |

- When `provider` or `repositoryUrl` differs from the stored value, `accessToken` is required; otherwise `400` (FR-035). The stored token is never used against a different server.
- Changing `provider`, `repositoryUrl`, `branch` or `folder` clears `lastSyncedCommit` and the file pairings and queues a `manual` run from the branch head.
- Changing `direction` updates `collections.gitSyncDirection` and re-authorises open editors.
- Emits `gitSync.updated` with the names of changed settings and `tokenReplaced` where applicable. Values of secrets are never recorded.

### `gitSync.takeOver`

| | |
|---|---|
| Body | `{ id, accessToken? }` |
| Authorisation | manager |
| Response | `{ data: GitSync, policies }` |

Makes the caller the owner, clears a pause, and queues a `takeover` run that brings the collection up to date from the last synced commit to the branch head (FR-037). `accessToken`, when given, replaces the stored token. Emits `gitSync.updated` with `takenOverFrom`.

### `gitSync.rotateSecret`

| | |
|---|---|
| Body | `{ id }` |
| Authorisation | manager, `AuthenticationType.APP` only |
| Rate limit | 10 per minute per user |
| Response | `{ data: GitSync, webhookSecret: string }` |

Replaces the webhook secret. The previous secret stops working immediately. Emits `gitSync.updated` with `secretRotated`.

### `gitSync.revealSecret`

| | |
|---|---|
| Body | `{ id }` |
| Authorisation | manager, `AuthenticationType.APP` only |
| Rate limit | 10 per minute per user |
| Response | `{ data: { webhookSecret: string } }` |

### `gitSync.sync`

| | |
|---|---|
| Body | `{ id }` |
| Authorisation | manager |
| Rate limit | 6 per minute per user |
| Response | `{ data: GitSyncRun }` |

Queues a `manual` run from the last synced commit to the branch head. Rejected with `400` while the link is paused.

### `gitSync.delete`

| | |
|---|---|
| Body | `{ id }` |
| Authorisation | manager |
| Response | `{ success: true }` |

Deletes the link, its credentials, runs and file pairings in one transaction and clears `collections.gitSyncDirection`. The webhook URL stops being accepted at once. Documents are untouched (FR-038). Emits `gitSync.deleted`.

### `gitSync.runs`

| | |
|---|---|
| Body | `{ id, limit?, offset? }` (standard pagination, default 25) |
| Authorisation | can read the collection |
| Response | `{ data: GitSyncRun[], pagination }` |

Newest first. `skipped` and `error` are present only for managers (FR-034).

## Changes to existing responses

| Endpoint | Change |
|---|---|
| `collections.info`, `collections.list` | Collection gains `gitSyncDirection: "two_way" \| "from_git" \| null` |
| `documents.*` policies | Content abilities are false in a *From Git only* collection |
| `shares.info` (public collection share) | Collection payload gains `gitSync: { repositoryUrl, branch, url } \| null`, non-null only when the link has `showOnPublicShares` (FR-033) |
| `revisions.info`, `revisions.list` | `sourceMetadata` may contain `authType: "git"`, `createdByName`, `externalId`, `externalUrl` |
| `teams.update` | accepts preference `gitSync: boolean` (admins) |
| `events.list` | new audit names `gitSync.created`, `gitSync.updated`, `gitSync.deleted`, `gitSync.run` |

## Error responses

| Status | When |
|---|---|
| `400` | validation failure, non-HTTPS URL, missing token, token required after repository change, link already exists |
| `401` | not authenticated |
| `403` | not a manager (or not a reader for `info` and `runs`), workspace switch off |
| `404` | link or collection not found or not visible |
| `429` | rate limit |
