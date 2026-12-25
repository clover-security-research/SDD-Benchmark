# Phase 1 Data Model: Git-Backed Collections

Entities come from the spec's Key Entities. Table and column names follow the repository's conventions (camelCase attributes, snake_case table names, UUID primary keys, `deletedAt` for soft delete where the model is paranoid). Model classes live in `server/models/`.

## GitLink (`git_links`, paranoid)

One link between one collection and one folder on one branch of one repository. Enforced at most one active link per collection (FR-006).

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | Primary key (`IdModel`). |
| `teamId` | UUID FK teams | Workspace; denormalized for policies and cache keys. |
| `collectionId` | UUID FK collections | Unique among active rows (partial unique index). |
| `ownerId` | UUID FK users | The person who set up the link (FR-043). Changed by takeover. |
| `createdById` | UUID FK users | Who created the link. |
| `provider` | enum string | `github`, `gitlab`, `gitea`, `other` (FR-002). |
| `repositoryUrl` | string | HTTPS URL without credentials (FR-005). |
| `branch` | string | Linked branch. |
| `folder` | string | Repository folder, default `docs`; normalized, no leading or trailing slash. |
| `direction` | enum string | `two_way` (default) or `git_only` (FR-007). |
| `accessToken` | encrypted blob | `@Encrypted`. Null when the URL carries none and none was entered (FR-004). |
| `webhookSecret` | encrypted blob | `@Encrypted`. Used for GitHub, GitLab and Gitea (FR-010). |
| `webhookKey` | string(43) | Unguessable path segment, unique (32 random bytes, base64url). |
| `lastSyncedCommit` | string(64) | Head commit of the last successful inbound or outbound sync. |
| `lastSyncedAt` | timestamp | Time of `lastSyncedCommit`. |
| `lastError` | JSONB | Sanitized summary: `{ message, status?, request?, response?, at }`. Cleared on success. |
| `firstImportCompletedAt` | timestamp | Set when the first import run succeeds. |
| `createdAt`, `updatedAt`, `deletedAt` | timestamps | Standard. |

**Indexes**:
- Partial unique on `collectionId` where `deletedAt is null`.
- Unique on `webhookKey`.
- Index on `teamId`.

**Validation rules**:
- URL must be `https://`, have a host, and contain no credentials after redaction (FR-003, FR-005). A URL containing `user:token@` sets `accessToken` when no separate token is given.
- `branch` must be non-empty and at most 255 characters.
- `folder` must be a relative path without `..` segments.
- `provider` and `direction` must be known enum values.

**Derived (not stored)**:
- `isPaused`: `ownerId` refers to a user who is suspended, deleted, or no longer an active member of the team (FR-044).
- `hasAccessToken`, `hasWebhookSecret`: booleans for presenters; the values are never returned.
- `openInGitUrl`: from `shared/utils/gitRepositoryUrl.ts` for the provider, branch and folder.

**State transitions**:

```text
(none) --create--> active ---owner suspended/removed--> paused
paused --takeover by manager--> active
active|paused --update (branch/folder/direction/token)--> active (new settings for later runs)
active|paused --unlink (soft delete)--> deleted (documents kept, pending outbound dropped, FR-011)
```

## GitSyncedDocument (`git_synced_documents`)

The identity of a document in the repository. Used to keep identity across renames and moves (Key Entities: Synced Document).

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | Primary key. |
| `linkId` | UUID FK git_links | Cascade on hard delete. |
| `documentId` | UUID FK documents | Unique per link among active rows. |
| `path` | string | Repository path of the file, relative to the repository root. |
| `lastBlobSha` | string(40/64) | Blob SHA the stored content corresponds to, from inbound or outbound. Used for change detection and conflicts. |
| `contentHash` | string(64) | SHA-256 of the last OKF body written or read. Echo prevention (research §6). |
| `lastCommittedAt` | timestamp | Last outbound commit for this document; drives the 60 s debounce. |
| `lastChangeSource` | enum string | `outline` or `git`. |
| `lastGitAuthorName` | string, nullable | Set when the last change came from Git and was not matched to a member (FR-035). |
| `conflictPath` | string, nullable | Path of the `<name>.outline-conflict.md` copy, set while a notice is open. |
| `conflictAt` | timestamp, nullable | When the conflict notice was created. |
| `conflictDismissedAt` | timestamp, nullable | Set when a manager dismisses the notice (Story 6.2). |
| `createdAt`, `updatedAt` | timestamps | Standard. |

