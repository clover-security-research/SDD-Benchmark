# Data Model: Git-Backed Collections

**Feature**: `001-git-backed-collections` | **Date**: 2026-12-21 | **Research**: [research.md](./research.md)

Four new tables, one new team preference, and small additions to existing shared types. Models live in `server/models/` and are exported from `server/models/index.ts`. All tables use UUID primary keys and `createdAt`/`updatedAt` like the other models.

## GitLink (`git_links`)

The connection between one collection and one repository folder. Contains nothing secret.

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID | Also the link identifier in the webhook URL. |
| `teamId` | UUID → `teams` | Required. Cascade delete. |
| `collectionId` | UUID → `collections` | Required. **Unique** (FR-004). Cascade delete. |
| `ownerId` | UUID → `users` | Required. The member who created or last took over the link. |
| `provider` | enum `github` \| `gitlab` \| `gitea` \| `other` | Immutable after creation (FR-010). |
| `repositoryUrl` | string, max 1024 | HTTPS only; stored without userinfo, query or fragment (FR-005, FR-006). Immutable after creation. |
| `host` | string | Lower-cased host (with non-default port) of `repositoryUrl`; used for host pinning and approved-host lookup. |
| `branch` | string, max 255 | Required. A valid ref name without control characters or `..`. |
| `folder` | string, max 1024 | Default `docs/`. Normalised relative path; no empty, `.` or `..` segments, no leading slash, no backslash (FR-005). |
| `direction` | enum `two_way` \| `from_git` | Default `two_way`. |
| `commitEmailMode` | enum `member` \| `noreply` | Default `member` (FR-036). |
| `showOnPublicShare` | boolean | Default `false` (FR-047). |
| `state` | enum `active` \| `paused` \| `failing` | Default `active`. |
| `pausedReason` | enum `owner_suspended` \| `owner_removed` \| `owner_lost_access` \| null | Set with `paused`. |
| `lastSyncedCommit` | string(64) \| null | Commit ID the collection last matched. |
| `lastSyncedAt` | date \| null | |
| `lastError` | JSONB \| null | `{ classification, summary, status?, request?: { method, url }, response?: { status, excerpt } }`, sanitised before it is set. |

**Indexes**: unique `collectionId`; `teamId`; `ownerId`; `(state, updatedAt)` for the hourly sweep.

**Relationships**: belongs to `Team`, `Collection`, `User` (owner); has one `GitLinkCredential`; has many `GitSyncRun`, `GitDocumentMapping`.

**Derived**: `health` = `paused` if state is paused; else `failing` if state is failing; else `conflict` if any mapping has `conflictAt`; else `synced`. `openInGitUrl` is built per provider from `repositoryUrl`, `branch` and `folder`.

### State transitions

```text
            create / take over / successful run
                 ┌──────────────────────────┐
                 ▼                          │
  (none) ──▶  active  ──run failed──▶  failing
                 │  ▲                       │
 owner check     │  └──── take over ──┐     │ owner check fails
 fails           ▼                    │     ▼
               paused ◀───────────────┴─────┘
                 │
              unlink (from any state) ──▶ row and credentials deleted
```

- `active → failing`: a run ends in failure after its retries. `failing → active`: the next run succeeds.
- `* → paused`: the owner is suspended, removed, or can no longer `update` the collection. Only **take over** leaves `paused`.
- The workspace toggle and the collection being archived do not change `state`; they are checked at the start of every run.

## GitLinkCredential (`git_link_credentials`)

Kept apart from `GitLink` so that loading a link for display can never load secrets.

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID | |
| `gitLinkId` | UUID → `git_links` | Unique. Cascade delete. |
| `accessToken` | BLOB, `@Encrypted` | Required. Never returned by any presenter (FR-007). |
| `username` | BLOB, `@Encrypted` \| null | From an embedded credential; used for basic authentication on generic servers. |
| `webhookSecret` | BLOB, `@Encrypted` | Generated with a cryptographically secure random source, at least 32 bytes. Replaced on rotation; the old value is not kept (FR-010, US6-4). |

All three columns are excluded from changesets and events. The row is hard-deleted on unlink (FR-011).

## GitSyncRun (`git_sync_runs`)

