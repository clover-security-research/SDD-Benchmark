# Data Model: Git-Backed Collections

**Feature**: `001-git-sync-collections` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

All new tables are PostgreSQL tables created by Sequelize migrations (`yarn sequelize migration:create`). Models are in `server/models/` and are exported from `server/models/index.ts`. Column names are camelCase, as in the rest of the schema.

## Entity overview

```text
Team 1───* GitLink *───1 Collection          (one link per collection, FR-008)
              │  └──* GitSyncRun            (history, R17 retention)
              │  └──* GitSyncFile *───1 Document   (path map, conflict notice)
              └──1 User (owner)

Revision.sourceMetadata.git  ─┐  Git Authorship Label (R10)
Document.sourceMetadata.git  ─┤
Event.data.git               ─┘
Collection.sourceControlled     (R15, read-only flag for From Git only)
```

Spec entity mapping: **Git Link** → `GitLink`. **Link Credentials** → encrypted columns on `GitLink`. **Sync Run** → `GitSyncRun`. **Git Authorship Label** → `GitAuthorship` JSON on revisions, documents and events. **Conflict Notice** → conflict columns on `GitSyncFile`.

---

## GitLink (`git_links`)

One per collection. Extends `IdModel` (not paranoid). Unlinking is a hard delete, so the encrypted credentials are actually removed (FR-033).

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK. Appears in the webhook URL |
| `teamId` | UUID | no | FK `teams`, cascade delete |
| `collectionId` | UUID | no | FK `collections`, cascade delete, **unique** |
| `ownerId` | UUID | no | FK `users`. The person who set it up or took it over (FR-032) |
| `provider` | ENUM `github`, `gitlab`, `gitea`, `other` | no | |
| `repositoryUrl` | STRING(2048) | no | Credential-free `https:` URL, no query or fragment (FR-004) |
| `repositoryKey` | STRING(2048) | no | Lower-cased `host/path` without `.git` or a trailing slash. Used for uniqueness |
| `branch` | STRING(255) | no | Validated as a Git ref name (no `..`, no leading `-`, no spaces or control characters) |
| `folder` | STRING(1024) | no | Normalized POSIX path, no leading `/`, trailing `/`, no `.`/`..` segments. Default `docs/`. `""` means the repository root |
| `direction` | ENUM `twoWay`, `fromGit` | no | Default `twoWay` |
| `status` | ENUM `active`, `paused`, `error` | no | Default `active` |
| `pausedReason` | ENUM `ownerInactive`, `collectionArchived`, `featureDisabled` | yes | Set only while `status = paused` |
| `accessToken` | BLOB `@Encrypted` | yes | Link token or deploy-token password |
| `accessTokenUsername` | BLOB `@Encrypted` | yes | Deploy-token username taken from the URL, when present |
| `webhookSecret` | BLOB `@Encrypted` | no | 32 random bytes, base64url, from `randomString`/`crypto.randomBytes` (FR-005) |
| `repositoryVisibility` | ENUM `public`, `private`, `unknown` | no | Default `unknown`. `unknown` counts as private for FR-038 |
| `showOnPublicShares` | BOOLEAN | no | Default `false`. Only matters when the repository is not public (FR-038) |
| `lastSyncedCommit` | STRING(64) | yes | Head SHA of the last fully applied inbound run, or the last outbound commit |
| `lastSyncedAt` | DATE | yes | |
| `lastError` | JSONB | yes | `RedactedRequestError` (below). Managers only |
| `consecutiveFailures` | INTEGER | no | Default 0. Reset on success. Error state and notification at 5 |
| `createdAt`, `updatedAt` | DATE | no | |

**Indexes**
- unique `(collectionId)`
- unique `(teamId, repositoryKey, branch, folder)` ("Two collections linked to the same folder")
- `(ownerId)` for pausing on owner suspension
- `(teamId)`

