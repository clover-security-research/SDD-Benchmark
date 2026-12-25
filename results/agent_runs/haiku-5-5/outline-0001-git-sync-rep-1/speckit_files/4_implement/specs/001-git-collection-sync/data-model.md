# Data Model: Git-Backed Collections

**Feature**: `001-git-collection-sync` | **Date**: 2026-12-24 | **Research**: [research.md](research.md)

All tables use UUID primary keys and `createdAt`/`updatedAt` timestamps, matching the existing Sequelize models in `server/models/`. Sensitive columns use the existing `@Encrypted` decorator (`server/models/decorators/Encrypted.ts`), which stores `iv || ciphertext` in a `BLOB`.

## CollectionGitLink

One link per collection (FR-001, Assumptions).

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID | Used in the webhook path (`/api/collectionGitLinks.webhook/:id`). |
| `collectionId` | UUID, unique, FK → collections | One link per collection. Unique index. |
| `teamId` | UUID, FK → teams | Workspace scope. |
| `ownerId` | UUID, FK → users | Set at creation, replaced by Take over (FR-034, FR-037). |
| `provider` | enum `github`, `gitlab`, `gitea`, `generic` | Chosen in the form (FR-001). |
| `repositoryUrl` | string | Credentials removed for display. Stored in full (encrypted when it embeds a token, see below). |
| `repositoryUrlEncrypted` | BLOB, `@Encrypted` | The clone URL including any embedded deploy token (FR-002). |
| `serverUrl` | string | Derived from the repository URL (FR-002). |
| `token` | BLOB, `@Encrypted`, nullable | Access token, optional when the URL embeds one (FR-003). |
| `webhookSecret` | BLOB, `@Encrypted` | Generated for GitHub, GitLab and Gitea (FR-006). Shown to managers only. |
| `branch` | string | Linked branch. Pushes to other branches are ignored (FR-015). |
| `folder` | string | Normalized relative path, default `docs/` (FR-001). |
| `direction` | enum `two_way`, `from_git` | From-Git-only links are read-only in Outline (FR-033). |
| `lastSyncedCommit` | string, nullable | Branch position reached by the last successful run. |
| `lastError` | JSONB, nullable | `{ at, request: { method, url, status? }, response: { status, message } }` with credentials removed (FR-010, FR-040). |
| `pausedAt` | timestamp, nullable | Set when the owner is suspended or lost manage permission (FR-037). |
| `nextSequence` | integer | Per-link counter for ordering `GitSyncRun.sequence` (R3). |
| `deletedAt` | timestamp, nullable | Soft delete on unlink. Queued work for this link is discarded (Edge Cases). |

**Validation rules**

- `folder` must be relative, must not contain `..` segments, and must not start with `/`.
- `branch` must be a valid git ref name.
- `repositoryUrl` must be an `https://` or `http://` URL with a hostname (FR-002).
- `token` may be omitted only when `repositoryUrl` embeds credentials (FR-003).
- A token or webhook secret is never returned by the API after save, except when a manager replaces it (FR-038).

**State transitions**

```text
active ──owner suspended/removed or loses manage──▶ paused
paused ──Take over by a collection manager──▶ active
active/paused ──unlink──▶ deleted (soft delete, documents kept, FR-036)
```

## GitSyncRun

One processing of a push, a first import, or a batch of Outline changes (Key Entities).

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID | |
| `linkId` | UUID, FK → collection_git_links | |
| `kind` | enum `import`, `push`, `outbound` | First import, inbound push, or outbound batch. |
| `sequence` | integer | Ordering within the link (R3). Unique with `linkId`. |
| `status` | enum `queued`, `running`, `succeeded`, `failed`, `paused`, `discarded` | `paused` = owner invalid (FR-037). `discarded` = link unlinked (Edge Cases). |
| `deliveryId` | string, nullable | Provider delivery identifier for de-duplication (R4). Unique with `linkId` when set. |
| `beforeCommit` / `afterCommit` | string, nullable | Range for generic requests (FR-016). |
| `commits` | JSONB | `[{ id, authorName, authorEmail, committerName, outlineCreated }]` (Repository Commit). |
| `commitReached` | string, nullable | Commit the run reached (Edge Cases, force-push). |
| `filesChanged` | integer | Counted for FR-039. |
| `warnings` | JSONB | Per-file warnings, for example invalid front matter, LFS, missing image (FR-022, Edge Cases). |
| `error` | JSONB, nullable | Request and response with credentials removed (FR-010, FR-032). |
| `startedAt` / `finishedAt` | timestamp, nullable | `duration = finishedAt - startedAt` (FR-039). |

**Indexes**: `(linkId, status, sequence)` for the drain query; unique `(linkId, sequence)`; unique partial `(linkId, deliveryId)` where `deliveryId` is not null.

## DocumentGitFile

The Document Mapping entity: identity of a document across renames and moves (FR-020, SC-003).

| Field | Type | Notes |
|-------|------|-------|
| `id` | UUID | |
| `linkId` | UUID, FK → collection_git_links | |
| `documentId` | UUID, FK → documents | Unique with `linkId`. |
| `path` | string | Current repository path, relative to the repository root. |
| `lastSyncedCommit` | string, nullable | Commit at which this file was last written or read. |
| `lastSyncedBlobSha` | string, nullable | Blob at that commit, used for conflict detection (R11). |
| `pendingCommitAt` | timestamp, nullable | Earliest time the next outbound commit may run (R10). |
| `conflictPath` | string, nullable | Path of the `.outline-conflict.md` sibling, when a conflict is open (FR-031). |
| `conflictDismissedAt` | timestamp, nullable | Set when a manager dismisses the notice. |

**Indexes**: unique `(linkId, documentId)`; `(linkId, pendingCommitAt)` for the outbound drain; `(linkId, path)`.

**Relationships**: `CollectionGitLink` 1–N `DocumentGitFile`; `Document` 1–1 `DocumentGitFile` per link. Deleting a document removes its mapping after its file is removed in the next commit (Story 3, scenario 5).

## ConflictCopy (logical)

Represented by `DocumentGitFile.conflictPath` (no separate table). It points back to the document it came from (Key Entities). The copy is written as `<name>.outline-conflict.md` beside the file (FR-031).

## Changes to existing models

| Model | Change | Reason |
|-------|--------|--------|
| `Revision` | Uses the existing `sourceMetadata` field to store `{ via: "git", authorName }` for unmatched commit authors. No schema change. | FR-025, FR-026 (R9). |
| `Document` | No schema change. Attribution uses the existing actor field. | FR-025. |
| `Collection` | No schema change. The link is a separate table. | One link per collection (R14). |
| `TeamPreference` | New enum value `GitSync` (default on). No migration, stored in the existing preferences JSON. | FR-008 (R13). |

## Migrations

Created with `yarn sequelize migration:create --name=<name>` (AGENTS.md):

1. `add-collection-git-links` creates `collection_git_links` with the unique `collectionId` index.
2. `add-git-sync-runs` creates `git_sync_runs` with its indexes.
3. `add-document-git-files` creates `document_git_files` with its indexes.

Each migration is reversible. The down step drops only the table it created. No existing data is rewritten.
