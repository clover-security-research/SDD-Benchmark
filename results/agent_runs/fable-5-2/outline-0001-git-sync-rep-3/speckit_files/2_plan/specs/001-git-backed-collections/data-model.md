# Data Model: Git-Backed Collections

**Feature**: `001-git-backed-collections` | **Date**: 2026-12-21

Sequelize models live in `server/models/`, migrations in `server/migrations/` (created with `yarn sequelize migration:create`). Reasons for the choices are in [research.md](./research.md).

## GitLink (`git_links`)

The connection between one collection and one repository folder. Contains nothing secret.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | Also identifies the link in its webhook address. |
| `teamId` | UUID, FK `teams`, cascade | |
| `collectionId` | UUID, FK `collections`, cascade | Unique (FR-003). |
| `ownerId` | UUID, FK `users`, set null on delete | A link without an owner is paused. |
| `createdById` | UUID, FK `users`, set null on delete | |
| `provider` | enum `github`, `gitlab`, `gitea`, `other` | |
| `repositoryUrl` | string (≤ 2,048) | HTTPS, no user info, no query, no fragment. |
| `branch` | string (≤ 255) | |
| `folder` | string (≤ 1,024) | Normalized, no leading or trailing slash; empty for the repository root. Default `docs`. |
| `direction` | enum `two_way`, `from_git` | Default `two_way`. |
| `state` | enum `active`, `paused`, `failing` | |
| `pausedReason` | enum `owner_suspended`, `owner_removed`, `owner_lost_manage`, null | |
| `lastSyncedCommit` | string(64), null | |
| `lastSyncedAt` | timestamp, null | |
| `lastError` | JSONB, null | `SyncError`, below. Sanitized before it is stored. |
| `consecutiveFailures` | integer | Default 0. |
| `createdAt`, `updatedAt` | timestamp | |

Not paranoid: unlinking deletes the row.

**Validation**

- `repositoryUrl` parses as a URL with protocol `https:` and a host; user info is rejected at the model (the request schema has already split it off).
- `branch` is a valid ref name: no `..`, no control characters, no leading `-`, no trailing `/` or `.lock`.
- `folder` has no `.` or `..` segment, no backslash, no encoded separator, and is not absolute.
- The collection is not personal, and belongs to `teamId`.

**Indexes**: unique `(collectionId)`; `(teamId)`; `(ownerId)`.

**Derived, not stored**: `isOperational` is true when the installation switch and `TeamPreference.GitSync` are on, the collection is active, `state` is not `paused`, and the owner is an active member with Manage on the collection. It is evaluated whenever the link is about to be used.

**State transitions**

```text
            create / take over / successful run
   ┌──────────────────────────────────────────────┐
   ▼                                              │
active ──5 consecutive failed runs──▶ failing ────┘
   │                                    │
   └──owner suspended, removed, or──────┴──▶ paused ──take over──▶ active (catch-up run)
      without Manage
```

Turning Git sync off for the workspace does not change `state`; the link is simply not operational until it is turned on again, when a catch-up run is queued for each active link.

## GitLinkCredential (`git_link_credentials`)

Secrets for a link, one row per link, never loaded with the link by default.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `gitLinkId` | UUID, FK `git_links`, cascade | Unique. |
| `teamId` | UUID, FK `teams`, cascade | |
| `username` | encrypted blob, null | Basic-auth user name when one was supplied. |
| `accessToken` | encrypted blob | Never returned by any presenter. |
| `webhookSecret` | encrypted blob | 32 random bytes, hex. Returned only by the reveal and rotate routes. |
| `repositoryUrl` | string | The URL the token was saved for; the transport refuses to use the token for any other. |
| `createdAt`, `updatedAt` | timestamp | |

All three encrypted columns use `@Encrypted` and `@SkipChangeset`, so they never appear in event changesets.

## GitSyncRun (`git_sync_runs`)

One inbound or outbound synchronization. Also the ordered work queue for a link.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `gitLinkId` | UUID, FK `git_links`, cascade | |
| `teamId` | UUID, FK `teams`, cascade | |
| `direction` | enum `inbound`, `outbound` | |
| `trigger` | enum `link_created`, `webhook`, `document_change`, `takeover`, `settings_changed`, `workspace_enabled` | |
| `status` | enum `pending`, `running`, `succeeded`, `succeeded_with_warnings`, `failed`, `skipped` | |
| `ref` | string, null | Branch named by the notification. |
| `commit` | string(64), null | The notification's resulting commit, then the commit actually synced. |
| `documentId` | UUID, null | For outbound runs. |
| `filesTotal`, `filesProcessed`, `filesChanged` | integer | Progress for the panel. |
| `warnings` | JSONB array | `{ path, code, message }`, at most 100. |
| `warningCount` | integer | |
| `error` | JSONB, null | `SyncError`. |
| `attempts` | integer | |
| `startedAt`, `finishedAt` | timestamp, null | Duration is derived. |
| `createdAt` | timestamp | Processing order. |

