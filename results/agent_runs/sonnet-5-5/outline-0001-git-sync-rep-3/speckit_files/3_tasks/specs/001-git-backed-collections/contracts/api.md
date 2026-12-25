# Contract: Git sync RPC API

Follows the repository convention: `POST /api/<resource>.<action>`, JSON bodies validated with Zod schemas (`plugins/git-sync/server/api/schema.ts`), `auth()` middleware, `authorize()` policies, presenters, standard error format. Feature gate: all endpoints except the webhook return `403` when the workspace toggle is off, the beta flag excludes the team, or (for write actions) the user lacks Manage on the collection.

All responses use `{ data, policies }`. **No response ever contains `token` or `webhookSecret`**, except `webhookSecret` once in the `gitSync.create` / `gitSync.rotateSecret` response, to managers only.

## `gitSync.info` (manager and reader)

Body: `{ collectionId }`. Readers (can read collection) get the status summary: `provider`, `repositoryUrl` (credentials removed), `branch`, `folder`, `direction`, `state`, `pausedReason`, `lastSyncedCommit`, `lastSyncedAt`, `lastErrorSummary`, `openInGitUrl`. Managers additionally get `owner`, `webhookUrl`, `isPublicRepository`, `ownerActive`. `404` when the collection has no link.

## `gitSync.create` (manager)

Body: `{ collectionId, provider, repositoryUrl, token?, branch, folder?, direction? }`. `repositoryUrl` may embed credentials when `token` is omitted. Errors: `400` non-HTTPS URL; `400` host not permitted with the message that the operator must allow it; `409` a link already exists; `403` not a manager or Git sync disabled. Effect: stores the link, generates the webhook secret, enqueues the first reconcile run. Response includes `webhookUrl` and the one-time `webhookSecret`.

## `gitSync.update` (manager)

Body: `{ collectionId, branch?, folder?, direction?, token?, isPublicRepository? }`. Changing branch or folder enqueues a reconcile run.

## `gitSync.test` (manager)

Body: `{ collectionId? , provider, repositoryUrl, token?, branch }` (collection optional so it can run before save; when `collectionId` is given and no token is sent, the stored token is used). Response: `{ ok, status?, body? }`. On failure `status` and a size-limited, redacted `body` are returned (FR-007).

## `gitSync.takeover` (manager)

Body: `{ collectionId, token }`. Sets the caller as owner, replaces the token, resumes, enqueues a reconcile run. `400` when the link is not paused.

## `gitSync.rotateSecret` (manager)

Body: `{ collectionId }`. Returns the new `webhookSecret` once.

## `gitSync.delete` (manager)

Body: `{ collectionId }`. Stops syncing immediately, deletes secrets and mappings, keeps documents. Idempotent.

## `gitSync.runs` (reader, with detail restricted)

Body: `{ collectionId }` + standard pagination. Returns runs: `id`, `direction`, `commitSha`, `status`, `filesChanged`, `skippedCount`, `errorSummary`, timestamps. Managers additionally receive `skipped` and `errorDetail` (`request`, `response`, redacted).

## Existing endpoints that change

- `collections.info` / `collections.list`: `gitSync` summary on linked collections.
- `shares.info`: `gitSync` contains only `{ linked: true }`, plus `repositoryUrl`, `branch`, `openInGitUrl` when `isPublicRepository`. No history, errors or hosts otherwise.
- `documents.info`: `gitConflictPath` when set.
- Document write endpoints: `403` with a message pointing to Git when the collection is From Git only.

## WebSocket

Event `gitSync.runs.updated` `{ collectionId, state, lastSyncedAt, lastSyncedCommit }` to the collection room; the client store refreshes without reload (FR-023).