One inbound or outbound sync for a link. The latest 20 per link are kept; older rows are deleted when a new one is inserted.

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID | |
| `gitLinkId` | UUID → `git_links` | Cascade delete. |
| `teamId` | UUID → `teams` | |
| `direction` | enum `inbound` \| `outbound` | |
| `trigger` | enum `link` \| `push` \| `edit` \| `reconcile` \| `take_over` \| `settings` | |
| `status` | enum `queued` \| `running` \| `succeeded` \| `failed` \| `skipped` | `skipped` = verified but not applied (link paused or disabled when dequeued). |
| `deliveryId` | string \| null | Provider delivery ID when one was sent; informational. |
| `commit` | string(64) \| null | Head applied (inbound) or commit created (outbound). |
| `filesChanged` | integer | Default 0. |
| `skipped` | JSONB array | `{ path, reason }`; reasons: `too_large`, `invalid_front_matter`, `not_text`, `too_deep`, `file_limit`, `image_limit`, `image_blocked`, `image_failed`, `reference_ignored`, `duplicate_reference`. Capped at 200 entries plus a count. |
| `error` | JSONB \| null | Same sanitised shape as `GitLink.lastError`. |
| `startedAt`, `finishedAt` | date \| null | Duration is derived. |

**Indexes**: `(gitLinkId, createdAt)`; partial on `(gitLinkId, createdAt)` where `status = 'queued'`.

**State transitions**: `queued → running → succeeded | failed`; `queued → skipped`.

## GitDocumentMapping (`git_document_mappings`)

For each synced document, where its file is and what was last synced. Used to detect renames, removals, conflicts and echoes.

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID | |
| `gitLinkId` | UUID → `git_links` | Cascade delete. |
| `documentId` | UUID → `documents` | Cascade delete. The document must belong to the link's collection; rows are removed when it leaves. |
| `path` | string, max 1024 | Path in the repository, inside the link's folder. |
| `lastSyncedBlobId` | string(64) \| null | Blob ID of the file as last read or written. Null for a folder placeholder document that has no file yet. |
| `lastSyncedContentHash` | string(64) \| null | SHA-256 over the document's title and content as last synced. |
| `lastCommittedAt` | date \| null | Enforces one commit per document per 60 s. |
| `conflictAt` | date \| null | Set while a conflict copy stands (FR-037). |
| `conflictPath` | string \| null | Path of `<name>.outline-conflict.md`. |

**Indexes**: unique `(gitLinkId, documentId)`; unique `(gitLinkId, path)`; `documentId`.

**Rules**

- A document has unsynced Outline edits when its current content hash differs from `lastSyncedContentHash`.
- A file is unchanged when its blob ID at the branch head equals `lastSyncedBlobId`.
- Removing a file archives the mapped document and deletes the mapping; a file that reappears with the same `resource` restores the archived document if it is still in the linked collection.
- Mappings are kept when a link is paused and deleted when it is unlinked. Documents are never deleted by sync.

## GitApprovedHost (`git_approved_hosts`)

A private-network Git server host approved for a workspace by a workspace admin (FR-031).

| Field | Type | Rules |
|-------|------|-------|
| `id` | UUID | |
| `teamId` | UUID → `teams` | Cascade delete. |
| `host` | string, max 255 | Lower-cased hostname or IP literal, with optional port. An IP literal in a loopback, link-local, unspecified, multicast or metadata range is rejected. |
| `createdById` | UUID → `users` | |

**Indexes**: unique `(teamId, host)`.

Approval never applies when `env.isCloudHosted`. Never-reachable ranges are also removed at request time from whatever the host resolves to.

## Changes to existing types

| Where | Change |
|-------|--------|
| `shared/types/team.ts`, `shared/constants.ts` | `TeamPreference.GitSync`, default `true`. |
| `shared/types/auth.ts` | `AuthenticationType.GIT = "git"`. Not accepted by any route's authentication. |
| `shared/types/attachments.ts` (`SourceMetadata`) | `git?: { commit: string; authorName?: string }`. |
| `shared/types/` (new `git.ts`) | `GitProviderType`, `GitSyncDirection`, `GitLinkState`, `GitLinkHealth`, `GitCommitEmailMode`, `GitErrorClassification`, run and trigger enums. |
| `shared/validations.ts` | `GitSyncValidation` (limits in research D15). |
| `server/types.ts` | Event types listed in research D16. |
| Document presenter | `gitSync?: { readOnly: boolean; conflict: boolean; path: string; url: string }`, present only for documents with a mapping. |

No columns are added to `documents`, `collections` or `revisions`.

## Migrations

Generated with `yarn sequelize migration:create`, one per table, each creating its indexes. They are additive and reversible; no backfill is needed.

## Deletion behaviour

| Event | Effect |
|-------|--------|
| Unlink | `GitLink`, `GitLinkCredential`, mappings and runs deleted in one transaction; documents untouched. |
| Collection deleted | Same as unlink, in the collection's delete transaction. |
| Collection archived | Nothing deleted; runs stop at the pre-run check. |
| Team deleted | Cascade. |
| Owner deleted | Link is paused first by the owner check; `ownerId` is retained until take over. |