**Indexes**:
- Unique on (`linkId`, `documentId`).
- Partial unique on (`linkId`, `path`) where the row is active (`deletedAt is null`) — prevents two documents at one path.
- Index on `documentId`.

**Uniqueness of identity** (FR-027, Edge Cases): one row per (link, document). A second file with the same URN is treated as new and produces a warning in the run.

## GitSyncRun (`git_sync_runs`)

One inbound or outbound sync (Key Entities: Sync Run). Also serves as the inbound queue: `queued` and `paused` rows are processed in order.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | Primary key. |
| `linkId` | UUID FK git_links | Indexed with `status` and `createdAt`. |
| `direction` | enum string | `inbound` or `outbound`. |
| `trigger` | enum string | `provider_push`, `generic_hook`, `first_import`, `takeover_resume`, `manual_test`, `document_change`. |
| `status` | enum string | `queued`, `running`, `succeeded`, `failed`, `ignored`, `paused`, `waiting`, `disabled`. |
| `providerDeliveryId` | string, nullable | Provider delivery ID for correlation, if present. |
| `beforeCommit` | string, nullable | From the request, informational only. |
| `targetCommit` | string, nullable | The commit the run syncs to. Set when resolved. |
| `documentId` | UUID, nullable | Set for outbound runs. |
| `filesChanged` | integer | Count of files applied or committed. |
| `skipped` | JSONB array | `{ path, reason }` (LFS pointer, submodule, non-Markdown, conflict copy, over limit). |
| `warnings` | JSONB array | `{ path?, message }`. |
| `error` | JSONB, nullable | Sanitized: `{ message, status?, request?, response? }` (FR-016). |
| `progress` | JSONB, nullable | `{ processed, total, cursor }` for first import and large folders (Edge Cases). |
| `startedAt`, `finishedAt` | timestamps, nullable | `duration` is derived. |
| `createdAt` | timestamp | Receipt time; defines the processing order (FR-022). |

**Indexes**: (`linkId`, `status`, `createdAt`), (`linkId`, `createdAt`), and (`createdAt`) for the 90-day cleanup.

**State transitions**:

```text
queued --task picks up--> running --ok--> succeeded
running --provider 429/403 rate-limit--> waiting --backoff--> queued
running --error--> failed
queued --owner inactive--> paused --takeover--> queued
queued --branch mismatch at receipt--> ignored (terminal)
queued --workspace sync off--> disabled (terminal; receipt rejected instead when off)
```

## Changes to existing entities

| Entity | Change | Reason |
|---|---|---|
| `TeamPreference` (`shared/types/team.ts`) | Add `GitSync = "gitSync"`, default `true` in `TeamPreferenceDefaults`. | Workspace switch (FR-047). |
| `Revision.sourceMetadata` (`SourceMetadata`) | Add optional `via?: "git"`, `gitAuthorName?: string`, `gitCommit?: string`. | "via Git" label and commit link in history (FR-035, FR-048). |
| `Document` (presenter only) | Presented fields: `gitSync` conflict notice (`conflictPath`, `conflictAt`) and `lastEditedVia` (`{ type: "git", authorName }` when `lastChangeSource = git` and unmatched). | Conflict notice (FR-041); "last edited by" label (FR-035). No column change. |
| `Collection` (presenter only) | Presented field `gitSync` (public-safe badge summary), `gitLink` (manager view, only for signed-in readers). | Badge (FR-013, FR-014); sync panel (FR-015). |
| `Event` names (`server/types.ts`) | Add `collections.git_link_create`, `collections.git_link_update`, `collections.git_link_delete`, `collections.git_link_takeover`, `git_sync.run`. | Activity (FR-048). |

## Relationships

```text
Collection 1 ── 0..1 GitLink (active) ── * GitSyncRun
GitLink 1 ── * GitSyncedDocument ── 1 Document
GitLink * ── 1 User (owner)
GitSyncRun * ── 0..1 Document (outbound runs)
Document 1 ── 0..1 GitSyncedDocument (active link only)
```

## Retention

- `GitSyncRun` rows older than 90 days are deleted by `CleanupOldGitSyncRunsTask` (a daily `CronTask`).
- Soft-deleted `GitLink` rows keep their `GitSyncedDocument` rows, which are hard-deleted with the link by the cleanup task so a re-link starts from a clean identity mapping.
