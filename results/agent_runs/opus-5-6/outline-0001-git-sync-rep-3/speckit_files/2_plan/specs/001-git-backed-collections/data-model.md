# Data Model: Git-Backed Collections

Decisions are explained in [research.md](./research.md). All tables have UUID `id`, `createdAt` and, unless noted, `updatedAt`.

## New tables

### `git_links` — model `GitLink` (event namespace `gitLinks`)

| Field | Type | Rules |
|---|---|---|
| `teamId` | UUID, FK teams, cascade | Required |
| `collectionId` | UUID, FK collections, cascade | Required, **unique** (FR-002); not a personal collection |
| `ownerId` | UUID, FK users, set null | Link owner; null forces `paused` |
| `provider` | string | `github`, `gitlab`, `gitea`, `other`; immutable |
| `repositoryUrl` | string(1024) | HTTPS; no user info, query or fragment; immutable |
| `apiUrl` | string(1024) | Derived from the URL; managers only |
| `branch` | string(255) | Valid Git ref name |
| `folder` | string(1024) | Default `docs`; normalized, empty means the repository root; no `..`, `.git`, backslash or control characters |
| `direction` | string | `two_way` (default), `from_git` |
| `status` | string | `active`, `paused`, `failing` |
| `pausedReason` | string, null | `owner_suspended`, `owner_removed`, `owner_not_manager` |
| `errorCode` | string, null | General reason; safe for readers |
| `lastSyncedCommit`, `lastSyncedAt` | string(64), date, null | Set only after a complete run |
| `syncRequestedAt` | date, null | Latest signal |
| `nextAttemptAt`, `failureCount` | date null, integer | Retry state |
| `generation` | integer, default 0 | Increments on pause, takeover and settings changes |

Indexes: unique `collectionId`; `teamId`; `ownerId`; (`status`, `syncRequestedAt`). Rows are hard-deleted on unlink or collection deletion.

**Folder overlap**: Under an advisory lock on the workspace, compare links with the same repository (host and path, ignoring case) and branch. If one folder contains the other and either link is two-way, refuse. Check on create and when branch, folder or direction changes.

### `git_link_credentials` — model `GitLinkCredential`

| Field | Type | Rules |
|---|---|---|
| `linkId` | UUID, FK git_links, cascade | Unique |
| `token` | blob, `@Encrypted`, `@SkipChangeset` | Deleted on takeover and unlink; never presented |
| `webhookSecret` | blob, `@Encrypted`, `@SkipChangeset` | 32 random bytes; managers only |

Never included by default. Never used in an event.

### `git_synced_files` — model `GitSyncedFile`

| Field | Type | Rules |
|---|---|---|
| `linkId` | UUID, FK, cascade | |
| `documentId` | UUID, FK documents, set null | Null for a skipped file that has no document |
| `kind` | string | `file`, or `folder` for a generated parent |
| `path` | text | Relative to the repository |
| `blobSha` | string(64), null | As last synced; null for folders and unsent documents |
| `contentHash` | string(64), null | Document as last synced |
| `pendingBlobSha` | string(64), null | Set before a push, for crash recovery |
| `titleStyle` | string | `frontmatter`, `heading`, `both`, `filename` |
| `frontMatter` | JSONB, null | Parsed fields to preserve, in order |
| `assets` | JSONB | `{ attachmentId, path?, url?, blobSha? }[]` |
| `dirtyAt`, `lastSentAt` | date, null | First unsent change; last commit |
| `editorIds` | UUID[] | Editors since the last commit, latest last |
| `conflictStatus` | string, null | `pending`, `committed` |
| `conflictPath`, `conflictRevisionId` | text, UUID, null | |
| `skippedReason`, `skippedBlobSha` | string, null | Avoids retrying an unchanged bad file |
| `archivedAt` | date, null | Set when this link archived the document |

Indexes: unique (`linkId`, `path`); unique (`linkId`, `documentId`) where not null; (`linkId`, `dirtyAt`) where not null. Array and JSON values are replaced, not mutated.

### `git_sync_runs` — model `GitSyncRun`

`linkId` (FK, cascade), `teamId`, `trigger` (`link`, `push`, `edit`, `manual`, `sweep`, `takeover`, `settings`), `status` (`running`, `succeeded`, `failed`, `aborted`), `baseCommit`, `headCommit`, `filesAdded/Updated/Moved/Archived/Skipped`, `commitsSent`, `conflicts`, `total` and `processed` (progress), `warnings` (JSONB, at most 100 of `{ path, code }`), `errorCode`, `errorDetails` (JSONB: `method`, `url`, `status`, `excerpt`, redacted, managers only), `requestedAt`, `startedAt`, `finishedAt`.

Index (`linkId`, `createdAt`). A run that finds nothing to do is not stored. Deleted after 90 days.

### `git_servers` — model `GitServer` (event namespace `gitServers`)

`teamId`, `host` (lower case), `port` (default 443), `approvedById`, no `updatedAt`. Unique (`teamId`, `host`, `port`). Self-hosted only.

## Changes to existing tables

| Table | Column | Purpose |
|---|---|---|
| `collections` | `isGitManaged` boolean, not null, default false | Read-only state for policies |
| `documents` | `gitAttribution` JSONB, null | Attribution of the latest change |

## Shared types

- `GitAttribution`: `linkId`, `commit`, `authorName` (plain text, 255 characters at most), `creditedUserId?`. Used in `SourceMetadata.git`, `NotificationData.git` and `documents.gitAttribution`. `Event.data.git` adds `linkOwnerId`.
- `TeamPreference.GitSync`, default `true`.
- `NotificationEventType.GitLinkPaused`, default enabled.
- Enums `GitProviderType`, `GitSyncDirection`, `GitLinkStatus`, `GitSyncErrorCode`.

## Link state

| From | Trigger | To | Effects |
|---|---|---|---|
| — | Create | `active` | Store credentials, set `isGitManaged`, request a full sync |
| `active` | Permanent error, or 5 temporary failures | `failing` | Store redacted error |
| `failing` | Successful run | `active` | Clear error |
| `active`, `failing` | Owner suspended, removed or no longer a manager | `paused` | Increment `generation`, notify managers |
| `paused`, any | Takeover with a new token | `active` | Replace token and owner, increment `generation`, request a sync |
| any | Unlink or collection deleted | removed | Delete link, credentials, tracked files and runs; clear `isGitManaged` |

- Restoring the owner's access does not resume a paused link. The owner can take it over again.
- Workspace switch off and archived collections are *conditions checked at run time*, not states. Turning the switch on or restoring the collection requests a sync.
- Document edits continue to mark rows dirty while a link cannot run, so catch-up is complete.

## Synced file state

| Git | Outline | Result |
|---|---|---|
| Changed | Unchanged | Apply to the document |
| Unchanged | Changed | Commit after the 60-second delay |
| Changed | Changed | Conflict ([R10](./research.md#r10-conflicts)) |
| Deleted | Unchanged | Archive the document, keep the row |
| Deleted | Changed | Archive, and commit a conflict copy |
| Reappeared | Archived by link | Restore and update |
| Unchanged | Archived, deleted, unpublished or moved out | Remove the file in a commit |
| Changed | Moved out of the collection | Leave that document alone, create a new one |
| `index.md` deleted, other files remain | — | Keep the parent with empty content, `kind` becomes `folder` |
