# Contract: Git Sync RPC API

Outline's API is RPC-style: every endpoint is `POST /api/<namespace>.<method>` with a JSON body, wrapped responses `{ data, policies?, pagination? }`, and errors `{ ok: false, error, message, status }`. Requests are validated with zod schemas in `plugins/git-sync/server/api/schema.ts`. Routes are registered only when `GIT_SYNC_ENABLED` is true.

**Common rules for every authenticated endpoint below**

- Middleware: `auth()` with `AuthenticationType.APP` and `AuthenticationType.API` allowed for reads (`info`, `runs`, `documentInfo`); mutations (`test`, `create`, `update`, `rotateSecret`, `takeOver`, `delete`, `dismissConflict`) accept only `AuthenticationType.APP`, because they handle credentials.
- `feature(TeamPreference.GitSync)` — fails with `validation_error` "gitSync is currently disabled" when the workspace toggle is off (FR-001).
- `collectionId` accepts a UUID or `urlId` slug. After loading, only `collection.id` is used for queries and writes and returned in responses.
- Authorization: `authorize(user, "manageGitSync", collection)` (= active, not personal, `can(user, "update", collection)`) for every manager endpoint (FR-002). Readers get `authorization_error`.
- `token` and `webhookSecret` never appear in responses, except `webhookSecret` in the `create` and `rotateSecret` responses (FR-006).
- Transactions via the `transaction()` middleware for all mutations; background work is scheduled in `afterCommit` with non-fatal scheduling.

## Shared shapes

```ts
type GitProvider = "github" | "gitlab" | "gitea" | "other";
type GitSyncDirection = "two_way" | "from_git";

/** Returned to managers only. */
interface GitLinkResponse {
  id: string;
  collectionId: string;
  provider: GitProvider;
  repositoryUrl: string;          // credential-free
  branch: string;
  folder: string;
  direction: GitSyncDirection;
  includeEditorEmails: boolean;
  owner: UserPresentation | null; // presentUser
  createdBy: UserPresentation;
  webhookUrl: string;             // https://<workspace>/api/gitSync.webhook?id=<id>
  lastSyncedSha: string | null;
  lastSyncedAt: string | null;
  paused: boolean;
  pausedReason: "owner_suspended" | "owner_removed" | "owner_lost_access" | null;
  lastError: GitSyncErrorResponse | null;
  createdAt: string;
  updatedAt: string;
}

interface GitSyncErrorResponse {
  operation: string;     // e.g. "getBranch", "compare", "readFile", "commit"
  status: number | null; // HTTP status from the provider, null for network errors
  code:
    | "unauthorized" | "forbidden" | "not_found" | "rate_limited"
    | "not_a_git_api" | "server_error" | "network" | "address_not_allowed"
    | "limit_exceeded" | "conflict" | "commit_not_on_branch" | "invalid_payload";
  message: string;       // short, credential-free, localized on the client from code
  at: string;
  runId: string | null;
}

/** Public badge, embedded in the collection presenter (see below). */
interface GitSyncBadge {
  provider: GitProvider;
  repositoryUrl: string;
  branch: string;
  direction: GitSyncDirection;
  lastSyncedSha: string | null;
  lastSyncedAt: string | null;
  commitUrl: string | null;
  openUrl: string;
  paused: boolean;
}
```

## Collection presenter change

`presentCollection` adds `gitSync: GitSyncBadge | null` for every caller who receives the collection (members, and public share visitors through `shares.info` with `isPublic`). Nothing else about the link is included (FR-013, FR-015). The collection's serialized policy gains the ability `manageGitSync`.

## `gitSync.test` (FR-008, FR-009, FR-012)

Rate limit: `RateLimiterStrategy.TenPerMinute` (per user).

Request:

```json
{
  "collectionId": "uuid-or-urlId",
  "provider": "gitlab",
  "repositoryUrl": "https://deploy-user:token@git.example.com/group/repo.git",
  "token": "optional, overrides embedded",
  "branch": "main",
  "folder": "runbooks/"
}
```

If `token` is omitted and nothing is embedded, the stored token of the collection's existing link is used only when the URL's origin equals its `tokenOrigin` (FR-010).

Behavior: one read request for repository info, then one for the branch. No writes, nothing persisted.

Response `200`:

```json
{ "data": { "ok": true, "defaultBranch": "main", "branchExists": true, "canWrite": true } }
```

or, for a provider failure (still HTTP 200 so the form can show it inline):

```json
{ "data": { "ok": false, "error": { "operation": "getRepository", "status": 401, "code": "unauthorized", "message": "401 Unauthorized: the access token was rejected." } } }
```

Blocked address → `ok: false`, `code: "address_not_allowed"`, message says the server address is not allowed and the Outline administrator can allow it (story 1 scenario 8). Non-HTTPS URL → `400 validation_error`.

## `gitSync.create` (FR-004 – FR-007, FR-011, FR-012)

