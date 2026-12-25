# Phase 1 data model

## Durable state in Django

- **Page** retains workspace, project relationships, name and description_binary, description_json, description_html and stripped text. Add activation generation, monotonic bigint head (initially zero), last snapshot position, dirty_since and last_edit_at. Binary is the canonical Yjs document including title. Derived fields contain no expanded references. Derive workspace from the stored page.
- **PageChange** belongs to one Page. Fields include position, authenticated actor, client change UUID, payload digest, binary delta, kind (edit or restore), optional source version and commit time. Unique (page, position) and (page, actor, change UUID). Index ascending page position. Retain deduplication receipts independently of payload pruning. Preserve causal identities and deletion information needed by old clients. Retention may remove only checkpointed payloads, never the current head.
- **PageVersion** adds nullable position, title and trigger to existing full projections and timestamps. Unique (page, position) for positioned rows. Keep legacy versions unnumbered and previewable using stored fields. Index by page, timestamp and ID. Only restore fields captured by that version. Apply workspace retention.
- **Mirror** maps random opaque handle and containing page to immutable target type and ID. Validate writer and target visibility at creation. Retain bindings for historical references. Do not serialize target details into page state. Index target for invalidation.
- **Export** records job ID, requester, intended audience, page, position, layout revision, source revision manifest, status and private artifact key. Queued → rendering → ready or failed. Invalidation makes output unavailable. **Layout** stores workspace, revision, validated cover, header, footer, section rules and field tokens.

## Atomic transitions

Lock Page in a Django transaction. Check generation, decision fence and duplicate receipt before base comparison. Identical retry returns original receipt. A different payload under the same key fails. On stale base reload missing updates and revalidate. Allocate head + 1 inside the lock, insert change, update Page projections and dirty timestamps, then commit. Notify after commit. Rebuild from latest positioned checkpoint plus contiguous tail or consistent full Page head. Never serve a partial replay.

Celery scans dirty rows due at the earlier of dirty_since + five minutes and last_edit_at + one minute. Recheck under lock, copy current head once and clear dirty state only for that head. Disable competing legacy version writers for enabled pages. Restore snapshots the exact pre-commit head in the same transaction and appends a new change.

## Transient and client state

- **Participant** binds connection, principal or guest session, workspace, page, read/write scopes, profile visibility, publication, generation, decision epoch and expiry. One principal may have multiple connections. Revocation removes or narrows rights.
- **Presence** in Redis keys each connection by page and audience. Keep relative anchor, focus, section and heartbeat lease. Record arrival, section and departure events with individual five-minute expiry. Resolve identity fields at delivery. Expire abandoned leases and remove cursors immediately upon detected departure.
- **Local replica** keyed by account, workspace and page stores initial-sync marker, confirmed binary and position. **Pending draft** adds UUID, causal order, delta, author-only recovery fragment, status and reason. Persist only local origins. Atomically advance confirmed state and remove acknowledged entries once their effects are included. Keep pending through refresh. Offline → syncing → saved when empty, or blocked with private recovery. Sign-out detaches caches and prevents cross-account replay. On loss of read access purge shared state and retain isolated author work only.
