# Data model

## Durable page state

- **Page** retains workspace, project links, publication and description fields. One **CoeditHead** per page stores generation, position (monotonic bigint starting at zero), snapshot position, earliest resumable position, dirty_since, last_edit_at and mode. Generation changes only on incompatible lineage replacement. Bind every lookup to the workspace and page.
- **Change** belongs to a head. Unique (page, position) and (page, change UUID). Store authenticated actor, accepted time, kind, base position, original payload digest and canonical Yjs delta. Keep a permanent receipt with digest, actor and position even if delta history is compacted. Same identity and bytes return the original receipt, conflicting reuse fails. Compact only behind a verified full snapshot and retain ancestry for arbitrarily old writes.
- **Version** extends PageVersion with nullable position, generation, reason, actor, timestamp and restore source. Unique managed (page, generation, position). Store full binary plus derived JSON, HTML and stripped body with opaque references only. Legacy rows remain readable. No presence or resolved private content.
- **Reference** is a stable node UUID plus opaque handle. A server mapping binds containing page and handle to source kind, source ID and optional section anchor. Preserve mappings for historical nodes. Maintain reverse dependencies for invalidation. Authorize insertion and reject handles from other pages.
- **Export** stores job ID, requester, audience binding, page and source revisions, policy revisions, permitted layout ID, status, private object key and expiry. Queued → rendering → ready → delivered or expired. Any failure revokes delivery and removes temporary output.

## Commit and recovery

Lock head, verify mode, grant revision and receipt, then require expected position. Append and advance head atomically with Page projections and dirty timestamps. Publish only after commit. Recover from newest verified snapshot plus consecutive deltas through head. Stop serving on gaps until repaired. Checkpoint changed heads at the earlier of dirty_since + 5 minutes or last_edit_at + 1 minute. Lock and compare captured position before advancing snapshot pointer and clearing dirty state. Retry stale saves. Duplicate timer runs reuse the same version.

Restore uses the selected immutable body and the observed base, retaining current Yjs lineage. Compare stable block IDs and relative text anchors. Carry independent post-base additions forward, placing orphaned insertions after the nearest surviving predecessor in deterministic Yjs order. Apply the same mapping to late offline updates and persist anchor mappings with restore records. In one locked commit ensure a full pre-image at head, append restore and save the attributed result at head + 1. Reuse existing pre-images. Retry races from the original observed base.

## Transient and device state

- **Participant** binds connection, session, person or anonymous guest, page, rights, policy revision and expiry. Redis leases hold section, relative anchor/head, visibility-safe identity key and heartbeat. Move departed sessions to recent with server departure time and 300-second TTL. Filter expired entries on read.
- **Device replica** keys by authenticated account, workspace and page. Store confirmed binary, position, generation and an ordered outbox of UUID, base, dependencies and update bytes in IndexedDB. Commit local edits and outbox together. Isolate account stores with per-account protected keys, release keys and close providers on sign-out. Never bind a previous account's store on account switch.
- Offline and pending can coexist. Pending → synchronized only after all receipts and head reconciliation. Missing rights or deletion → blocked with reason and retained private branch. Retry transient failures with bounded exponential backoff and jitter. Quota failure → conspicuous volatile edit count and close warning until durable or confirmed.
