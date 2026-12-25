# Data Model: Git-Backed Collections

**Feature**: `001-git-collection-sync` | **Date**: 2026-12-24 | **Research**: [research.md](./research.md)

Four new PostgreSQL tables and additions to existing shared types. Each new model lives in `server/models/` and follows the conventions of `ParanoidModel` and `@Encrypted`. Table names are snake_case; model names are camelCase, as elsewhere in the repository.

## Entities

### GitLink (`git_links`, model `GitLink`)

One link per collection (FR-004) and one folder per link (FR-004, Assumption 2). Soft-deleted on unlink (FR-039) so that audit history remains.

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `teamId` | UUID FK teams | Required; used for team-scoped lookups. |
| `collectionId` | UUID FK collections | Unique among non-deleted rows (partial unique index). |
| `provider` | STRING, enum | `github`, `gitlab`, `gitea`, `other`. |
| `repositoryUrl` | STRING | Sanitized: never contains userinfo (FR-005). |
| `repositoryHost` | STRING | Host pinned for SSRF rules (research R3). |
| `branch` | STRING | Branch name; no automatic detection (Assumption). |
| `folder` | STRING | Default `docs/`. Normalized, relative, no `..`. |
| `direction` | STRING, enum | `two_way` or `from_git`. |
| `accessToken` | BLOB, `@Encrypted` | Optional. Also source of URL credentials when present. Never returned. |
| `webhookSecret` | BLOB, `@Encrypted` | HMAC or token secret for provider-signed requests. Returned to managers only. |
| `webhookToken` | STRING, unique | Random 128-bit path segment identifying the link (research R4). |
| `lastSyncedCommit` | STRING(40) nullable | Null until the first import completes. |
| `lastSyncedAt` | DATE nullable | |
| `lastError` | JSONB nullable | `{ message, request?: { method, url }, response?: { status, body } }`, all redacted (FR-033). |
| `ownerId` | UUID FK users | Link owner (FR-040). Changed by *Take over*. |
| `createdById` | UUID FK users | |
| `createdAt`, `updatedAt`, `deletedAt` | DATE | Paranoid. |

**Validation rules**
- `repositoryUrl` must parse as an absolute URL. Only `https:` unless `GIT_SYNC_ALLOW_INSECURE_HTTP` is set (R3).
- `branch` must be a valid Git ref name (no spaces, no `..`, no leading `-`).
- `folder` must be relative and must not contain `..` segments. Stored with a trailing slash.
- `direction` and `provider` must be among their enum values.
- `accessToken` may be `null` only when the URL carries no credentials and the provider is `other`; push for two-way links requires a token or URL credentials.

**State transitions**
- `unlinked`: the paranoid `deletedAt` is set. All queued runs and pending outbound jobs for the link become no-ops (FR-039).
- `ownerInactive`: derived, not stored. True when `owner.suspendedAt` is set or the owner is not in the team (FR-041). Shown in the panel.

**Indexes**
- Partial unique index on `collectionId` where `deletedAt IS NULL`.
- Unique index on `webhookToken`.

### GitSyncRun (`git_sync_runs`, model `GitSyncRun`)

One processed push, unsynced-change batch, first import or outbound commit (spec Key Entities: Sync Run).

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `linkId` | UUID FK git_links | |
| `kind` | STRING, enum | `inbound`, `outbound`, `import`. |
| `trigger` | STRING, enum | `push`, `generic`, `manual`, `document`, `first_import`. |
| `sequence` | BIGINT | Monotonic per link; assigned under a row lock on the link (research R5). |
| `status` | STRING, enum | `queued`, `running`, `succeeded`, `failed`, `skipped`, `canceled`. |
| `beforeCommit` | STRING(40) nullable | |
| `afterCommit` | STRING(40) nullable | |
| `filesChanged` | JSONB | `[{ path, action: "added"|"modified"|"removed"|"conflict"|"skipped", documentId?, reason? }]`. |
| `error` | JSONB nullable | Same shape as `GitLink.lastError`, redacted. |
| `startedAt`, `finishedAt` | DATE nullable | |
| `durationMs` | INTEGER nullable | |
| `createdAt`, `updatedAt` | DATE | |

