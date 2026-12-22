# Data Model: Git-Backed Collections

**Feature**: `001-git-backed-collections` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

All new tables use UUID primary keys (`IdModel`), `createdAt` and `updatedAt`,
and a `teamId` FK for tenancy. One migration creates them:
`server/migrations/<timestamp>-create-git-sync.js`, generated with
`yarn sequelize migration:create --name=create-git-sync`. Shared enums live in
`shared/types/gitSync.ts`.

## Enums (`shared/types/gitSync.ts`)

| Enum | Values |
|---|---|
| `GitProvider` | `github`, `gitlab`, `gitea`, `generic` (*Other Git server*) |
| `GitSyncDirection` | `two_way` (default), `from_git` |
| `GitLinkStatus` | `active`, `syncing`, `paused`, `failed` |
| `GitLinkPausedReason` | `owner_access`, `token_invalid` |
| `GitSyncRunDirection` | `inbound`, `outbound` |
| `GitSyncRunTrigger` | `webhook`, `initial_import`, `outline_edit`, `manual` |
| `GitSyncRunStatus` | `queued`, `running`, `succeeded`, `partial`, `failed`, `superseded`, `cancelled` |

---

## GitLink (`git_links`, `server/models/GitLink.ts`)

The connection between one collection and one folder on one branch. It also
holds the spec's **Git Link Secret** entity as encrypted columns.

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK. Appears in the webhook URL. |
| `teamId` | UUID FK → teams | no | `ON DELETE CASCADE` |
| `collectionId` | UUID FK → collections | no | **unique**, `ON DELETE CASCADE` (one link per collection) |
| `ownerId` | UUID FK → users | no | The user the sync acts as. `ON DELETE` restrict (owner removal pauses the link, see transitions). |
| `createdById` | UUID FK → users | no | Audit only |
| `provider` | ENUM `GitProvider` | no | |
| `repositoryUrl` | STRING(2048) | no | HTTPS URL **without credentials** (validator `IsCredentialFreeHttpsUrl`) |
| `branch` | STRING(255) | no | Validated as a Git ref name (no `..`, `~^:?*[\`, spaces or leading `-`) |
| `folder` | STRING(1024) | no | Default `docs/`. Normalized POSIX, no leading `/`, trailing `/`, no `..`. `""` means the repository root. |
| `direction` | ENUM `GitSyncDirection` | no | Default `two_way` |
| `status` | ENUM `GitLinkStatus` | no | Default `active` |
| `pausedReason` | ENUM `GitLinkPausedReason` | yes | Set only when `status = paused` |
| `lastSyncedCommit` | STRING(64) | yes | Inbound cursor. Advances only on a fully handled run (FR-026). |
| `lastSyncedAt` | DATE | yes | |
| `lastError` | JSONB `GitSyncErrorDetails` | yes | Redacted (see below). Cleared on success. |
| `lastErrorAt` | DATE | yes | |
| `accessToken` | BLOB `@Encrypted` | yes | Never presented, logged or evented. `basic:<user>:<token>` form for URL Basic credentials. |
| `webhookSecret` | BLOB `@Encrypted` | no | 32 random bytes, hex. Shown once on create and rotate. |
| `createdAt` / `updatedAt` | DATE | no | |

**Indexes**: unique(`collectionId`); (`teamId`); (`ownerId`).

**Associations**: `belongsTo` Team, Collection, User (`owner`), User (`createdBy`);
`hasMany` GitSyncRun and GitSyncedDocument (cascade).

**Hooks**:
- `afterCreate`, `afterUpdate(direction)` and `afterDestroy` set or clear
  `collections.gitSyncDirection` in the same transaction.
- `beforeSave` normalizes `folder` and asserts that `repositoryUrl` has no
  userinfo.

**Validation rules**:
- FR-004: `provider`, `repositoryUrl` (https only), `branch` and `folder` are required; `direction` defaults to `two_way`.
- FR-005: URL userinfo is stripped in `GitUrlHelper` before the model is built. The model rejects any URL that still contains userinfo.
- FR-007: a change to `provider`, or to the URL host or path, requires a new `accessToken` in the same save (enforced in the route, see contracts).

**State transitions** (`status`):

```text
             create
               │
               ▼
 ┌────────► active ◄──────────── run finished ok/partial ─────┐
 │             │                                               │
 │   run starts│                                               │
 │             ▼                                               │
 │          syncing ── run failed after retries ──► failed ────┤ next successful run
 │             │                                               │
 │   owner check fails (any time: run start, outbound,          │
 │   GitSyncOwnerProcessor) or token rejected (401/403 on read) │
 │             ▼                                               │
 └── take over / token replaced ── paused ◄────────────────────┘
                                     │
                         unlink (delete row, from any state)
```

- `paused` is entered only for `owner_access` (FR-039) or `token_invalid`
  (the token is rejected on **read**; a write-only loss is recorded as an
  outbound `failed` run and the status stays `active`).
- Leaving `paused` requires `takeOver` (owner_access) or `update` with a new
  `accessToken` (token_invalid).
- Workspace disablement does **not** change `status`. It is checked live by
  `GitSyncHelper.isEnabled`.

**GitSyncErrorDetails** (JSONB shape, already redacted):

```ts
interface GitSyncErrorDetails {
  provider: GitProvider;
  method: string;            // "GET"
  url: string;               // credential-free, query string tokens removed
  status: number | null;     // HTTP status, null for network/DNS/blocked
  excerpt: string;           // ≤500 chars, secrets redacted
  message: string;           // user-facing summary, e.g. "Address not allowed"
}
```

---

## GitSyncRun (`git_sync_runs`, `server/models/GitSyncRun.ts`)

One inbound or outbound sync attempt. It is also the per-link queue of record.

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `teamId` | UUID FK | no | |
| `gitLinkId` | UUID FK → git_links | no | `ON DELETE CASCADE` (unlink drops queued runs) |
| `direction` | ENUM `GitSyncRunDirection` | no | |
| `trigger` | ENUM `GitSyncRunTrigger` | no | |
| `status` | ENUM `GitSyncRunStatus` | no | Default `queued` |
| `actorId` | UUID FK → users | yes | Outline editor (outbound) or the manager (manual or initial) |
| `documentId` | UUID FK → documents | yes | Outbound runs only. `ON DELETE SET NULL`. |
| `baseCommit` | STRING(64) | yes | Inbound: the `lastSyncedCommit` at start. Null for a full comparison. |
| `headCommit` | STRING(64) | yes | Inbound: the provider-reported head. Outbound: the created commit. |
| `headCommitHint` | STRING(64) | yes | From the webhook body. Informational only, never used for content. |
| `fullComparison` | BOOLEAN | no | Default false. True on the first import or a non-ancestor base. |
| `pendingPaths` | JSONB `string[]` | yes | Remaining work across batches |
| `totalCount` | INTEGER | no | Default 0 |
| `processedCount` | INTEGER | no | Default 0 (progress in the panel) |
| `changedCount` | INTEGER | no | Created, updated, moved or archived documents, or committed files |
| `skippedCount` | INTEGER | no | |
| `warnings` | JSONB `GitSyncFileMessage[]` | no | Default `[]`, capped at 200 entries |
| `errors` | JSONB `GitSyncFileMessage[]` | no | Default `[]`, capped at 200 entries. Per-file failures. |
| `error` | JSONB `GitSyncErrorDetails` | yes | Run-level failure (redacted) |
| `startedAt` / `finishedAt` | DATE | yes | Duration = difference |
| `createdAt` / `updatedAt` | DATE | no | Queue order = `createdAt` |

`GitSyncFileMessage = { path: string; code: string; message: string }`. Codes
include `unsupported_type`, `too_large`, `lfs_pointer`, `symlink`,
`submodule`, `outside_folder`, `invalid_frontmatter`, `parse_error`,
`resource_out_of_scope`, `image_out_of_repo` and `image_failed`.

**Indexes**: (`gitLinkId`, `status`, `createdAt`) for queue reads;
(`gitLinkId`, `createdAt DESC`) for the panel; (`createdAt`) for retention
cleanup.

**State transitions**:

```text
queued ──► running ──► succeeded | partial | failed
  │           │
  │           └─(batch done, pendingPaths non-empty)─► running (next batch)
  ├──► superseded   (a later queued webhook run is coalesced into an earlier one)
  └──► cancelled    (link paused, workspace disabled, or collection archived at pick-up)
```

Retention: `CleanupGitSyncRunsTask` (cron, daily) deletes runs older than 90
days, always keeping the latest 50 per link.

---

## GitSyncedDocument (`git_synced_documents`, `server/models/GitSyncedDocument.ts`)

The spec's **Synced Document Mapping** and **Conflict Notice**.

| Field | Type | Null | Notes |
|---|---|---|---|
| `id` | UUID | no | PK |
| `teamId` | UUID FK | no | |
| `gitLinkId` | UUID FK → git_links | no | `ON DELETE CASCADE` |
| `documentId` | UUID FK → documents | no | `ON DELETE CASCADE` |
| `path` | STRING(1024) | no | Repository-relative path. For placeholders it is the folder path ending in `/`. |
| `isPlaceholder` | BOOLEAN | no | Default false. Folder without `index.md` (FR-017). |
| `blobSha` | STRING(64) | yes | Git blob SHA at the last sync, in either direction. Used for conflict detection and inbound echo skipping. |
| `contentHash` | STRING(64) | yes | SHA-256 of the serialized OKF file at the last sync. Used for the outbound echo guard. |
| `lastSyncedCommit` | STRING(64) | yes | |
| `conflictPath` | STRING(1024) | yes | Path of `<name>.outline-conflict.md`, when a conflict is active |
| `conflictAt` | DATE | yes | |
| `deletedAt` | DATE | yes | Set when the file is removed and the document archived (paranoid), so a restored file can re-match |
| `createdAt` / `updatedAt` | DATE | no | |

**Indexes**: unique(`gitLinkId`, `documentId`) WHERE `deletedAt IS NULL`;
unique(`gitLinkId`, `path`) WHERE `deletedAt IS NULL`; (`documentId`).

**Validation rules**:
- `path` must start with the link's `folder` and pass `GitPathHelper.isSafe`.
- The mapped document must have `collectionId = link.collectionId`. This is
  enforced on write, and the mapping is cleared when the document moves out
  (FR-019 and FR-023 scope).

**Conflict lifecycle**: set by an outbound conflict (R10) or by the inbound
guard for unsynced edits (R11). It is cleared when an inbound run applies the
file at `path`, or when a later outbound commit succeeds without conflict.
Setting or clearing it emits the websocket event `gitSync.conflict`
`{ documentId, conflictPath | null }` to users who can update the document.

---

## Changes to existing models and types

| Location | Change |
|---|---|
| `collections` (`server/models/Collection.ts`) | Add `gitSyncDirection` ENUM(`two_way`,`from_git`) NULL. Maintained by `GitLink` hooks. Presented by `presentCollection` (safe for public shares). |
| `server/policies/utils.ts` → `isCollectionWritable` | Return `false` when `collection.gitSyncDirection === "from_git"` (FR-031) |
| `shared/types/team.ts` | `TeamPreference.GitSync = "gitSync"`, `TeamPreferences[GitSync]?: boolean`, default `true` |
| `shared/types/attachments.ts` → `SourceMetadata` | Add `gitCommitSha?: string`, `gitAuthorName?: string` (revisions from Git, FR-032) |
| `server/types.ts` | Add `GitLinkEvent` (`gitLinks.create`, `.update`, `.test`, `.take_over`, `.pause`, `.resume`, `.delete`, `.rotate_secret`, `.rotate_token`) and allow `data.source: "git"` on `DocumentEvent` |
| `shared/validations.ts` | `GitSyncValidation` constants (max URL, branch and folder lengths, debounce, excerpt length, webhook rate) |
| `server/models/index.ts` | Export `GitLink`, `GitSyncRun`, `GitSyncedDocument` |

## Relationships

```text
Team 1───* GitLink *───1 User (owner)
             │ 1
Collection 1─┘ (unique)
GitLink 1───* GitSyncRun *───0..1 Document (outbound)
GitLink 1───* GitSyncedDocument *───1 Document
```
