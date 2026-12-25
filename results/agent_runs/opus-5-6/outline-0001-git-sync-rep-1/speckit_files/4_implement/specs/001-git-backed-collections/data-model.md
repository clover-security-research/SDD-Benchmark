# Phase 1 Data Model: Git-Backed Collections

All ids are UUIDs. All new tables have `createdAt` and `updatedAt`. Foreign keys to `teams` and `collections` use `ON DELETE CASCADE`, so permanent deletion of a workspace or collection needs no extra code.

## GitLink — `git_links`

| Column | Type | Notes |
|---|---|---|
| `teamId` | uuid, not null | FK |
| `collectionId` | uuid, not null | FK, **unique** (one link per collection, also under concurrent setup) |
| `ownerId` | uuid, null | FK users, `SET NULL` |
| `provider` | string | `github`, `gitlab`, `gitea`, `other` |
| `repositoryUrl` | string(1024) | HTTPS, no credentials, query or fragment |
| `branch` | string(255) | Valid Git branch name |
| `folder` | string(1024) | Normalized, no leading or trailing `/`; empty means the repository root. Default `docs` |
| `direction` | string | `two_way` (default), `from_git` |
| `state` | string | `active`, `paused`, `failing` |
| `pauseReason` | string, null | `owner_ineligible`, `collection_archived` |
| `showOnShare` | boolean | Default true |
| `lastSyncedCommit` | string(40), null | |
| `lastSyncedTree` | string(40), null | Tree id of the folder |
| `lastSyncedAt` | date, null | |
| `requestedAt` | date, null | Latest trigger |
| `nextAttemptAt` | date, null | Retry time |
| `failureCount` | integer | Reset on success |
| `failureNotifiedAt` | date, null | Reset on success |
| `generation` | integer | See research R15 |

Index: `(state, lastSyncedAt)` for the hourly task. `eventNamespace` is `gitSync`. Operational columns are `@SkipChangeset`.

**Validation**: collection is not personal; `repositoryUrl` parses, is HTTPS and has a repository path; `folder` has no `.`, `..`, `.git`, empty, backslash or control-character segment; `two_way` requires `export` on the collection.

**State transitions**

```text
create ──▶ active ◀──success── failing
             │ ──failure──▶ failing
active/failing ──owner ineligible──▶ paused(owner_ineligible) ──takeover──▶ active
active/failing ──collection archived──▶ paused(collection_archived) ──restore──▶ active
any ──unlink or collection deleted──▶ row deleted
```

A collection restored while its owner is ineligible goes to `paused(owner_ineligible)`.

## GitLinkCredential — `git_link_credentials`

| Column | Type | Notes |
|---|---|---|
| `gitLinkId` | uuid | FK, unique, `CASCADE` |
| `token` | blob, null | `@Encrypted`; null after a pause for an ineligible owner |
| `webhookSecret` | blob, not null | `@Encrypted`, 32 random bytes as hex |

No events, no presenter, never included by a scope.

## GitFile — `git_files`

The file association, including its conflict state.

| Column | Type | Notes |
|---|---|---|
| `gitLinkId` | uuid | FK, `CASCADE` |
| `documentId` | uuid, null | FK, `SET NULL`. Null with a live `path` means the document is gone and the file must be removed |
| `documentUrlId` | string(10) | Reserved before the document exists, so links between new files resolve in any order |
| `path` | string(4096) | Relative to the linked folder |
| `kind` | string | `file`, or `folder` for a generated parent |
| `blobSha` | string(40), null | Null means "not synced from the current location" |
| `contentHash`, `textHash` | string(64), null | Document side, see research R10 |
| `parentFileId` | uuid, null | Parent at last sync, for detecting moves |
| `changedAt` | date, null | First unsent edit |
| `archivedBySyncAt` | date, null | Set when a Git removal archived the document |
| `conflictPath` | string, null | Path of the unresolved conflict copy |
| `conflictAt`, `conflictDismissedAt` | date, null | |

Unique: `(gitLinkId, path)` where `archivedBySyncAt` is null; `(gitLinkId, documentId)`. Index: `documentId`.

## GitAsset — `git_assets`