**Validation rules**: `status` transitions only `queued → running → (succeeded | failed | skipped | canceled)`. `queued` runs can move directly to `canceled` on unlink.

**Retention**: Old succeeded runs are pruned by a cron-style task in the same style as `CleanupOldImportsTask`. Failed runs are kept longer. The exact retention is a tuning value, not a schema decision.

**Indexes**: `(linkId, sequence)` unique; `(linkId, status)` for the drain query.

### GitDocumentMapping (`git_document_mappings`, model `GitDocumentMapping`)

The relation between a document in the collection and a file in the repository (spec Key Entities: Document Mapping). Used for identity across renames and moves (FR-018, SC-004).

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `linkId` | UUID FK git_links | |
| `documentId` | UUID FK documents | |
| `path` | STRING | Repository path of the file, relative to the repository root. |
| `lastSyncedBlobOid` | STRING(40) nullable | Blob at the last synced commit; used for change and conflict detection. |
| `syncedAt` | DATE | |
| `createdAt`, `updatedAt` | DATE | |

**Validation rules**: `path` is unique per link among rows that still exist. A document is mapped at most once per link. A document may be mapped by at most one link, because a collection has at most one link (FR-004).

**Indexes**: Unique `(linkId, documentId)`; unique `(linkId, path)`.

**Identity rule**: A file with a `resource` URL matches a mapping or document by the trailing identifier in that URL (document `urlId` or `id`), restricted to documents in the linked collection (FR-018, FR-019). Matching uses the canonical UUID after lookup (AGENTS rule on slugs).

### GitConflictCopy (`git_conflict_copies`, model `GitConflictCopy`)

The Outline version of a document committed beside a changed Git file (spec Key Entities: Conflict Copy).

| Field | Type | Notes |
|---|---|---|
| `id` | UUID PK | |
| `linkId` | UUID FK git_links | |
| `documentId` | UUID FK documents | The document that shows the notice. |
| `conflictPath` | STRING | Repository path of `<name>.outline-conflict.md`. |
| `createdAt`, `resolvedAt` | DATE | `resolvedAt` set when the conflict file is removed from the repository (FR-030). |

**Indexes**: `(documentId)` where `resolvedAt IS NULL`; `(linkId, conflictPath)` unique among unresolved rows.

## Changes to existing types and models

- **`shared/types/team.ts`**: `TeamPreference.GitSync = "gitSync"`, with a default of `true` in `TeamPreferenceDefaults` (research R13).
- **`shared/types/attachments.ts`** (`SourceMetadata`): add optional `git?: { via: "git"; authorName: string }` for the "via Git" revision label (research R11). Existing values are unchanged, so no data migration is needed.
- **`server/types.ts`**: add `GitSyncEvent` with names `gitSync.created`, `gitSync.updated`, `gitSync.deleted` and `gitSync.run`. Add it to the `Event` union (research R15).
- **`server/models/Document.ts`**: no column changes. Documents are linked through `GitDocumentMapping`. A computed `hasGitConflict` is read from `GitConflictCopy`.

## Migration plan

One migration created with `yarn db:create-migration --name=add-git-links`, which creates the four tables and their indexes. It runs in a transaction. Down migration drops the tables in reverse order. No backfill: existing workspaces have no links, and the preference default covers the setting.

Partial unique indexes and any index creation on populated tables use `CREATE INDEX CONCURRENTLY` only if the tables are not empty at migration time. New tables are empty, so a plain transaction is sufficient.

## Relationships

```
Collection 1 ── 0..1 GitLink (non-deleted)
GitLink 1 ── * GitSyncRun
GitLink 1 ── * GitDocumentMapping ── 1 Document
GitLink 1 ── * GitConflictCopy ── 1 Document
GitLink * ── 1 User (owner)
```

## Presenter shapes (outline)

- Reader: `{ id, provider, repositoryUrl, branch, folder, direction, lastSyncedCommit, lastSyncedAt, lastError, webhookUrl, owner: { name, active } }`.
- Manager: reader fields plus `{ hasAccessToken: boolean, webhookSecret }`.
- Public share badge: `{ repositoryUrl, branch, lastSyncedCommit, lastSyncedAt, openInGitUrl }`.

No presenter returns `accessToken`, a credential-bearing URL, or a token in any error string.
