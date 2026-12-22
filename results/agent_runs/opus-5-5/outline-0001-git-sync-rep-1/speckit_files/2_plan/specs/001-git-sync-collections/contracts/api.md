# Contract: `gitLinks.*` RPC API

**Feature**: `001-git-sync-collections` | Data shapes: [../data-model.md](../data-model.md)

All endpoints follow Outline's RPC conventions: `POST /api/<method>`, JSON body, session/API-key/OAuth authentication through the `auth()` middleware, request validation with a zod schema (`plugins/git-sync/server/api/schema.ts`), `transaction()` for writes, and a response of `{ data, policies }`. Errors use the standard error classes in `server/errors.ts`.

Common guards for every endpoint except `gitLinks.webhook`:
- The plugin is enabled (`GIT_SYNC_ENABLED`) and `team.getPreference(TeamPreference.GitSync)` is true. If not, `ValidationError("gitSync is currently disabled")`, from the existing `feature()` middleware.
- The collection is loaded from `collectionId`, which accepts a UUID or `urlId`. After loading, `collection.id` is used for every query and write (AGENTS.md slug rule).
- Read endpoints: `authorize(user, "readGitLink", collection)`. If the collection is missing, unreadable or has no link, the response is the same `NotFoundError` (FR-041).
- Write endpoints: `authorize(user, "manageGitLink", collection)` (*Manage* on the collection, FR-003, FR-033). `authType` must be `APP` or `API`. MCP is not allowed for the credential-bearing endpoints (`create`, `update` with a token, `takeOver`, `rotateSecret`).
- Rate limits: `RateLimiterStrategy.TenPerMinute` on `create`, `test`, `takeOver`, `rotateSecret` and `sync`, and the default limit elsewhere.

## Presented shapes

`GitLinkBadge` (readers, FR-037):
```json
{ "id": "uuid", "collectionId": "uuid", "provider": "github",
  "repositoryUrl": "https://github.com/acme/platform", "branch": "main", "folder": "docs/",
  "direction": "twoWay", "status": "active", "pausedReason": null,
  "lastSyncedCommit": "a1b2c3…", "lastSyncedAt": "2027-01-05T10:00:00Z",
  "openInGitUrl": "https://github.com/acme/platform/tree/main/docs" }
```

`GitLinkManager` (*Manage* only, FR-032, FR-039, FR-040) = `GitLinkBadge` plus:
```json
{ "owner": { "id": "uuid", "name": "Priya" }, "webhookUrl": "https://…/api/gitLinks.webhook?id=…",
  "hasToken": true, "hasWebhookSecret": true, "showOnPublicShares": false,
  "repositoryVisibility": "private", "consecutiveFailures": 0,
  "lastError": { "method": "GET", "url": "https://…", "status": 401, "excerpt": "…", "code": "http", "at": "…" } }
```
The token is never returned. `webhookSecret` is returned in plain text **only** in the responses to `gitLinks.create` and `gitLinks.rotateSecret`.

`GitSyncRun` (readers):
```json
{ "id": "uuid", "direction": "inbound", "trigger": "webhook", "status": "partial",
  "fromCommit": "…", "toCommit": "…", "counts": { "added": 1, "updated": 3, "moved": 0, "archived": 0, "skipped": 1, "conflicts": 0 },
  "warnings": [{ "code": "fileTooLarge", "path": "docs/big.md", "message": "…" }],
  "errorSummary": null, "startedAt": "…", "completedAt": "…", "durationMs": 1830 }
```
Managers additionally receive `errorDetail`. Readers receive `warnings` without `message` text taken from provider replies.

## Endpoints

### `gitLinks.test`: Test connection (FR-006)
Request: `{ collectionId, provider, repositoryUrl, token?, branch }`, or `{ collectionId, id }` to test the stored link.
Response `200`: `{ data: { ok: true, repositoryVisibility, defaultBranch, headCommit } }`.
On failure, the response is still `200`: `{ data: { ok: false, status: 401, message: "401 Unauthorized: bad credentials", code: "http" } }`. The message is redacted and at most 2 KB. For a blocked address: `{ ok: false, status: null, code: "blockedAddress", message: "This address is not allowed. An administrator must add it to ALLOWED_PRIVATE_IP_ADDRESSES." }` with nothing about the target (FR-011).

