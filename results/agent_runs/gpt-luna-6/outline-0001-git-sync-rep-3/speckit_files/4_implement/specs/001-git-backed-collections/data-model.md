# Data Model: Git-Backed Collections

This design adds three PostgreSQL models. Existing `Collection`, `Document`, `Revision`, `Attachment`, `Team`, and `User` models remain the source of truth for Outline content, permission, attribution, and workspace settings.

## GitLink

One link connects one collection to one repository folder.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key, Outline ID conventions. |
| `teamId` | UUID | Required FK to `teams`; must match the linked collection's team. |
| `collectionId` | UUID | Required FK to `collections`, unique; one link per collection. |
| `provider` | enum/string | Required: `github`, `gitlab`, `gitea`, or `compatible`. Determines API and webhook adapter. |
| `repositoryUrl` | string | Required normalized HTTPS URL with credentials removed; host must satisfy deployment outbound-host policy. |
| `branch` | string | Required branch/ref name; validated through provider when tested/saved. |
| `folder` | string | Required normalized repository-relative path; defaults to `docs/`; reject absolute paths, traversal segments, and paths outside the link root. |
| `direction` | enum/string | Required: `two_way` or `from_git_only`; defaults to `two_way`. |
| `ownerId` | UUID, nullable | Current Outline attribution/manager owner. Nullable for permanent user deletion; link remains operable by collection managers. |
| `ownerName` | string | Required attribution snapshot for cases where the owner account is later removed. Updated on takeover. |
| `accessToken` | encrypted BLOB, nullable | `@Encrypted`; nullable for public repositories. Never presented to readers. |
| `webhookSecret` | encrypted BLOB, nullable | `@Encrypted`; generated for GitHub, GitLab, and Gitea/Forgejo. Manager-only setup response. Generic notifications use a per-link URL token or configured provider authentication as defined by adapter. |
| `webhookTokenHash` | string, nullable | Hash for opaque URL-token verification if used; store a hash rather than a raw bearer token. |
| `lastSyncedCommitSha` | string, nullable | Last branch commit fully reconciled with Outline; advances atomically with successful inbound apply. |
| `lastSuccessfulSyncAt` | timestamp, nullable | Updated after a fully successful inbound or outbound run. |
| `status` | enum/string | `initializing`, `active`, `paused`, `error`, `unlinked`; reader-safe summary state. |
| `createdById` | UUID | User who created the link, retained for audit. |
| `createdAt`, `updatedAt`, `deletedAt` | timestamps | Standard model lifecycle. Unlink invalidates/deletes the link in a transaction and does not delete documents. |

**Indexes and constraints**: unique `collectionId`; index `(teamId, status)`; index `(provider, repositoryUrl, branch)` only if operational lookup needs it. Use a link row lock or advisory lock for mutations/reconciliation. Credentials must not participate in logs, equality checks, or query indexes.

**Validation**: The collection and team IDs must agree. HTTPS is mandatory. Normalize trailing slash and repository suffix according to the adapter. Extract any URL-embedded credential on test/create, remove it from the stored URL, and encrypt it. Path normalization must reject `..`, encoded traversal, and absolute paths. Confirm branch/folder access before committing the link. Only collection managers may create, test, update, take over, or unlink.

## GitLinkFile

Stores the current remote path and Outline identity/base for one synchronized Markdown file. Rows are scoped to a link and are changed with the same transaction as the corresponding Outline tree/content reconciliation.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `gitLinkId` | UUID | Required FK to `git_links`; cascade on link deletion. |
| `documentId` | UUID | Required FK to `documents`; unique per link for active mapping. |
| `path` | string | Required normalized path relative to the linked folder; unique with `gitLinkId`. |
| `resourceUrl` | string, nullable | Validated OKF `resource` URL; unique with `gitLinkId` when present. Used to preserve document identity across renames/moves. |
| `blobSha` | string, nullable | Git blob identifier last reconciled for this path. |
| `commitSha` | string, nullable | Commit that last supplied or accepted this file. |
| `lastSyncedDirection` | enum/string | `inbound` or `outbound`; supports loop prevention and diagnostics. |
| `lastSyncedAt` | timestamp | Time the mapping was updated. |
| `archivedAt` | timestamp, nullable | Marks mapping as removed/archived; retains path history for reconciliation and avoids destroying document identity. |

