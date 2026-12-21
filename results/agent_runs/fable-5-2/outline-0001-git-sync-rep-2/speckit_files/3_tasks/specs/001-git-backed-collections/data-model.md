# Data Model: Git-Backed Collections

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

Four new tables and one new column. All models are Sequelize models in `server/models/`, created by one migration generated with `yarn sequelize migration:create --name=create-git-sync`.

## Enums (`shared/types/gitSync.ts`)

| Enum | Values |
|---|---|
| `GitSyncProvider` | `github`, `gitlab`, `gitea`, `other` |
| `GitSyncDirection` | `two_way`, `from_git` |
| `GitSyncState` | `active`, `paused`, `failing` |
| `GitSyncPausedReason` | `owner_suspended`, `owner_removed`, `owner_lost_manage` |
| `GitSyncAuthorEmailMode` | `personal`, `anonymous` |
| `GitSyncRunDirection` | `inbound`, `outbound` |
| `GitSyncRunTrigger` | `initial`, `webhook`, `takeover`, `manual`, `document` |
| `GitSyncRunStatus` | `pending`, `running`, `succeeded`, `partial`, `failed`, `skipped` |
| `GitSyncErrorCategory` | `authentication`, `not_found`, `unreachable`, `not_permitted`, `unexpected_response`, `limit_exceeded`, `commit_not_on_branch` |

Also: `AuthenticationType.GIT = "git"` in `shared/types/auth.ts`, `TeamPreference.GitSync = "gitSync"` with default `true` in `shared/constants.ts`.

## GitSync (`git_syncs`) — the Git link

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `teamId` | UUID FK `teams`, cascade | |
| `collectionId` | UUID FK `collections`, cascade | unique: a collection has at most one link (FR-002) |
| `ownerId` | UUID FK `users` | the creator, or whoever last took over |
| `provider` | STRING | `GitSyncProvider` |
| `repositoryUrl` | STRING(2048) | HTTPS, no userinfo, no query or fragment |
| `branch` | STRING(255) | |
| `folder` | STRING(1024) | normalised, relative, default `docs/`, always ends with `/` |
| `direction` | STRING | `GitSyncDirection`, default `two_way` |
| `state` | STRING | `GitSyncState`, default `active` |
| `pausedReason` | STRING null | set only while `paused` |
| `webhookId` | STRING(64) | random, URL-safe, unique; forms the webhook URL |
| `lastSyncedCommit` | STRING(64) null | |
| `lastSyncedAt` | DATE null | |
| `lastError` | JSONB null | `{ category, status?, method?, url?, excerpt?, at }`, already redacted |
| `showOnPublicShares` | BOOLEAN | default `false` (FR-033) |
| `authorEmailMode` | STRING | `GitSyncAuthorEmailMode`, default `personal` (FR-028) |
| `createdAt`, `updatedAt` | DATE | |

**Indexes**: unique `(collectionId)`; unique `(webhookId)`; `(teamId)`; `(ownerId)`.

**Not paranoid**: unlinking deletes the row (FR-038).

**Validation**:

- `repositoryUrl` must parse as a URL with protocol `https:` and a host name; userinfo is removed before validation and never stored (FR-004, FR-005).
- `branch` must be non-empty, contain no whitespace, control characters, `..`, `~`, `^`, `:`, `?`, `*`, `[` or `\`, and must not start or end with `/`.
- `folder` must be relative, with no `..` segment, backslash or NUL after normalisation.
- `ownerId` must belong to `teamId`.
- Changing `provider` or `repositoryUrl` requires a new access token in the same request (FR-035).

**Associations**: `belongsTo` Team, Collection, User (`owner`); `hasOne` GitSyncCredential; `hasMany` GitSyncRun, GitSyncFile.

**Events**: `gitSync.created`, `gitSync.updated`, `gitSync.deleted` via `createWithCtx`, `updateWithCtx`, `destroyWithCtx` (FR-039). `@SkipChangeset` on `webhookId`, `lastSyncedCommit`, `lastSyncedAt`, `lastError`.

**State transitions**:

```text
            create
              │
              ▼
   ┌──────► active ◄──────────────────────┐
   │          │  │                        │
   │  run     │  │ owner suspended,       │ take over
   │  succeeds│  │ removed or lost Manage │ (new owner)
   │          │  ▼                        │
   │          │ paused ───────────────────┘
   │          │
   │          │ run fails
   │          ▼
   └─────── failing ── owner check fails ──► paused