### `gitLinks.create` (FR-003 to FR-005, FR-007)
Request: `{ collectionId, provider, repositoryUrl, token?, branch, folder = "docs/", direction = "twoWay", showOnPublicShares = false }`.
Effects: separates URL credentials, generates the secret, creates the link with `ownerId = user.id`, sets `collection.sourceControlled`, emits `gitSync.created`, and queues the initial inbound run (`trigger: initial`) after commit.
Response: `{ data: GitLinkManager & { webhookSecret: "…" }, policies }`.
Errors: `ValidationError` for a URL that is not HTTPS, an invalid branch or folder, or a collection that already has a link. `ValidationError("This repository folder and branch are already linked to another collection in this workspace.")` for a duplicate `(repositoryKey, branch, folder)`. It never names the other collection.

### `gitLinks.info` (FR-037, FR-039, FR-041)
Request: `{ collectionId }`. Response: `GitLinkManager` if the user can manage the collection, otherwise `GitLinkBadge`. `NotFoundError` as described above.

### `gitLinks.runs` (FR-039)
Request: `{ collectionId }` plus standard pagination (`limit` ≤ 25 default, `offset`). Response: `GitSyncRun[]`, newest first.

### `gitLinks.update` (FR-033, User Story 6.5)
Request: `{ collectionId, branch?, folder?, direction?, token?, showOnPublicShares? }`. A changed `folder` or `branch` resets `GitSyncFile`/`lastSyncedCommit` and queues a full import (`trigger: folderChange`). A changed `direction` updates `collection.sourceControlled`. A new `token` resets `error` status after a successful test. Emits `gitSync.updated` with `actorId = user.id` and changed field names only.

### `gitLinks.rotateSecret` (FR-005)
Request: `{ collectionId }`. Response: `{ data: { webhookSecret: "…" } }`. Emits `gitSync.updated` with `["webhookSecret"]`.

### `gitLinks.sync`: Sync now (FR-033)
Request: `{ collectionId }`. Queues an inbound run (`trigger: manual`) and returns `{ success: true }`. Refused with `ValidationError` while the link is paused.

### `gitLinks.takeOver` (FR-035)
Request: `{ collectionId, token? , confirmToken?: true }`. Exactly one of `token` and `confirmToken` is required. With `confirmToken`, the server tests the stored token first and fails with `ValidationError` if the test fails. Effects: `ownerId = user.id`, `status = active`, emits `gitSync.takeOver`, and queues a catch-up run (`trigger: takeOver`).

### `gitLinks.delete`: Unlink (FR-033)
Request: `{ collectionId }`. Hard-deletes the link, its runs and its file map. Clears `collection.sourceControlled`. Emits `gitSync.deleted`. Documents are unchanged. Later webhooks for the id get the uniform rejection.

### `gitLinks.dismissConflict` (FR-028)
Request: `{ documentId }`. Requires `update` on the document. Clears the conflict columns of the document's `GitSyncFile`.

## Existing endpoints that change

| Endpoint | Change |
|---|---|
| `collections.info`, `collections.list` | Collection presenter adds `sourceControlled: boolean`. The client fetches the badge separately with `gitLinks.info` |
| `documents.info` and other document payloads | `updatedBy` may be `null`. `sourceMetadata.git` is present when the latest change came from Git. Adds `gitConflict: { path, commitSha, at } \| null` for users with `update` |
| `revisions.list`, `revisions.info` | `createdBy`/`userId` may be `null`. `sourceMetadata.git` shown |
| `shares.info` (collection share) | Adds `gitLink: GitLinkBadge \| null` only when the repository is public or `showOnPublicShares` is true (FR-038). Never runs, owner, webhook URL or errors |
| `teams.update` | Accepts `preferences.gitSync` (admin only, existing policy) |
| Policies payload | Collection abilities add `readGitLink` and `manageGitLink`. Document `update`/`move`/`archive`/`delete` are false in `sourceControlled` collections (FR-030) |
