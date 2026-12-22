# Data Model: Git-Backed Collections

**Feature**: `001-git-backed-collections` | **Date**: 2026-12-12 | **Research**: [research.md](./research.md)

Three new tables, one new team preference and one new key in revision source metadata. All models live in `server/models/` and are created by a single migration generated with `yarn sequelize migration:create --name=add-git-sync`.

## GitLink (`git_links`)

Connects one collection to one folder on one branch of one repository. Spec entities: *Git link* and *Link credentials* (credentials are encrypted columns on the same row so unlinking deletes them atomically).

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK. Appears in the webhook URL. |
| `teamId` | UUID → `teams.id` | no | ON DELETE CASCADE. |
| `collectionId` | UUID → `collections.id` | no | **Unique** (FR-007). ON DELETE CASCADE. |
| `ownerId` | UUID → `users.id` | yes | The person syncing runs act as (FR-037). ON DELETE SET NULL, which pauses the link. |
| `createdById` | UUID → `users.id` | no | Audit only. |
| `provider` | ENUM `github`, `gitlab`, `gitea`, `other` | no | Decides webhook verification (FR-017). |
| `repositoryUrl` | STRING(2048) | no | HTTPS, credential-free, no query or fragment (FR-005). |
| `branch` | STRING(255) | no | Valid Git ref name, no `..`, no leading `-`. |
| `folder` | STRING(1024) | no | Default `docs/`. Normalized to POSIX, no leading `/`, trailing `/`, no `..` segments. `""` means repository root. |
| `direction` | ENUM `two_way`, `from_git` | no | Default `two_way`. |
| `includeEditorEmails` | BOOLEAN | no | Default `false` (FR-034). |
| `token` | BLOB, `@Encrypted` | no | Access token (FR-006). Never presented. |
| `tokenOrigin` | STRING(255) | no | `scheme://host[:port]` the token was entered for. Must equal the origin of `repositoryUrl` (FR-010). |
| `webhookSecret` | BLOB, `@Encrypted` | no | 32 random bytes, hex. Presented once on create and rotate. |
| `lastSyncedSha` | STRING(64) | yes | Inbound cursor. Only moved forward after a fully successful run. |
| `lastSyncedAt` | DATE | yes | |
| `pausedAt` | DATE | yes | Set while the owner is ineligible. |
| `pausedReason` | ENUM `owner_suspended`, `owner_removed`, `owner_lost_access` | yes | |
| `lastError` | JSONB | yes | `{ operation, status, code, at, runId }`. `code` is one of the fixed summaries in research R4. Never contains response bodies, tokens or URLs with credentials. |
| `createdAt`, `updatedAt` | DATE | no | Not paranoid: unlink hard-deletes (FR-039). |

**Indexes**: unique `(collectionId)`; `(teamId)`; `(ownerId)` for owner re-evaluation.

**Validation rules**

- `repositoryUrl`: `new URL()` parses, protocol `https:`, has hostname, at least two path segments (`owner/repo`; GitLab allows nested groups), no `username`/`password` after stripping, no `search`/`hash`. Max 2048.
- On create, a token is required either in `token` or embedded in the URL (FR-005).
- On update, if the new URL's origin differs from `tokenOrigin`, a new token is required in the same request; otherwise the request fails with a validation error and nothing is saved (FR-010).
- `collection` must be active, not personal, and in the same team.
- `team.getPreference(TeamPreference.GitSync)` must be on.

**Derived values (not stored)**

- `webhookUrl` = `${team.url}/api/gitSync.webhook?id=${id}` (FR-016).
- `openUrl` = provider web URL for `branch` + `folder` (e.g. `/tree/<branch>/<folder>` on GitHub and Gitea, `/-/tree/<branch>/<folder>` on GitLab).
- `commitUrl` = provider web URL for `lastSyncedSha`.
- `isPaused` = `pausedAt !== null || ownerId === null`.

**State transitions**

```text
           create (owner = creator)
                 │
                 ▼
   ┌────────► Active ───── owner suspended / removed / loses Manage ────► Paused
   │             │                                                          │
   │             │ workspace toggle off, collection archived                │ take over (owner = caller)
   │             ▼                                                          │
   │         Dormant (runs and webhooks ignored, link kept)                 │
   │             │ toggle on, collection restored                           │
   └─────────────┴──────────────────────────────────────────────────────────┘
   Any state ── unlink or collection deleted ──► (row deleted, credentials gone)
```

## GitSyncRun (`git_sync_runs`)

