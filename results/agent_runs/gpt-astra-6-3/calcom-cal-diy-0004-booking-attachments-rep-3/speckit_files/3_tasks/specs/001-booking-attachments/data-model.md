# Attachment data model

Use additive PostgreSQL migrations in packages/prisma. Names below describe proposed records. Use opaque IDs for external handles and UTC instants. No historical backfill.

| Record | Fields and invariants |
| --- | --- |
| Question | Stable field ID in EventType.bookingFields, attachments discriminator, nonblank label, required, maxFiles integer 1–5 default 3, allowLinks default true. Store a versioned policy snapshot per booking, including an empty snapshot. |
| Blob and Chunk | Blob ID, backend, private random key, byte length, lifecycle, createdAt. Database chunks unique by blob and ordinal, up to 1 MiB each. Store filename and reported MIME on each logical version. Only complete blobs can be published. |
| Upload | Opaque claim digest, flow digest, event type, question, blob, filename, MIME, expiresAt, claimedAt, submission ID. Expire at creation +24h. Lock and consume once, disallow expired claims even before sweeping. |
| Resource | Event type, owner ID and attribution snapshot, blob, filename, MIME, createdAt. Lock event type to enforce five originals. Copy active set once when creating session, including an empty set. |
| BookingFile | Booking ID, optional seat ID, question ID or resource origin snapshot exclusively, contributor name/email, source, state, version, current blob and metadata, removedAt. Unique bigint reference allocated from a noncycling sequence on first readiness, rendered F-<decimal>. Gaps allowed. Resource origin survives original deletion. |
| ImportAttempt | File, generation, protected fetch URL while needed, sanitized origin, status, safe error code, start/end and duration, candidate attribution. Unique file/generation. Erase fetch secret on settlement and require URL re-entry for retry. |
| Grant | Digest, purpose, recipient or subscriber, scope, expiry and revocation. Reuse proof also binds normalized mailbox, flow or destination and source, consumed atomically. |
| Work | Unique operation key, kind, scope ID, generation, due time, lease, attempt count, completion. Index outstanding due work. Keep secrets out of task payloads. |
| Activity | Extend BookingAudit and AuditActor with added, replaced, removed and reused events, actor email, booking, seat scope and reference. Retain no URL or bytes. Filter activity by recipient. |

## Consistency and transitions

- Lock booking then scope (booking or matching seat) before counting live rows per question. Validate seat belongs to booking. Serialize resource edits against snapshot creation. Reject stale versions. Index booking/seat/question/state, reference, upload expiry and booking cleanup deadline.
- Staged → complete → claimed or expired. In the booking transaction validate the entire envelope against authoritative policy and attach completed blobs, reserve links and snapshot resources. For split writes use an unpublished submission keyed by creation ID with reserved claims. Final transaction binds seat and publishes work. On failure release reservations, remove staged associations and reconcile abandoned submissions before expiry. Recurrence reserves once and materializes separate rows and jobs per successful occurrence, sealing the submission against replay.
- Pending → ready or failed → pending on retry. Any live state → removed. Replacement stages a new version while the old one remains readable. Swap metadata, contributor and blob only on success. Compare generation and live state on completion so removal wins. Reuse locks the live source, checks proof and copies into a fresh row. Never follow a mutable source pointer.
- Transfer rows, snapshot and pending work to successor booking or corresponding seat before predecessor deletion on reschedule. Preserve references, remap scoped grants and recompute end +90 days. Distinguish reschedule cancellation from terminal cancellation/rejection (+30 days from transition). For a cancelled seat retain its private scope independently until expiry even if BookingSeat is deleted, using a retained scope ID and reference digest. Freeze edits at start or terminal transition. Keep reads until removal or expiry.
- Daily sweep rechecks due rows under lock. Revoke immediately on removal, release blob references and enqueue physical purge only with zero live references including stages and originals. Lock blob against new references during purge, retry failed deletes and reconcile abandoned writes. Handle cascading parent deletion through the same cleanup path.
- Instance bytes sum distinct stored blobs including staged and pending purge bytes. Organizer booking bytes sum live logical sizes by Booking.userId, with shared session resources counted once per booking. Display both definitions. Logical totals can exceed physical usage.
