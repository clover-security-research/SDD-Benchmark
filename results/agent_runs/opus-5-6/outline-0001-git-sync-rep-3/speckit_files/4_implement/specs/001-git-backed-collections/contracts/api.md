# Contract: HTTP API

RPC style, `POST /api/<method>`, with Zod validation and the usual `{ data, policies }` envelope. Unless stated, a caller who cannot read the collection gets the same `404` as for an unknown ID.

## Links

| Method | Access | Input | Result |
|---|---|---|---|
| `gitLinks.list` | Member; returns only links on readable collections | `collectionId?`, pagination | `GitLink[]` |
| `gitLinks.info` | Read collection | `id` or `collectionId` | `GitLink` |
| `gitLinks.runs` | Read collection | `id`, pagination | `GitSyncRun[]` |
| `gitLinks.test` | Manage collection | Connection fields, or `id` to test the stored token (optionally with a new branch or folder) | `{ ok, status?, code?, excerpt?, request?, fileCount? }`; saves nothing |
| `gitLinks.create` | Manage collection | Connection fields, `acknowledged` | `GitLink` |
| `gitLinks.update` | Manage collection | `id`, `branch?`, `folder?`, `direction?`, `accessToken?`, `acknowledged?` | `GitLink` |
| `gitLinks.takeover` | Manage collection | `id`, `accessToken` | `GitLink` |
| `gitLinks.sync` | Manage collection | `id` | `GitLink` |
| `gitLinks.rotate_secret` | Manage collection | `id` | `GitLink` with the new secret |
| `gitLinks.delete` | Manage collection | `id` | `{ success }` |

**Connection fields**: `collectionId`, `provider`, `repositoryUrl`, `accessToken?`, `branch`, `folder` (default `docs/`), `direction` (default `two_way`).

Rules:

- `accessToken` is required, either as a field or inside `repositoryUrl`. The field wins. It is not named `token`, because the API reads that field as the session token. In a URL the password is the token, or the user name if there is no password.
- `acknowledged: true` is required to create a two-way link or change a link to two-way (FR-008).
- `provider` and `repositoryUrl` are rejected by `update`.
- `create` and `takeover` check the connection first, outside the transaction, and save nothing on failure.
- `test` returns connection failures with HTTP 200 and `ok: false`. `gitLinks.test`, `create` and `takeover` are rate limited to 10 per minute.
- If the workspace switch is off or the feature is unavailable, all methods except `list`, `info`, `runs`, `update` with only `accessToken`, and `delete` return `403`.

### `GitLink`

| Fields | Visible to |
|---|---|
| `id`, `collectionId`, `provider`, `repositoryUrl`, `branch`, `folder`, `direction`, `status`, `pausedReason`, `errorCode`, `lastSyncedCommit`, `lastSyncedAt`, `openUrl`, `owner` | Readers |
| `webhookUrl`, `webhookSecret`, `lastError` | Managers only, omitted otherwise |

The token is never returned. `GitSyncRun.errorDetails` and skipped file details are managers only. Policies expose `read`, `update` and `delete` on a link, and `linkGit` on a collection.

## Approved servers (self-hosted only)

| Method | Access | Input |
|---|---|---|
| `gitServers.list` | Workspace admin | — |
| `gitServers.create` | Workspace admin, `AuthenticationType.APP` | `url` or `host`, `port?` |
| `gitServers.delete` | Workspace admin, `AuthenticationType.APP` | `id` |

IP literals in a never-allowed range are rejected on creation, and all addresses are checked again on each connection. On the cloud service these methods return `403`.

## Changes to existing responses

- `shares.info`: for a collection share, adds `gitSync: { repositoryUrl, branch, lastSyncedCommit, lastSyncedAt, openUrl }`. Nothing else, and nothing on shares of single documents.
- Documents: non-public responses add `gitAttribution`, and `gitConflict: { path, url }` when a conflict is open.
- Revisions: `sourceMetadata.git`. Notifications: `data.git`. Events: `data.git`.
- `teams.update`: accepts `preferences.gitSync`.

## Error codes

Readers see only a general reason: `authentication_failed`, `permission_denied`, `not_found`, `branch_protected`, `rate_limited`, `unreachable`, `server_not_approved`, `folder_missing`, `too_many_files`, `invalid_response`, `internal`.

Managers also see `{ method, url, status, excerpt }`, redacted, with the excerpt limited to 500 characters of plain text.

## Realtime and events

- WebSocket `gitLinks.update` and `gitLinks.delete` go to the collection room with the reader fields only. Managers refetch.
- Audit events: `gitLinks.create`, `.update`, `.takeover`, `.pause`, `.delete`, `.replace_token`, `.rotate_secret`, `.sync`; `gitServers.create`, `.delete`.
- `gitLinks.sync` data: `runId`, `commit`, `filesChanged`, `duration`, `status`.
- `DeliverWebhookTask` lists these events as ignored. Document and revision events are delivered as usual.