One inbound or outbound attempt. Spec entity: *Sync run*.

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK. |
| `linkId` | UUID → `git_links.id` | no | ON DELETE CASCADE. |
| `teamId` | UUID | no | |
| `direction` | ENUM `inbound`, `outbound` | no | |
| `trigger` | ENUM `initial`, `webhook`, `take_over`, `edit` | no | `initial` is the first import (spec clarification 4). |
| `beforeSha` | STRING(64) | yes | Cursor at start (inbound) or base blob/commit (outbound). |
| `commitSha` | STRING(64) | yes | `after` (inbound) or created commit (outbound). |
| `documentId` | UUID | yes | Outbound only. |
| `status` | ENUM `queued`, `running`, `succeeded`, `failed`, `skipped` | no | |
| `skipReason` | STRING | yes | `already_synced`, `paused`, `disabled`, `from_git_only`, `own_commit`. |
| `filesChanged` | INTEGER | no | Default 0. |
| `fileErrors` | JSONB | no | Array, default `[]`, capped at 50 entries: `{ path, reason }`, `reason` from a fixed set (`invalid_front_matter`, `invalid_utf8`, `duplicate_resource`, `foreign_resource`, `too_large`, `unsupported_image`, `image_outside_folder`, `image_fetch_failed`). Replaced, not mutated, on update. |
| `error` | JSONB | yes | Same shape as `GitLink.lastError`. |
| `startedAt`, `finishedAt` | DATE | yes | `durationMs` is derived. |
| `createdAt`, `updatedAt` | DATE | no | |

**Indexes**: `(linkId, createdAt DESC)` for the panel. **Retention**: `CleanupGitSyncRunsTask` (daily cron) keeps the newest 100 runs per link and removes runs older than 30 days.

**State transitions**: `queued → running → succeeded | failed | skipped`. A retried Bull attempt reuses the same run row (`running` again).

## GitSyncedFile (`git_synced_files`)

Maps a document to its file. Spec entity: *Synced file mapping*.

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK. |
| `linkId` | UUID → `git_links.id` | no | ON DELETE CASCADE. |
| `documentId` | UUID → `documents.id` | no | ON DELETE CASCADE. |
| `teamId` | UUID | no | |
| `path` | STRING(1024) | no | Relative to `GitLink.folder`, POSIX. |
| `blobSha` | STRING(64) | yes | Git blob SHA of the file as last read or written. Used for own-commit detection (FR-036) and conflicts (FR-035). |
| `lastSyncedAt` | DATE | no | |
| `conflictPath` | STRING(1024) | yes | Path of the latest `.outline-conflict.md` copy. |
| `conflictAt` | DATE | yes | Shown as a notice to people who can edit the document. |
| `createdAt`, `updatedAt` | DATE | no | |

**Indexes**: unique `(linkId, path)`; unique `(linkId, documentId)`.

**Validation**: `path` must not contain `..` segments or start with `/`, and must end in `.md` or `.markdown`. A document can only be mapped if `document.collectionId === link.collectionId`.

## Revision source metadata (existing `revisions.sourceMetadata`, JSONB)

Spec entity: *Git authorship label*. `SourceMetadata` in `shared/types/attachments.ts` gains:

```ts
git?: {
  /** The link that applied the change. */
  linkId: string;
  /** The commit the content was read from. */
  sha: string;
  /** Commit author name, unverified. */
  authorName: string;
  /** Commit author email, unverified. */
  authorEmail: string;
};
```

`Revision.userId` stays the link owner. The revision presenter returns `sourceMetadata.git` so the history UI can show "via Git · <authorName> <authorEmail> (unverified)". Commit author name and email are truncated to 255 characters and treated as plain text.

## Team preference

`TeamPreference.GitSync = "gitSync"`, boolean, default `true` in `TeamPreferenceDefaults` (FR-001).

## Relationships

```text
Team 1───* GitLink *───1 Collection (unique)
User 1───* GitLink (ownerId, createdById)
GitLink 1───* GitSyncRun
GitLink 1───* GitSyncedFile *───1 Document
Revision.sourceMetadata.git ──► GitLink (by id, soft reference)
```

## Events (existing `events` table)

| Name | When | `data` |
|---|---|---|
| `gitLinks.create` | Link saved | `{ provider, repositoryUrl, branch, folder, direction }` |
| `gitLinks.update` | Settings changed | `{ changes: string[] }` (field names only; `token` and `webhookSecret` appear only as names) |
| `gitLinks.take_over` | Owner changed | `{ previousOwnerId }` |
| `gitLinks.delete` | Unlinked or collection deleted | `{ repositoryUrl }` |
| `gitLinks.sync` | Run finished | `{ runId, direction, commitSha, filesChanged, durationMs, status }` |

All carry `collectionId` and `modelId = link.id`. Document changes from Git emit the usual document events with `actorId = ownerId` and `data.source = "git"` (FR-041).
