# Phase 1 data model

Use additive SQL migrations across SQLite, MySQL and PostgreSQL. Store UTC instants with millisecond precision and opaque generated public IDs. Use versioned JSON for snapshots and indexed columns for ownership, state and scheduling. Never serialize storage structs directly.

## Source and credentials

- Source has UID, owner org ID, display and normalized name (unique per owner including tombstones), setup type, default string labels, dashboard/folder UIDs validated in owner org, selected org IDs, quiet flag and duration, state, version, lifecycle generation, prior state, deletedAt and purgeAt. Serialize quota checks per owner. Count unexpired tombstones to reserve restoration capacity.
- Credentials belong to one source. Store encrypted current signing secret, immediate predecessor and exclusive expiry, independent random URL token with unique lookup digest and encrypted recoverable value, optional repository token bound to provider origin, and access generation. Rotation replaces any older predecessor. Scrub expired ciphertext. Token or policy changes invalidate access generation.
- Enabled ↔ disabled. Delete either state into recently deleted, fixing purgeAt from instance retention. Increment generation on stop so stale workers cannot publish. Before purgeAt restore the same UID and prior state transactionally. At or after purgeAt deny restoration even before cleanup, then erase settings, credentials, grants and held data. Keep published annotation history independent.
- Destination grant keyed by destination, owner and source UID carries publish and silence bits, version, approver and timestamps. Destination admin controls each bit. Owner publication is implicit. Require both bits for remote quieting. Membership only populates choices.

## Event and projection

- Event has ID, source UID and name snapshot, owner, source sequence, detected format, kind, occurredAt, receivedAt, message, merged labels, safe links, optional deployment ID, ordered commit references, test/recovery flags and selected destinations at receipt. Preserve original bytes encrypted separately with owner-only diagnostics. Index source/sequence and held state. Optional sender delivery key is unique within source and format when present.
- Authenticated supported input becomes live pending or held. Held rows have no public projection or enrichment. Restore claims held rows once, marks them recovery-only and queues original-time projections. Include unfinished pre-delete work from active sources in recovery. Cancel pending live work on disable. Never resurrect revoked destinations.
- Projection unique on (event ID, org ID) stores annotation ID, state, attempt count, next attempt, lease expiry and fencing version. Deduplicate owner and selected targets. Pending → leased → published or skipped on revoked access. Retry transient failures per target with capped backoff. Commit annotation and published mapping together. Index org/occurrence/event for cursor search with service, environment and kind filters. Keep published identity through retries even if annotation is removed.
- Commit context keyed by event and ordinal stores provider, canonical origin, repository, revision, status, title, author, additions, deletions and review number/title/URL. Pending → available, missing, failed or disabled. Cache successes by origin including port, provider, repository, revision, owner, source and access generation until fetchedAt + 24h. Evict private cache on revocation. Limit enrichment to first 20 distinct references.
- Remove private side data when the final annotation expires and no delivery remains. Purge source-private diagnostics and bodies on source purge. Retain only visible snapshot fields needed by surviving annotations. Keep held data outside this cleanup until restore or purge.

## Window

Unique (org ID, source UID, deployment ID) stores originating event, latest sequence, exact matcher snapshot, intended end, current silence ID, desired and observed states and reconciliation lease. Use structured encoding for Argo's application/revision pair. Serialize transitions by sequence per key, including terminal events arriving before pending retries.

Eligible start sets open until receivedAt + duration. A repeated start updates the same window and end. Terminal events close by key even if labels changed. Ignore unmatched closes. Expiry, stop, grant withdrawal or quiet opt-out closes affected windows. Record closed sequence to fence delayed starts. Never create expired windows. Tests and recovered events cannot change windows. Cleanup may only expire the recorded managed silence.