Rate limit: `TenPerMinute`. Body: same fields as `test` plus `direction` (default `two_way`) and `includeEditorEmails` (default `false`); `folder` defaults to `docs/`.

Errors: `validation_error` when the collection already has a link (message: edit or unlink the existing link), when no token is available, or when the URL is invalid. The connection test is run again server-side and must succeed before saving.

Effects: creates `GitLink` (owner = caller), `gitLinks.create` event, and after commit schedules `GitSyncInboundTask` with `trigger: "initial"`; the queued `GitSyncRun` is created in the same transaction so it appears immediately.

Response `200`: `{ "data": { ...GitLinkResponse, "webhookSecret": "hex", "initialRunId": "uuid" } }`.

## `gitSync.info`

Body: `{ "collectionId": "uuid-or-urlId" }`. Manager only. Response: `{ "data": GitLinkResponse | null, "policies": [...] }`.

## `gitSync.update` (FR-010, FR-012, story 5 scenario 1–2)

Rate limit: `TenPerMinute`. Body: `{ "id": "uuid", "provider"?, "repositoryUrl"?, "token"?, "branch"?, "folder"?, "direction"?, "includeEditorEmails"? }`.

- Changing `repositoryUrl` to a different origin without a new token (field or embedded) → `validation_error` "A new access token is required for a different server.", nothing saved.
- Changing `provider` or `repositoryUrl` re-runs the connection test before saving.
- Changing `branch` or `folder` resets `lastSyncedSha` to `null` so the next run is a full reconcile; mappings for paths outside the new folder are removed (documents remain).
- Emits `gitLinks.update` with changed field names.

Response: `{ "data": GitLinkResponse }`.

## `gitSync.rotateSecret`

Body: `{ "id": "uuid" }`. Response: `{ "data": { ...GitLinkResponse, "webhookSecret": "hex" } }`. Old secret stops verifying immediately. Event `gitLinks.update` with `changes: ["webhookSecret"]`.

## `gitSync.takeOver` (FR-038)

Body: `{ "id": "uuid" }`. Manager only. Sets `ownerId` to caller, clears `pausedAt`/`pausedReason`, emits `gitLinks.take_over`, schedules an inbound run with `trigger: "take_over"` from `lastSyncedSha` to branch head. Allowed whether or not the link is paused.

## `gitSync.delete` (FR-039)

Body: `{ "id": "uuid" }`. Deletes the link row (credentials, runs and mappings go with it), emits `gitLinks.delete`. Documents are untouched. Response `{ "success": true }`.

## `gitSync.runs` (FR-014)

Body: `{ "id": "uuid", "offset"?, "limit"? }` (standard pagination, max 25). Manager only.

```ts
interface GitSyncRunResponse {
  id: string;
  direction: "inbound" | "outbound";
  trigger: "initial" | "webhook" | "take_over" | "edit";
  status: "queued" | "running" | "succeeded" | "failed" | "skipped";
  skipReason: string | null;
  beforeSha: string | null;
  commitSha: string | null;
  commitUrl: string | null;
  documentId: string | null;
  filesChanged: number;
  fileErrors: { path: string; reason: string }[];
  error: GitSyncErrorResponse | null;
  startedAt: string | null;
  finishedAt: string | null;
  durationMs: number | null;
}
```

## `gitSync.documentInfo` (FR-035, story 3 scenario 5)

Body: `{ "documentId": "uuid-or-urlId" }`. Requires `can(user, "read", document)`. Returns data only relevant to the caller:

```json
{
  "data": {
    "linked": true,
    "direction": "from_git",
    "path": "runbooks/db/failover.md",
    "conflict": { "path": "runbooks/db/failover.outline-conflict.md", "at": "2026-12-12T10:00:00Z" }
  }
}
```

`path` and `conflict` are included only when `can(user, "update", document)`; otherwise `null`. Documents outside a linked collection return `{ "linked": false }`.

## `gitSync.dismissConflict`

Body: `{ "documentId": "uuid-or-urlId" }`. Requires `manageGitSync` on the document's collection. Clears `conflictPath`/`conflictAt`.

## Team preference

Existing `teams.update` with `{ "preferences": { "gitSync": false } }` (admin only). When turned off, links stay stored, webhooks return 401, runs are `skipped (disabled)`, and the collection presenter returns `gitSync: null`.

## Error mapping summary

| Condition | Response |
|---|---|
| Not signed in | `401 authentication_required` |
| Lacks Manage | `403 authorization_error` |
| Workspace toggle off | `400 validation_error` |
| Bad input, non-HTTPS URL, link exists, missing token, new origin without token | `400 validation_error` |
| Rate limited | `429 rate_limit_exceeded` |
| Provider failure in `test` | `200` with `ok: false` and `GitSyncErrorResponse` |
| Provider failure in `create`/`update` connection check | `400 validation_error` with the same credential-free message |