| Column | Type | Notes |
|---|---|---|
| `gitLinkId`, `gitFileId` | uuid | FK, `CASCADE` |
| `attachmentId` | uuid | FK, `CASCADE` |
| `repositoryPath` | string(4096) | From the repository root |
| `blobSha` | string(40) | |
| `writtenByOutline` | boolean | Only these files may be removed by Outline |

Unique: `(gitFileId, repositoryPath)`.

## GitSyncRun — `git_sync_runs`

| Column | Type | Notes |
|---|---|---|
| `gitLinkId` | uuid | FK, `CASCADE` |
| `trigger` | string | `setup`, `webhook`, `edit`, `manual`, `schedule`, `takeover` |
| `state` | string | `running`, `succeeded`, `failed`, `canceled` |
| `commit` | string(40), null | Head processed |
| `filesTotal`, `filesProcessed` | integer | Progress |
| `inboundCount`, `outboundCount`, `conflictCount`, `skippedCount` | integer | |
| `skipped` | jsonb | Up to 100 of `{ path, reason }` |
| `errorKind` | string, null | Visible to readers |
| `error` | jsonb, null | Managers only: `{ operation, repositoryPath, status, file, providerMessage }` |
| `startedAt`, `finishedAt` | date | |

Runs that find nothing to do are not stored. Runs older than 30 days are removed, always keeping the newest 20.

## Changes to existing models

| Model or type | Change |
|---|---|
| `Document` | `gitReadOnly` boolean, not null, default false |
| `SourceMetadata` | Optional `git: { commit, commitUrl, authorName, otherAuthors, revision }`, stored on revisions and documents. No email address. On a document, `revision` is the `revisionCount` it produced; the "via Git" mark on "last edited by" shows only while they are equal |
| `AuthenticationType` | `GIT = "git"` |
| `TeamPreference` / `TeamFlag` | `GitSync` / `GitSync` |
| `NotificationEventType` | `GitSyncPaused`, `GitSyncFailing`, both on by default |
| `NotificationData` | Optional `via: "git"` |
| `Event.data` on document events | Optional `git: { linkId, ownerId, commit, authorName, authorEmail }` |

`presentEvent` removes `git.authorEmail` and `git.ownerId` for non-admins, because event data is otherwise returned as stored.

## Reconciliation rules

For each file row, *Git changed* means the blob id at the head differs from `blobSha`, or an image it uses changed. *Document changed* means both hashes differ. "—" means unchanged.

| Git | Document | Result |
|---|---|---|
| — | — | Nothing |
| changed | — | Update the document |
| — | changed | Write the file when due |
| changed | changed, same rendered result | Record the new baseline only |
| changed | changed | Conflict: commit the copy, then the document takes the Git version |
| removed | — | Archive the document |
| removed | changed | Commit the copy, then archive |
| — | archived, deleted, unpublished or moved out | Remove the file |
| changed | archived | Restore the document with the Git version |
| changed | deleted, unpublished or moved out | Drop the association; the file becomes a new document |
| removed | archived, deleted, unpublished or moved out | Drop the association |
| moved | — or changed | Move the document; content rules apply separately |
| — | moved | Move the file, and rewrite files that link to it |
| moved | moved | Git's position wins; no conflict copy, as no content is lost |
| new | none | Create a document |
| none | new | Write a file when due |

For `from_git` links every row that writes to Git is skipped, and a changed document takes the Git version after a revision of it is saved.

**Matching order for a file**: valid `resource`; then the row with the same path; then a rename reported by the provider; then an identical blob id at a path that disappeared; otherwise new. For duplicate `resource` values, the row already associated wins, otherwise the first by path.

**Archiving a parent** archives its children in Outline. Before a Git removal archives a document, children that stay are moved to the replacement folder parent, or to the nearest remaining ancestor. This also protects ordinary documents nested under one that came from Git.

**Changing branch, folder or repository** clears `blobSha` on every row and keeps the hashes. A document with unsent edits is therefore still seen as changed. Rows without a file in the new location are written there for two-way links; for *From Git only* the row is removed and the document becomes ordinary.

**First link**: a file whose `resource` names an existing published document in the collection updates it, after saving a revision of the previous version.

**An empty folder**: Git cannot store one. A missing folder is an error if any file is associated and still expected, and is treated as empty otherwise.