**Indexes**: `(gitLinkId, createdAt)`; partial `(gitLinkId)` where `status = 'pending'`.

**Retention**: the 50 most recent per link; older rows are deleted after each run.

**Status transitions**: `pending → running → succeeded | succeeded_with_warnings | failed`; `pending → skipped` when the commit is not new, the branch is not the link's, or the link is not operational; `failed → pending` on retry.

**Warning codes**: `file_too_large`, `invalid_front_matter`, `resource_outside_collection`, `duplicate_resource`, `image_not_permitted`, `image_too_large`, `unsupported_entry`, `path_not_permitted`.

## GitSyncedDocument (`git_synced_documents`)

The manifest: which file a document corresponds to and what both sides looked like when they last matched.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `gitLinkId` | UUID, FK `git_links`, cascade | |
| `teamId` | UUID, FK `teams`, cascade | |
| `documentId` | UUID, FK `documents`, cascade | Unique. |
| `path` | string (≤ 1,024) | Repository-relative. Unique per link. |
| `blobSha` | string(64), null | Git blob of the file at the last sync; null before the first commit of a document created in Outline. |
| `contentHash` | string(64), null | SHA-256 of Outline's Markdown for the document at the last sync. |
| `lastSyncedCommit` | string(64), null | |
| `images` | JSONB | `{ path, blobSha, attachmentId }[]`. |
| `conflictPath` | string, null | Path of the conflict copy while it exists on the branch. |
| `conflictedAt` | timestamp, null | |
| `createdAt`, `updatedAt` | timestamp | |

**Indexes**: unique `(documentId)`; unique `(gitLinkId, path)`.

Deleting the link deletes its manifest; the documents stay (FR-040).

## Changes to existing models

| Model | Change | Why |
|---|---|---|
| `Collection` | New nullable column `gitSyncDirection` (`two_way`, `from_git`). Written in the same transaction as link create, update and delete. | Lets the synchronous document policy make *From Git only* collections read-only (FR-035). |
| `Revision`, `Document` (`sourceMetadata`) | `SourceMetadata` in `shared/types` gains optional `git: { commit, authorName, linkId }`. | FR-028. No migration; the column is JSONB. |
| `Team` (`preferences`) | `TeamPreference.GitSync`, default `true`. | FR-001. No migration. |
| `Event` | New names `gitLinks.create`, `gitLinks.update`, `gitLinks.takeover`, `gitLinks.pause`, `gitLinks.resume`, `gitLinks.delete`, `gitSyncRuns.finish`; document events from Git carry `data.git = { commit, authorName, userId }`. | FR-046. |

## Value objects

**SyncError** (stored in `GitLink.lastError` and `GitSyncRun.error`)

| Field | Notes |
|---|---|
| `code` | `authentication_failed`, `repository_not_found`, `branch_not_found`, `address_not_permitted`, `redirect_not_permitted`, `server_error`, `timeout`, `limit_exceeded`, `push_rejected`, `unknown` |
| `summary` | Plain-language sentence shown to signed-in readers. Built from `code` only. |
| `detail` | `{ method, url, status, excerpt }` for managers. `url` without user info or query; `excerpt` plain text, at most 500 characters, secrets replaced. Absent for `address_not_permitted`. |
| `occurredAt` | |

**CommitAuthor** (in memory only): `{ name, email, commit }`. The email is used to look up a member and is not stored on revisions or events.

## Who may see what

| Data | Public share visitor | Signed-in reader | Manager |
|---|---|---|---|
| Provider, repository URL, branch, last synced commit and time, *Open in Git* address, state | yes | yes | yes |
| Folder, direction, owner, paused reason, error summary, runs, conflicts | no | yes | yes |
| Webhook address, error detail | no | no | yes |
| Webhook secret | no | no | on reveal or rotate |
| Access token | no | no | no |

The presenters in `server/presenters/gitLink.ts` implement the three columns; the route chooses one from the viewer's abilities.
