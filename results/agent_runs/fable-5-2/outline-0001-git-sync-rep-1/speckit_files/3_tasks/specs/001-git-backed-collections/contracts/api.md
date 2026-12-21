# Contract: Git sync API

RPC-style `POST` endpoints under `/api/`, registered by `plugins/gitsync` through `Hook.API`. Requests are validated with zod schemas in `plugins/gitsync/server/api/schema.ts`; responses use the standard `{ data, policies }` envelope and standard error responses. Entities are described in [../data-model.md](../data-model.md).

Unless stated otherwise every endpoint requires an authenticated workspace member, and returns the standard not-found or authorization error when Git sync is unavailable for the installation.

"Manager" means `can(user, "update", collection)`. "Reader" means `can(user, "read", collection)`.

## Presented shapes

### `GitLink` by audience

| Field | Public share | Reader | Manager |
|-------|:-----------:|:------:|:-------:|
| `repositoryUrl` (no credentials), `branch`, `lastSyncedCommit`, `lastSyncedAt`, `openInGitUrl` | ✓ | ✓ | ✓ |
| `id`, `collectionId`, `provider`, `folder`, `direction`, `state`, `pausedReason`, `health` | | ✓ | ✓ |
| `owner` (`id`, `name`, `avatarUrl`) | | ✓ | ✓ |
| `lastError.classification`, `lastError.summary` | | ✓ | ✓ |
| `lastError.status`, `lastError.request`, `lastError.response` | | | ✓ |
| `webhookUrl`, `commitEmailMode`, `showOnPublicShare` | | | ✓ |
| `webhookSecret` | | | only from `gitLinks.create`, `gitLinks.secret`, `gitLinks.rotate_secret` |
| access token, username | never | never | never |

### `GitSyncRun`

Readers: `id`, `direction`, `trigger`, `status`, `commit`, `filesChanged`, `skippedCount`, `startedAt`, `finishedAt`, `createdAt`, `error.classification`, `error.summary`.

Managers additionally: `skipped[]`, `error.status`, `error.request`, `error.response`.

### `TestResult`

```text
{ ok: boolean,
  classification?: "authentication_failed" | "not_found" | "not_git_server"
                 | "unreachable" | "blocked_address",
  status?: number,           // HTTP status when a reply was received
  excerpt?: string,          // plain text, at most 500 characters, redacted
  canWrite?: boolean }       // when ok, whether the token can push
```

## Endpoints

| Endpoint | Who | Request | Response | Notes |
|----------|-----|---------|----------|-------|
| `gitLinks.info` | Reader | `{ collectionId }` | `GitLink` or `null` | Fields by audience. |
| `gitLinks.info` (public) | Anyone | `{ shareId }` | `GitLink` (public fields) or `null` | No authentication. Returns `null` unless the share is a published, unexpired share of the linked collection and `showOnPublicShare` is on. Rate-limited. |
| `gitLinks.create` | Manager | `{ collectionId, provider, repositoryUrl, accessToken?, branch, folder?, direction?, commitEmailMode?, showOnPublicShare?, acknowledgeRepositoryVisibility? }` | `GitLink` (manager) plus `webhookSecret` | Refused when the workspace preference is off (FR-002) or the collection already has a link (FR-004). `repositoryUrl` may carry credentials; they become the token when `accessToken` is absent. A token is required one way or the other. `direction: "two_way"` requires `acknowledgeRepositoryVisibility: true` (FR-041). Creates the link with the caller as owner and queues the first import. |
| `gitLinks.update` | Manager | `{ id, branch?, folder?, direction?, accessToken?, commitEmailMode?, showOnPublicShare? }` | `GitLink` (manager) | `provider` and `repositoryUrl` are not accepted (FR-010). Changing branch or folder clears `lastSyncedCommit` and queues a reconcile. Switching to `two_way` requires the acknowledgement flag. |
| `gitLinks.rotate_secret` | Manager | `{ id }` | `{ webhookSecret }` | The previous secret stops working at once. |
| `gitLinks.secret` | Manager | `{ id }` | `{ webhookSecret }` | `AuthenticationType.APP` only; rate-limited. |
| `gitLinks.test` | Manager | `{ id, accessToken? }` or `{ collectionId, provider, repositoryUrl, accessToken?, branch, folder? }` | `TestResult` | Rate-limited. Never contains credentials. With `id`, the stored URL is used and a supplied token is only ever sent to that stored host. |
| `gitLinks.take_over` | Manager | `{ id, accessToken? }` | `GitLink` (manager) | Caller becomes owner; omitted token keeps the stored one. Sets `active`, queues catch-up in both directions. |
| `gitLinks.delete` | Manager | `{ id }` | `{ success: true }` | Deletes link, credentials, mappings and runs. Documents stay. |
| `gitSyncRuns.list` | Reader | `{ gitLinkId, limit? ≤ 20 }` | `GitSyncRun[]` | Fields by audience. |
| `gitApprovedHosts.list` | Workspace admin | `{}` | `GitApprovedHost[]` | Unavailable when cloud hosted. |
| `gitApprovedHosts.create` | Workspace admin | `{ host }` | `GitApprovedHost` | Rejects loopback, link-local, unspecified, multicast and metadata literals. `AuthenticationType.APP` only. |
| `gitApprovedHosts.delete` | Workspace admin | `{ id }` | `{ success: true }` | Takes effect on the next request to that host. |

## Validation rules (shared by create, update and test)

- `repositoryUrl`: parses as a URL, scheme `https:`, has a hostname, at most 1024 characters. Userinfo, query and fragment are removed before storing.
- `branch`: 1 to 255 characters, no control characters, spaces, `..`, `~`, `^`, `:`, `?`, `*`, `[`, `\`, and does not start with `-` or end with `/` or `.lock`.
- `folder`: relative path; no empty, `.` or `..` segments, no backslash; normalised to end with `/`. Empty means the repository root.
- `accessToken`: 1 to 4096 characters. Never echoed in errors or validation messages.
- Slug or UUID inputs are resolved once; subsequent queries and stored foreign keys use the canonical UUID.

## Authorization and side effects

- Every mutation reloads the collection and checks `update` for the caller inside the transaction; a non-manager changes nothing (US1-2).
- Mutations write the events listed in research D16; follow-up tasks are scheduled from `afterCommit` with non-fatal scheduling.
- The workspace preference `gitSync` is changed through the existing `team.update` endpoint by workspace admins.

## Additions to existing responses

- `documents.info` and document list presenters: optional `gitSync: { readOnly, conflict, path, url }`.
- Revision presenter: `sourceMetadata.authType` may be `"git"`, with `sourceMetadata.git: { commit, authorName? }`.
- Content writes to a read-only synced document (REST, MCP or collaboration) are refused with the standard authorization error.