**Validation rules**
- `repositoryUrl`: `new URL()` parses it, `protocol === "https:"`, there is a hostname, the length is at most 2048, and username/password are moved to the encrypted columns before validation (FR-004). A separately entered token overrides the URL password.
- Provider-specific repository path parsing: GitHub `owner/repo`. GitLab `group[/subgroup…]/project`. Gitea and Other `owner/repo`. A `.git` suffix is removed.
- `folder`: rejected if, after normalization, it contains `..` or a NUL character, or starts with `/`.
- The creator must have `manageGitLink` on the collection, and the workspace and plugin must be enabled.

**State transitions**

```text
          create/update ok
   ┌──────────────────────────────┐
   ▼                              │
 active ──owner suspended/deleted──► paused(ownerInactive) ──takeOver──► active (+ catch-up run)
   │  ──collection archived───────► paused(collectionArchived) ──collection restored──► active (+ catch-up)
   │  ──workspace toggle off──────► paused(featureDisabled) ──toggle on──► active (+ catch-up)
   │
   └──5 consecutive failed runs──► error ──successful run / token updated / Sync now ok──► active
 any ──unlink or collection deleted──► (row deleted, credentials gone)
```

`paused` blocks both directions (FR-034, SC-006). `error` still accepts webhooks and retries. Only manager actions or a success clear it.

**Model methods** (business logic in the model, AGENTS.md):
- `GitLink.parseRepositoryUrl(url, token?)` → `{ repositoryUrl, repositoryKey, accessToken?, accessTokenUsername? }`
- `link.isSyncable(): boolean`: the status is active or error, the owner is active, the collection is not archived, and both feature gates are on.
- `link.pause(ctx, reason)`, `link.takeOver(ctx, { token? })`, `link.rotateSecret(ctx)`
- `link.webhookUrl` (getter): `${env.URL}/api/gitLinks.webhook?id=${id}`
- Hooks: `afterCreate`/`afterUpdate`/`afterDestroy` set `Collection.sourceControlled` in the same transaction (R15).

---

## GitSyncRun (`git_sync_runs`)

One inbound or outbound sync attempt (FR-007, FR-039, FR-042).

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `gitLinkId` | UUID | no | FK `git_links`, cascade delete |
| `teamId` | UUID | no | |
| `direction` | ENUM `inbound`, `outbound` | no | |
| `trigger` | ENUM `initial`, `webhook`, `manual`, `edit`, `takeOver`, `folderChange`, `resume` | no | |
| `status` | ENUM `queued`, `running`, `succeeded`, `partial`, `failed`, `paused`, `skipped` | no | `partial` = applied with per-file errors. `paused` = *paused: owner inactive* (acceptance scenario 6.1) |
| `fromCommit` | STRING(64) | yes | Null on the first import |
| `toCommit` | STRING(64) | yes | Head read from the provider (never taken from the payload) |
| `documentId` | UUID | yes | Outbound runs only |
| `counts` | JSONB | no | `{ added, updated, moved, archived, skipped, conflicts }`, all ≥ 0 |
| `warnings` | JSONB | no | Up to 200 `{ code, path?, message }` entries. Codes: `resourceOutsideCollection`, `resourceNotFound`, `duplicateResource`, `fileTooLarge`, `invalidFrontMatter`, `invalidMarkdown`, `imageFailed`, `imageOutsideRepository`, `massArchive`, `lfsPointer`, `truncated` |
| `errorSummary` | STRING(255) | yes | Short and code-based (for example "Authentication failed (401)"). Visible to readers |
| `errorDetail` | JSONB | yes | `RedactedRequestError`. Managers only |
| `startedAt`, `completedAt` | DATE | yes | |
| `durationMs` | INTEGER | yes | |
| `createdAt`, `updatedAt` | DATE | no | |

**Indexes**: `(gitLinkId, createdAt DESC)` for panel and retention queries.

**State transitions**: `queued → running → succeeded | partial | failed | paused | skipped`. `skipped` covers a push to another branch that was re-checked in the task, a no-op diff, or a disabled feature. A run in `failed` may be followed by a retry run. Runs are never reopened.

---

## GitSyncFile (`git_sync_files`)