**Validation**: A matched `resourceUrl` must resolve to one Outline document in the same team and linked collection; invalid, external, duplicate, or cross-collection resources are treated as no match and must never update another document. A path must be beneath the configured link folder. Archive/deletion is performed through Outline's archive command/model flow; mapping history is retained or soft-deleted consistently with model conventions.

**Reconciliation rules**:

- Existing `resourceUrl` mapping wins over path identity, allowing path changes while retaining the same document.
- A new file with no valid resource match creates a document and persists the resulting canonical Outline document URL in OKF front matter on the next outbound write.
- `index.md` is the content file for its containing folder's parent document; other files below it map to nested documents.
- Removed tracked files archive their document and mark the mapping archived. They are not permanently deleted.
- Generated conflict copies carry an explicit `_outline_conflict` marker and are excluded from ordinary inbound document creation/reconciliation, so re-fetching a branch does not overwrite the primary mapping or create an accidental duplicate.

## GitSyncRun

An auditable inbound/outbound/initial-import attempt. The run log is visible only to users with access to the linked collection; all displayed and stored diagnostics are credential-redacted.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key and webhook response identifier. |
| `gitLinkId` | UUID | Required FK to `git_links`; indexed with `createdAt`. |
| `direction` | enum/string | `inbound` or `outbound`. |
| `trigger` | enum/string | `initial`, `webhook`, `document_change`, `manual`, or `resume`. |
| `state` | enum/string | `queued`, `running`, `succeeded`, `failed`, `skipped`, or `canceled`. |
| `beforeCommitSha` | string, nullable | Branch cursor/remote commit before the run. |
| `afterCommitSha` | string, nullable | Git commit targeted or written by the run. |
| `filesChanged` | integer | Count of relevant files created, updated, moved, archived, or committed. |
| `startedAt`, `finishedAt` | timestamps, nullable | Used for duration and progress display. |
| `pushReceivedAt` | timestamp, nullable | Used to calculate notification-to-visible latency. |
| `requestDetails` | JSONB, nullable | Redacted provider, event/ref, request path, and bounded non-secret metadata. Never store Authorization headers or raw credential-bearing URLs. |
| `responseDetails` | JSONB, nullable | Redacted HTTP status/provider message and bounded response metadata; no token, secret, or unbounded body. |
| `errorCode` | string, nullable | Stable internal error category. |
| `errorMessage` | string, nullable | User-readable sanitized summary. |

**State transitions**: `queued → running → succeeded | failed | skipped | canceled`; retryable task attempts remain represented by one run or create linked attempt detail without duplicating a successful run. Terminal outcomes do not transition. On link unlink, outstanding queued work is canceled/skipped before any provider or Outline mutation. A disabled workspace causes queued work to finish as `skipped` and does not advance the link cursor.

**Indexes and retention**: Index `(gitLinkId, createdAt DESC)` for the recent-run panel and `(state, createdAt)` for operational cleanup. Keep a bounded history per link by configurable retention/cleanup; never delete path mappings or last successful cursor when pruning run rows.

## Workspace Preference

Add `TeamPreference.GitSync` with a boolean value. Missing preference means enabled (`true`) so both existing and new workspaces retain the feature by default. Workspace administrators may set false. The preference blocks link creation and all new/queued worker activity; disabling does not remove links, document mappings, run history, or content. Every worker checks the current preference immediately before applying mutations.

## Existing Document and Collaboration State

- Document body, title, metadata, attachment references, parent/collection nesting, revisions, comments, stars, inbound references, and Yjs state remain in existing models.
- Inbound content and metadata changes use normal Outline create/update command or model hooks and record Git author metadata through revision/source metadata.
- Git authorship lookup uses exact case-insensitive workspace email matching. If no member matches, use the current GitLink owner (or preserved `ownerName` snapshot if the account has been deleted) as the Outline actor and preserve Git author name/email as source metadata, with email redacted from reader-visible activity where required.
- Relative image references resolve against the exact repository commit; fetched files become Outline attachments and Markdown is rewritten to stable attachment redirects. Bounded reads apply to Git blobs and external image responses.
- From-Git-only edit restrictions are enforced server-side for linked content as well as in editor UI. Existing collection/document read policies remain in force.