```

- `failing` returns to `active` when a later run succeeds.
- `paused` leaves only through take-over.
- The workspace switch being off does not change `state`; processing is skipped while it is off.
- Unlink, collection archive and collection delete remove the row from any state.

## GitSyncCredential (`git_sync_credentials`) — link credentials

| Field | Type | Notes |
|---|---|---|
| `gitSyncId` | UUID PK, FK `git_syncs`, cascade | one row per link |
| `accessToken` | BLOB | `@Encrypted` |
| `webhookSecret` | BLOB | `@Encrypted`, 32 random bytes, hex |
| `createdAt`, `updatedAt` | DATE | |

- Never included by a default scope, never passed to a presenter, no changeset (`@SkipChangeset` on both columns).
- Loaded explicitly only by provider construction, webhook verification, `gitSync.revealSecret` and redaction.
- Replaced token or rotated secret overwrite the value in place; the old value is not kept.

## GitSyncRun (`git_sync_runs`) — sync run

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `gitSyncId` | UUID FK `git_syncs`, cascade | |
| `teamId` | UUID FK `teams`, cascade | |
| `direction` | STRING | `GitSyncRunDirection` |
| `trigger` | STRING | `GitSyncRunTrigger` |
| `status` | STRING | `GitSyncRunStatus`, default `pending` |
| `deliveryKey` | STRING(64) null | `sha256(ref, before, after)` for webhook runs |
| `beforeCommit` | STRING(64) null | |
| `afterCommit` | STRING(64) null | inbound: commit applied. Outbound: commit created |
| `changes` | JSONB null | inbound webhook only: normalised `{ added[], modified[], removed[] }` paths, capped at the per-run file limit |
| `filesChanged` | INTEGER | default 0 |
| `truncated` | BOOLEAN | default `false`; a limit stopped the run (FR-018) |
| `skipped` | JSONB null | `[{ path, reason }]`, capped at 100 entries |
| `error` | JSONB null | same shape as `GitSync.lastError`, redacted |
| `documentId` | UUID null | outbound: the document committed |
| `actorId` | UUID null FK `users` | the owner the run acted for, or the editor for outbound |
| `startedAt`, `finishedAt` | DATE null | duration is derived |
| `createdAt`, `updatedAt` | DATE | `createdAt` orders the queue |

**Indexes**: unique `(gitSyncId, deliveryKey)` where `deliveryKey` is not null (FR-013); `(gitSyncId, status, createdAt)` for draining; `(gitSyncId, createdAt)` for listing; `(createdAt)` for cleanup.

**State transitions**: `pending → running → succeeded | partial | failed`; `pending → skipped` (other branch, nothing under the folder, already applied). `partial` means some files were skipped or the run was truncated. A `running` run older than its lock is reset to `pending` by the sweeper.

**Events**: `gitSync.run` when a run finishes, with `{ gitSyncId, commit, filesChanged, durationMs, outcome }`.

## GitSyncFile (`git_sync_files`) — synced file

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `gitSyncId` | UUID FK `git_syncs`, cascade | |
| `documentId` | UUID FK `documents`, cascade | |
| `path` | STRING(1024) | relative to the repository root; ends with `/` for a placeholder directory document |
| `blobSha` | STRING(64) null | blob id last read from or written to Git |
| `contentHash` | STRING(64) null | SHA-256 of the OKF file Outline would write for the last synced state |
| `lastCommit` | STRING(64) null | |
| `conflictPath` | STRING(1024) null | set while a conflict copy exists (FR-029) |
| `conflictedAt` | DATE null | |
| `createdAt`, `updatedAt` | DATE | |

**Indexes**: unique `(gitSyncId, path)`; unique `(gitSyncId, documentId)`; `(documentId)`.

**Rules**:

- A row is only ever created for a document whose `collectionId` equals the link's `collectionId`. The row is removed when the document is archived, deleted or moved out of the collection (FR-020).
- The document for a path is found by front matter reference first (scoped to the collection), then by this table, otherwise a new document is created (FR-020, FR-021).
- Outbound compares `contentHash` to decide whether there is anything to commit and `blobSha` to detect that Git changed (FR-029, FR-030).

## Changes to existing models

| Model | Change | Purpose |
|---|---|---|
| `Collection` | new nullable column `gitSyncDirection` (STRING), maintained in the link's transactions | synchronous policy check for *From Git only* (FR-031); exposed by `presentCollection` |
| `Revision` | `createFromDocument` accepts optional source metadata merged with `authType` | Git attribution (FR-025) |
| `Team` | new preference key `gitSync` in the existing `preferences` JSONB | workspace switch (FR-001); no migration |
| `Event` | new names `gitSync.created`, `gitSync.updated`, `gitSync.deleted`, `gitSync.run` in `server/types.ts` | audit trail (FR-039) |

`SourceMetadata` (in `shared/types/attachments.ts`) is reused without new fields for Git attribution: `authType: "git"`, `createdByName` (commit author name as stated), `externalId` (commit id), `externalUrl` (commit page).

## Spec entities to storage

| Spec entity | Storage |
|---|---|
| Git link | `git_syncs` |
| Link credentials | `git_sync_credentials` |
| Sync run | `git_sync_runs` |
| Synced file | `git_sync_files` |
| Git attribution | `revisions.sourceMetadata`, `events.authType` |
| Conflict copy | `git_sync_files.conflictPath` plus the file in the repository |
