# Data Model: Git-Backed Collections

This design adds three PostgreSQL-backed records and one workspace preference. Existing `Collection`, `Document`, `Revision`, `User`, and `Team` records remain authoritative for Outline content and access.

## GitLink

One active repository-folder connection for a collection.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required; same workspace as collection. |
| `collectionId` | UUID | Required FK; one active link per collection. |
| `ownerId` | UUID | Required FK to the user who created or took over the link; retained if that user leaves or is suspended. |
| `provider` | enum/string | `github`, `gitlab`, `gitea`, or `other`. |
| `repositoryUrl` | string | Required normalized HTTPS clone URL without credentials or token query parameters. |
| `branch` | string | Required branch name; validated against the remote during connection test/save. |
| `folder` | string | Repository-relative root, normalized without leading/trailing slash; defaults to `docs/` in the form and `docs` in storage. Reject traversal and absolute paths. |
| `direction` | enum/string | `twoWay` or `fromGit`; defaults to `twoWay`. |
| `accessToken` | encrypted BLOB, nullable | Repository read/write token as required by selected direction/provider. Never presented or logged. |
| `webhookSecret` | encrypted BLOB, nullable | Provider signature secret when configured. Never presented or logged. |
| `webhookTokenHash` | string | Hash of an independently generated high-entropy URL token; raw token is shown only when created/reset. |
| `lastSuccessfulCommit` | string, nullable | Last common repository commit successfully applied/published. |
| `lastSyncedAt` | timestamp, nullable | Completion time for latest successful sync. |
| `lastError` | JSONB, nullable | Sanitized status, operation, message excerpt, and request/delivery reference; no raw body or credentials. |
| `deletedAt` | timestamp, nullable | Soft unlink time. A deleted link accepts no jobs or webhook deliveries; the collection and documents remain. |
| `createdAt`, `updatedAt` | timestamps | Sequelize lifecycle fields. |

**Constraints and indexes**:

- Unique active link per `collectionId`; use a partial unique index where `deletedAt IS NULL` so unlink/relink can preserve prior run history.
- Index `(teamId, collectionId)` for presenter and authorization lookups.
- Index `(deletedAt, updatedAt)` for active-link maintenance/scheduling.
- Validate direction/provider enums at API and model boundaries. Connection testing must not persist a link or credential. Creation persists sanitized URL/configuration, then creates and schedules the initial import in the same transactional lifecycle; enqueue only after commit.
- On unlink, mark the link deleted and invalidate its webhook token within a transaction. Workers recheck active state before repository IO and before applying writes.

## GitSyncRun

One inbound, outbound, initial-import, manual retry, or connection-test attempt. Test attempts may be transient if they do not change synchronized state; persisted history includes synchronization attempts.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `gitLinkId` | UUID | Required FK to `GitLink`. Preserve historical records on unlink. |
| `sequence` | integer | Monotonically allocated per link while holding the link row lock. |
| `direction` | enum/string | `inbound`, `outbound`, or `initial`. |
| `trigger` | enum/string | `webhook`, `documentChange`, `initialImport`, or `manualRetry`. |
| `deliveryId` | string, nullable | Provider delivery identifier for inbound webhook idempotency. |
| `beforeCommit` | string, nullable | Starting commit supplied by provider or previous successful state. |
| `afterCommit` | string, nullable | Target commit/head for this run. |
| `state` | enum/string | `queued`, `running`, `succeeded`, `failed`, `ignored`, or `conflict`. |
| `operation` | string, nullable | Safe operation summary such as fetch, apply, commit, push, or branch check. |
| `changedFiles` | JSONB | Bounded list of paths and change kinds; exclude file contents. |
| `error` | JSONB, nullable | Sanitized status, safe message, response status, and request/delivery reference. |
| `startedAt`, `completedAt` | timestamps | Null until the corresponding transition. |
| `createdAt`, `updatedAt` | timestamps | Sequelize lifecycle fields. |

**Constraints and indexes**:

- Unique `(gitLinkId, sequence)` ensures one order for every queued sync.
- Unique `(gitLinkId, deliveryId)` when `deliveryId IS NOT NULL` makes provider retries idempotent.
- Index `(gitLinkId, state, sequence)` selects the next pending run and recent history.
- State transitions: `queued -> running -> succeeded | failed | ignored | conflict`; retry returns the same run to `queued` and does not allocate a new sequence. Never advance `GitLink.lastSuccessfulCommit` on failure/conflict.
- Do not persist request headers, webhook raw bodies, tokens, or full Git response bodies.

## GitDocumentLink

The mapping and common-base state for one document in one linked repository.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `gitLinkId` | UUID | Required FK to active or retained link. |
| `documentId` | UUID | Required FK to the Outline document; document archives preserve the row identity. |
| `repositoryPath` | string | Required normalized path relative to the configured linked folder. |
| `resourceReference` | string | Stable OKF Outline resource reference written in front matter; matched by canonical Outline URL identifier. |
| `baseBlobSha` | string, nullable | Last common Git blob for this file, used to detect remote edits before outbound writes. |
| `baseCommit` | string, nullable | Repository commit at which the mapping was last synchronized. |
| `baseRevisionId` | UUID, nullable | Outline revision last synchronized, used to detect local edits before inbound removals/updates. |
| `lastSyncedAt` | timestamp, nullable | Last successful mapping update. |
| `createdAt`, `updatedAt` | timestamps | Sequelize lifecycle fields. |

**Constraints and indexes**:

- Unique `(gitLinkId, documentId)` and unique `(gitLinkId, repositoryPath)` prevent duplicate mappings within a link.
- Index `(gitLinkId, resourceReference)` supports resource-reference lookup. If more than one file claims a reference, treat it as ambiguous and fail that mapping without updating either document.
- Validate paths as POSIX repository-relative paths under the configured folder. Reject NUL, traversal, absolute paths, reserved control paths, and case-fold collisions when the remote filesystem is case-insensitive.
- A missing resource reference on an imported Markdown file means create a new Outline document and mapping. A move updates the existing mapping/document. A removed file archives the mapped document only after comparing its current Outline revision to `baseRevisionId`; local-only edits yield a conflict instead.

## Existing entities and preference changes

### Collection and Document

- `Collection` remains the ownership and authorization boundary. Add a lookup/association to its active `GitLink`; do not place tokens or raw run history on the collection row.
- `Document` remains the canonical content, hierarchy, publication, and revision entity. `parentDocumentId`, `collectionId`, archive state, and current title are updated through existing document commands. Do not create replacement documents for valid resource-reference moves.
- `Revision` and event/websocket records continue to be produced through the existing context-aware mutation paths.

### Workspace preference

Add `TeamPreference.GitSyncEnabled` to `shared/types/team.ts` and `TeamPreferenceDefaults` with value `true`. Add the boolean to the strict team update schema and show it only to workspace admins in workspace security settings. Existing rows with no stored key resolve to the default true value. Turning it off blocks creating/updating links; existing links remain inspectable and can be taken over or unlinked.

## Derived repository commit value

Commit ID, author name/email, commit timestamp, changed paths, and branch ref are parsed from the Git remote or validated webhook. They are inputs to a run, not a separate mutable database entity. Persist only commit identifiers, bounded changed-path metadata, and safe author attribution fields needed for run history and audit; never persist arbitrary commit messages or file contents unless explicitly sanitized for display.
