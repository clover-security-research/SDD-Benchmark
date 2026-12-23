# Data Model: Git-Backed Collections

## GitLink

One active association between an Outline collection and a repository folder.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `teamId` | UUID | Required workspace foreign key; must match collection. |
| `collectionId` | UUID | Required foreign key; at most one active Git link per collection. |
| `ownerId` | UUID | Required Outline user; can be inactive or suspended while link continues. |
| `provider` | enum | `github`, `gitlab`, `gitea`, or `generic`. Used for webhook verification/diagnostics. |
| `repositoryUrl` | string | Canonical HTTPS URL with username/password removed; no query or fragment credentials. |
| `encryptedCredentials` | encrypted binary, nullable | Repository authentication; read-only access is sufficient for `git-only`; read/write for `two-way`. |
| `branch` | string | Required remote branch; validated by connection test. |
| `folderPath` | string | Normalized repository-relative directory; defaults to `docs/`; reject absolute paths, traversal, and paths outside the selected root. |
| `direction` | enum | `two-way` or `git-only`. |
| `encryptedWebhookSecret` | encrypted binary, nullable | Per-link provider signing secret; never returned by a reader/public presenter. |
| `status` | enum | `active`, `paused`, `error`, or `unlinked`. Workspace disablement pauses work without deleting configuration. |
| `lastSyncedCommit` | string, nullable | Last fully reconciled commit object ID on selected branch. |
| `lastSyncedAt` | timestamp, nullable | Completion time of the last successful reconciliation. |
| `lastError` | JSONB, nullable | Scrubbed operation, status code when available, safe response excerpt, and timestamp. Must exclude userinfo, authorization headers, signing secrets, and token-like values. |
| `unlinkedAt` | timestamp, nullable | Unlink stops new work immediately, clears encrypted credentials/secrets, and retains non-secret run history. |
| `createdAt`, `updatedAt` | timestamps | Standard model timestamps. |

**Indexes and constraints**: unique active link per `collectionId` (partial unique index where `unlinkedAt IS NULL`); indexes on `(teamId, status)` and `(status, updatedAt)`. Use paranoid/soft deletion conventions only if compatible with the active-link unique constraint; do not cascade-delete collection documents on unlink.

**Transitions**:

```text
active <-> paused
active -> error -> active (after retry or successful manual/test-triggered reconciliation)
active | paused | error -> unlinked (terminal; secrets cleared)
```

The workspace feature setting pauses active links and prevents scheduling/applying work. Re-enabling it schedules reconciliation of current branch state. Failed attempts set visible error state without moving the last successful cursor.

## GitFileLink

One tracked repository Markdown file mapped to one Outline document within a Git link.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `gitLinkId` | UUID | Required foreign key. |
| `documentId` | UUID | Required Outline document foreign key; document must remain in the linked collection/team. |
| `repositoryPath` | string | Normalized relative file path below the selected folder; unique within an active link. |
| `lastSyncedBlobId` | string, nullable | Git blob object ID at last successful reconciliation; used for move/delete tracking and compare-before-write. |
| `lastSyncedCommit` | string, nullable | Commit that introduced the checkpoint. |
| `conflictPath` | string, nullable | Most recent conflict-copy path created for this mapping. |
| `conflictedAt` | timestamp, nullable | When latest conflict was detected; used for visible notice. |
| `createdAt`, `updatedAt` | timestamps | Standard model timestamps. |

**Indexes and constraints**: unique `(gitLinkId, repositoryPath)` and unique `(gitLinkId, documentId)`. Validate every imported `outline_id` against both the link’s collection and team before updating. A file without a valid reference creates a new document and mapping. A path change with a valid reference updates this mapping and moves the existing document. A removed path archives its tracked document and retires/removes its mapping after a successful run.

## GitSyncRun

One initial import, incoming reconciliation, outgoing write, or manual retry attempt.

| Field | Type | Rules |
|---|---|---|
| `id` | UUID | Primary key. |
| `gitLinkId` | UUID | Required foreign key; retain run history when link is unlinked. |
| `trigger` | enum | `initial`, `webhook`, `outgoing`, `manual`, `resume`. |
| `direction` | enum | `inbound`, `outbound`, or `reconcile`. |
| `status` | enum | `queued`, `running`, `completed`, `failed`, or `canceled`. |
| `sourceCommit` | string, nullable | Fetched repository commit for the run. |
| `changedFileCount` | integer | Nonnegative count of processed files. |
| `createdDocumentCount` | integer | Nonnegative count. |
| `updatedDocumentCount` | integer | Nonnegative count. |
| `archivedDocumentCount` | integer | Nonnegative count. |
| `startedAt`, `completedAt` | timestamps | Nullable until run begins/completes. |
| `diagnostic` | JSONB, nullable | Safe operation, sanitized response/status, and user-facing summary. No credentials or webhook secrets. |
| `createdAt`, `updatedAt` | timestamps | Standard model timestamps. |

Keep a bounded recent history per link (for example, the latest 50 terminal runs plus active runs). Cleanup must retain the last successful commit on `GitLink`; run cleanup cannot change the cursor.

## Workspace setting

Add a `gitSyncEnabled` boolean to the existing workspace/team settings, defaulting to `true` for existing and newly created workspaces. Only an authorized workspace administrator can change it. It controls work scheduling/execution, not collection read/write permissions or link visibility.

## Document metadata and content rules

- Use YAML front matter `title` for the Outline title when present.
- Outline-written files include `outline_id: <document UUID>`. Treat this as an untrusted reference until validated against the same team and linked collection.
- `index.md` is the content and title source for its directory’s parent document. Child folders/files map beneath that document according to repository path.
- Relative image references resolve against the same fetched commit as the Markdown file. Absolute image URLs are copied into Outline attachments. A missing image records a per-file warning and does not block other documents.
- Commit author email is matched case-insensitively to a member in the link’s workspace. Use that member as editor; otherwise use the current link owner and retain the Git author name as source metadata.
- A remote blob ID differing from `lastSyncedBlobId` when an outbound write is attempted is a conflict. Preserve the remote file, write the Outline version to a unique conflict path, update conflict metadata, and show a notice.
- Git-only mode makes linked document content read-only in the UI and backend mutation policies while keeping existing collection read rules intact.
