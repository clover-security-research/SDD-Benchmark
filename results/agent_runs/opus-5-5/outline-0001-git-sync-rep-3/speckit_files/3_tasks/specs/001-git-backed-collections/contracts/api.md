# Contract: `gitSync.*` RPC API

All endpoints follow Outline's RPC conventions. Each one is `POST /api/<name>`
with a JSON body, and responses look like `{ data, policies?, pagination? }`.
Request bodies are validated with zod schemas in
`plugins/git-sync/server/api/schema.ts` through the `validate()` middleware.
Endpoints exist only when `GIT_SYNC_ENABLED=true`. Every endpoint except
`gitSync.info` and `gitSync.webhook` requires `auth()`. API keys are accepted,
the same as on the collection routes. Mutating endpoints run in a `transaction()` middleware and are
rate-limited with `rateLimiter(RateLimiterStrategy.TenPerMinute)`
(`gitSync.test`: `RateLimiterStrategy.TenPerMinute` per user).

Error responses use the existing classes in `server/errors.ts`:
`ValidationError` (400), `AuthorizationError` (403), `NotFoundError` (404),
and `InvalidRequestError` (400, used for provider-reported failures on
`create` and `test`).

## Shared serializations

### `GitLinkBadge` (readers, share visitors, and everyone else)

```json
{
  "id": "uuid",
  "collectionId": "uuid",
  "provider": "github | gitlab | gitea | generic",
  "repositoryUrl": "https://git.example.com/group/repo.git",
  "webUrl": "https://git.example.com/group/repo/tree/main/docs/runbooks",
  "branch": "main",
  "folder": "docs/runbooks/",
  "lastSyncedCommit": "9f2c1e7…",
  "lastSyncedAt": "2026-12-12T10:00:00.000Z",
  "status": "up_to_date | syncing | failed | paused",
  "statusAt": "2026-12-12T10:00:00.000Z"
}
```

`status` is derived for display: `active` maps to `up_to_date`, `syncing` to
`syncing`, `failed` to `failed` and `paused` to `paused`. A badge **never**
contains `webhookUrl`, `webhookSecret`, `accessToken`, `owner`, `lastError` or
run details (FR-035).

### `GitLink` (managers: `can(user, "update", link)`)

`GitLinkBadge` plus:

```json
{
  "direction": "two_way | from_git",
  "owner": { "id": "uuid", "name": "Priya", "avatarUrl": "…" },
  "pausedReason": "owner_access | token_invalid | null",
  "webhookUrl": "https://acme.getoutline.com/api/gitSync.webhook?id=<uuid>",
  "hasAccessToken": true,
  "lastError": {
    "provider": "gitlab", "method": "GET",
    "url": "https://git.example.com/api/v4/projects/group%2Frepo",
    "status": 401, "excerpt": "{\"message\":\"401 Unauthorized\"}",
    "message": "The access token was rejected"
  },
  "lastErrorAt": "…",
  "createdAt": "…", "updatedAt": "…"
}
```

The owner is serialized with `presentUser` without email, so contact details
stay hidden.

### `GitSyncRun` (managers only)

```json
{
  "id": "uuid", "direction": "inbound | outbound",
  "trigger": "webhook | initial_import | outline_edit | manual",
  "status": "queued | running | succeeded | partial | failed | superseded | cancelled",
  "baseCommit": "…|null", "headCommit": "…|null", "fullComparison": false,
  "documentId": "uuid|null", "actor": { "id": "…", "name": "…" } ,
  "totalCount": 12, "processedCount": 12, "changedCount": 3, "skippedCount": 1,
  "warnings": [{ "path": "docs/a.pdf", "code": "unsupported_type", "message": "…" }],
  "errors": [], "error": null,
  "startedAt": "…", "finishedAt": "…", "durationMs": 1830, "createdAt": "…"
}
```

---

## `gitSync.info`

Returns the link for a collection. Authentication is optional.

| Field | Type | Required | Notes |
|---|---|---|---|
| `collectionId` | uuid or urlId | yes | Resolved to the canonical `collection.id` before any query |
| `shareId` | uuid or slug | no | For anonymous visitors of a public share. Authorized through `shareLoader`. |

- `200` with `data: GitLinkBadge` for readers and share visitors, or
  `data: GitLink` for managers, plus `policies` for managers.
- `200` with `data: null` when the collection has no link, or when the
  workspace or plugin is disabled.
- `403` or `404` follow the existing collection and share authorization.

## `gitSync.create`

Policy: `can(user, "createGitLink", collection)`. This requires
`can(user, "update", collection)` and `GitSyncHelper.isEnabled(team)`. For
`direction = two_way` it also requires `can(user, "export", collection)`
(FR-003).

| Field | Type | Required | Notes |
|---|---|---|---|
| `collectionId` | uuid or urlId | yes | Must not already have a link (`ValidationError`) |
| `provider` | `GitProvider` | yes | |
| `repositoryUrl` | string ≤2048 | yes | Must be `https:`. Userinfo is stripped (FR-005). |
| `accessToken` | string ≤4096 | conditional | Required unless the URL contains credentials |
| `branch` | string ≤255 | yes | Valid ref name |
| `folder` | string ≤1024 | no | Default `docs/` |
| `direction` | `GitSyncDirection` | no | Default `two_way` |

