# Data model — Live Co-edit

## Authoritative records

| Record | Fields and invariants |
|---|---|
| Collaborative page | Existing Page UUID scoped through active ProjectPage and workspace. Add generation, head revision, checkpoint revision, last change time and next save deadline. Revision zero is an atomically seeded full Yjs state. Binary, title, JSON, HTML and stripped projections agree at head. |
| Accepted change | Page FK, monotonic revision, author, client operation UUID, payload digest, Yjs bytes, commit time and kind. Unique (page, revision) and (page, author, operation). Index ordered replay. Keep receipts across checkpoints and preserve Yjs identifiers and deletion information. |
| Saved version | PageVersion with full projections, nullable revision for legacy entries, server timestamp, actor and optional restored-from version identifier. Unique (page, revision) for non-null revisions. Immutable until workspace retention removes it. Preserve provenance identifier after source expiry. |
| Embed | Atomic node with stable node ID, source kind and opaque reference key. Server mapping binds key to scoped page or issue. No expanded text, title or media in the shared node. Validate insertion targets and preserve existing keys on round trip. |
| Export | Job ID, page revision, requesting identity, recipient scope, layout version, pinned source revisions, status, private object key and expiry. Queued → rendering → ready or failed. Recheck visibility before delivery and discard stale unauthorized results. |

## Transient and local records

- Participant keyed by page and connection with server identity or guest alias, immutable grant, relative anchor/head, viewed section and heartbeat. Redis leases expire on missed heartbeats. Remove on disconnect, aggregate active connections by identity and retain separate last activity for five minutes. Filter every field per viewer.
- Pending change keyed by installation, account, workspace, page and operation UUID. Persist ordered bytes, base cursor, local sequence, state and reason. Atomically append local edits with recoverable local state before showing saved-offline status. Rebuild from confirmed base plus outbox if the IndexedDB mirror lags. Only local user transactions enter the queue.
- Offline → syncing → synced after all matching durable receipts. Interruptions return to offline with backoff. Denial or deletion enters failed with explanation and retained local copy. Stop automatic retries until access is re-established. Logout closes handles and clears in-memory content. Never adopt legacy unscoped caches without verified ownership.

## Checkpoints and restore

Celery scans indexed due pages. First dirty edit starts a five-minute deadline, subsequent edits reset only the one-minute idle timer. Take the earlier deadline. Lock the page, recheck dirty state and insert once. On eviction or restart load the latest checkpoint or seed and apply the contiguous committed tail through head, verifying against the materialized binary.

For restore capture the writer's observed head before computing a schema-aware difference to the selected version. Preserve unchanged blocks and text identities. Generate a Yjs transaction against that base, deleting only observed items and reinserting required content with stable block mapping. Apply the same transaction over intervening updates on retries. Concurrent insertions in surviving blocks remain. Deletion wins inside removed blocks. Preserve independent siblings and earlier history. Within one locked commit checkpoint the actual prior head if outstanding, append the restore revision even for identical content and checkpoint the result. Broadcast after commit.