Maps a file in the linked folder to a document. Stores the last synced blob for conflict, move and loop detection (R3, R4, R11). Also holds the conflict notice.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `gitLinkId` | UUID | no | FK `git_links`, cascade delete |
| `documentId` | UUID | no | FK `documents`, cascade delete |
| `path` | STRING(1024) | no | Repository-relative path, always under `GitLink.folder` |
| `blobSha` | STRING(64) | yes | Null for implicit folder documents (no `index.md`) |
| `commitSha` | STRING(64) | yes | Commit at which `blobSha` was synced |
| `kind` | ENUM `file`, `folder` | no | `folder` = an empty parent created for a folder without `index.md` |
| `conflictPath` | STRING(1024) | yes | `<name>.outline-conflict.md` path (FR-028) |
| `conflictCommitSha` | STRING(64) | yes | |
| `conflictAt` | DATE | yes | Cleared on resolve or dismiss |
| `createdAt`, `updatedAt` | DATE | no | |

**Indexes**: unique `(gitLinkId, path)`, unique `(gitLinkId, documentId)`, `(documentId)`.

**Rules**
- Matching by `resource` (R8) can only reach documents with `collectionId = link.collectionId`. A `GitSyncFile` row can never point to a document in another collection. This is checked again before every write by `GitSyncScope`.
- A conflict notice is visible to users who can `update` the document (FR-028). `gitLinks.dismissConflict` clears it. A later successful outbound commit of the same document also clears it.

---

## GitAuthorship (JSON value object)

Stored at `Revision.sourceMetadata.git`, `Document.sourceMetadata.git` (latest Git change) and `Event.data.git`. Added to `SourceMetadata` in `shared/types/attachments.ts`.

| Field | Type | Notes |
|---|---|---|
| `authorName` | string | Claimed commit author name, at most 255 characters, control characters removed |
| `authorEmail` | string | Claimed email. Shown to readers of the collection, never on public shares |
| `commitSha` | string | |
| `verified` | boolean | True only under the R10 rule |
| `gitLinkId` | string | |

## Changes to existing models

| Model / table | Change | Reason |
|---|---|---|
| `revisions.userId` | becomes nullable (migration `ALTER COLUMN DROP NOT NULL`). Model type `string \| null`, `user: User \| null` | Unverified Git changes (FR-024, R10) |
| `documents.lastModifiedById` | becomes nullable. Model `updatedBy: User \| null` | Same |
| `collections.sourceControlled` | new BOOLEAN NOT NULL DEFAULT false | From Git only read-only policy (FR-030, R15) |
| `SourceMetadata` type | adds `git?: GitAuthorship` | Label |
| `AuthenticationType` | adds `GitSync = "gitSync"` | Marks sync writes, loop prevention (FR-031) |
| `TeamPreference` | adds `GitSync = "gitSync"` (boolean) with a default in `TeamPreferenceDefaults` | Workspace toggle (FR-001) |
| `NotificationEventType` | adds `GitSyncAttention = "gitSync.attention"` | Manager notifications (FR-034, failures) |
| `Event` union (`server/types.ts`) | adds `GitSyncEvent` with names `gitSync.created`, `gitSync.updated`, `gitSync.deleted`, `gitSync.takeOver`, `gitSync.paused`, `gitSync.run` | FR-042 |

`gitSync.run` event `data`: `{ gitLinkId, runId, direction, fromCommit, toCommit, counts, durationMs, status }`. Events for link changes never include secrets, tokens or URL credentials. `gitSync.updated` `data` lists the changed field *names* only (`branch`, `folder`, `direction`, `token`, `webhookSecret`, `showOnPublicShares`).

## RedactedRequestError (JSON value object)

| Field | Type | Notes |
|---|---|---|
| `method` | string | |
| `url` | string | Credential-free, sensitive query parameters filtered |
| `status` | number \| null | Null for network errors |
| `excerpt` | string | Redacted, at most 2 KB (FR-040). Empty for blocked addresses (FR-011) |
| `code` | string | `blockedAddress`, `timeout`, `network`, `http`, `redirect`, `tooLarge`, `invalidResponse` |
| `at` | ISO date | |