Response `200`:

```json
{ "data": { "...GitLink": "...", "webhookSecret": "<hex, shown once>" }, "policies": [] }
```

Side effects: emits the `gitLinks.create` event (field names only), sets
`collections.gitSyncDirection`, inserts a `GitSyncRun`
(`trigger: initial_import`) and schedules `GitSyncRunTask` from
`afterCommit` with `scheduleOptional`.

## `gitSync.update`

Policy: `can(user, "update", link)`. Changing `direction` to `two_way` also
requires `export`.

| Field | Type | Required | Notes |
|---|---|---|---|
| `id` | uuid | yes | |
| `provider` | `GitProvider` | no | |
| `repositoryUrl` | string | no | |
| `accessToken` | string | conditional | **Required** when `provider`, or the URL host or path, changes and the URL has no credentials (FR-007). Optional otherwise (token rotation). |
| `branch`, `folder`, `direction` | | no | Take effect on the next run (Story 5, scenario 1) |

Response `200`: `data: GitLink`. When the provider or repository changed, the
response also includes `webhookSecret` (the regenerated secret, shown once).
Events: `gitLinks.update`, plus `gitLinks.rotate_token` when the token
changed. A changed `branch` or `folder` resets `lastSyncedCommit` to `null`,
so the next run is a full comparison.

## `gitSync.test`

Policy: the same as `create` when no `id` is given, `update` when `id` is
given. It makes exactly one read request sequence to the provider (repository
and branch lookup, FR-008).

| Field | Type | Required | Notes |
|---|---|---|---|
| `id` | uuid | no | Test the stored configuration, optionally with overrides below |
| `provider`, `repositoryUrl`, `accessToken`, `branch` | | conditional | Required when `id` is absent. With `id`, the FR-007 rule applies: changing the repository without a new token returns `ValidationError`. |

Response `200` (the request succeeds even when the connection fails):

```json
{ "data": { "ok": true, "repository": "group/repo", "branch": "main", "headCommit": "9f2c1e7…", "canWrite": true } }
{ "data": { "ok": false, "error": { "status": 401, "excerpt": "…≤500 chars, redacted…", "message": "The access token was rejected", "url": "https://…", "method": "GET", "provider": "gitlab" } } }
```

Blocked addresses return `ok: false`, `status: null` and
`message: "The address of this Git server is not allowed…"`. Event:
`gitLinks.test` (only when `id` is given).

## `gitSync.rotateSecret`

Policy: `update`. Body: `{ id }`. Response:
`{ data: { webhookSecret: "<hex, shown once>" } }`. Event:
`gitLinks.rotate_secret`.

## `gitSync.takeOver`

Policy: `update`, plus `export` for `two_way` links. Body:
`{ id, accessToken? }`. It sets the owner to the actor, optionally replaces
the token, resumes a paused link, and queues a `manual` run. Response:
`data: GitLink`. Events: `gitLinks.take_over`, plus `gitLinks.resume` when the
link was paused.

## `gitSync.sync`

Policy: `update`. Body: `{ id }`. It queues a `manual` inbound run and returns
`data: GitSyncRun`. It returns `ValidationError` when the link is paused or
the workspace is disabled.

## `gitSync.runs`

Policy: `update`. Body: `{ id, offset?, limit? (≤100, default 25) }`.
Response: `data: GitSyncRun[]`, `pagination`. Ordered by `createdAt DESC`.

## `gitSync.conflict`

Policy: `can(user, "update", document)`. Body: `{ documentId }` (a uuid or
urlId, resolved to `document.id`). Response:
`{ data: { conflictPath, conflictAt, webUrl } | null }`.

## `gitSync.delete`

Policy: `can(user, "delete", link)`. This equals `update` on the collection
and is allowed even when the workspace has Git sync off. Body: `{ id }`. It
hard-deletes the link (secrets go with it), cascades runs and mappings, clears
`collections.gitSyncDirection`, and leaves documents untouched (FR-038).
Response: `{ success: true }`. Event: `gitLinks.delete`. Queued Bull jobs exit
early because the link no longer exists.

## Workspace toggle (existing endpoint)

`teams.update` with `{ preferences: { gitSync: boolean } }`. The existing
admin policy and `teams.update` event apply.

## Policies serialized to the client

`server/policies/gitLink.ts` adds:

| Ability | Rule |
|---|---|
| `read` | `can(actor, "read", link.collection)` |
| `update`, `rotateSecret`, `sync`, `listRuns` | `can(actor, "update", collection)` and `isEnabled(team)` |
| `takeOver` | `update`, plus `export` when `two_way` |
| `delete` | `can(actor, "update", collection)` (no enabled check) |
| `createGitLink` (on Collection) | `update` + `isEnabled`, and no link exists |
