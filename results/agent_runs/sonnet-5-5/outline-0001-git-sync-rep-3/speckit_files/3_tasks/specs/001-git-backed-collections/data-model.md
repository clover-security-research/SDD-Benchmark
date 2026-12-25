# Data Model: Git-Backed Collections

All tables use UUID primary keys, `createdAt`/`updatedAt`, and Sequelize models in `server/models/`. Migrations are generated with `yarn sequelize migration:create`.

## GitLink (`git_links`)

One per collection.

| Field | Type | Notes |
|-------|------|-------|
| id | UUID | Also the webhook identifier. |
| teamId | UUID FK teams | Required. |
| collectionId | UUID FK collections | **Unique**: one link per collection (FR-002). |
| ownerId | UUID FK users | The link owner; null only after the user row is hard deleted. |
| provider | enum `github`, `gitlab`, `gitea`, `other` | `other` uses the Gitea adapter. |
| repositoryUrl | string | HTTPS only, credentials stripped (FR-006). |
| branch | string | |
| folder | string | Normalized, no leading or trailing slash, default `docs`. Must not contain `..`. |
| direction | enum `two_way`, `inbound` | Default `two_way`. |
| isPublicRepository | boolean | Default false (FR-022). |
| state | enum `active`, `paused`, `error` | |
| pausedReason | enum `owner_suspended`, `owner_removed`, `owner_lost_access`, null | Set when `paused`. |
| lastSyncedCommit | string, nullable | |
| lastSyncedAt | date, nullable | |
| lastError | text, nullable | Redacted summary (short). |
| token | encrypted | `@Encrypted`, write-only, cleared on take over and unlink. |
| webhookSecret | encrypted | `@Encrypted`, write-only after first display; rotatable. |

**Validation**: URL must parse as `https:`; host must pass the fetch network filter at save/test time; branch and folder non-empty; direction and provider within enums. Embedded credentials are moved into `token` when no token is supplied.

**State transitions**: `active` ⇄ `paused` (owner lifecycle, take over); `active` → `error` (persistent provider failure, e.g. revoked token, deleted branch) → `active` after a successful run or token rotation; any → deleted (unlink; secrets and mappings removed, documents kept).

**Indexes**: unique `(collectionId)`; `(teamId)`; `(ownerId)`.

## GitSyncRun (`git_sync_runs`)

| Field | Type | Notes |
|-------|------|-------|
| id | UUID | |
| gitLinkId | UUID FK git_links (cascade) | |
| direction | enum `inbound`, `outbound`, `reconcile` | |
| commitSha | string | Pushed commit, or resulting commit for outbound. |
| beforeSha | string, nullable | From the push payload. |
| status | enum `pending`, `running`, `succeeded`, `partial`, `failed`, `ignored` | |
| filesChanged | integer | |
| skipped | JSONB array of `{ path, reason }` | Malformed, oversized, non-Markdown, duplicate `resource`, escaping path. |
| attribution | JSONB, nullable | Summary of authors applied. |
| errorSummary | text, nullable | Short, redacted, visible to readers. |
| errorDetail | JSONB, nullable | `{ request, response }` redacted and truncated, managers only. |
| receivedAt / startedAt / finishedAt | dates | Push-to-Outline latency (SC-001) = `finishedAt - receivedAt`. |

**Indexes**: unique `(gitLinkId, direction, commitSha)` for idempotency; `(gitLinkId, status, receivedAt)` for the ordered drain; `(gitLinkId, createdAt)` for history. Old rows are pruned by a cleanup task (keep the most recent 200 per link).

## GitFileMapping (`git_file_mappings`)

| Field | Type | Notes |
|-------|------|-------|
| id | UUID | |
| gitLinkId | UUID FK git_links (cascade) | |
| documentId | UUID FK documents | **Unique** with `gitLinkId`. |
| path | string | Repository path of the file. Unique per link. |
| blobSha | string | Last synced blob (concurrency token). |
| contentHash | string | Hash of last synced Markdown, detects real change. |
| lastSyncedCommit | string | |
| conflictPath | string, nullable | Set when a conflict copy exists (Conflict notice). Cleared when resolved by a later clean sync. |

## Changes to existing models

- **Revision / Event**: nullable JSONB `viaGit` `{ name }` on revisions marks Git-authored edits by non-members. Event `data` carries the same for activity display.
- **TeamPreference**: add `GitSync` (boolean, default true) in `shared/types/team.ts` and `shared/constants`/defaults.
- **Document policy**: deny edit-type abilities when the collection link direction is `inbound`, except for the sync actor.
- **Presenters**: `presentCollection` adds `gitSync` summary; `presentDocument` adds `gitConflictPath` when a mapping has a conflict.
- **Events** (`server/types.ts`): `gitSync.link.created`, `gitSync.link.updated`, `gitSync.link.deleted`, `gitSync.run` (link, commit, files changed, duration), plus normal `documents.*` events.

## Entities from the spec mapped

Git link → `GitLink`; Link secrets → encrypted columns of `GitLink`; Sync run → `GitSyncRun`; Document–file mapping → `GitFileMapping`; Conflict notice → `GitFileMapping.conflictPath`; Commit author → transient value object `GitCommitAuthor { name, email, verified }`, not persisted beyond `viaGit` and run attribution summary.
