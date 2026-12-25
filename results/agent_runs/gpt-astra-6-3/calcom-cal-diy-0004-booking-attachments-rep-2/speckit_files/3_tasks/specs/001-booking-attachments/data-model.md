# Phase 1 data model

Use additive Prisma migrations with PostgreSQL foreign keys, UTC timestamps and explicit projections. Proposed names follow below.

| Record | Fields and invariants |
|---|---|
| EventType.bookingFields | Extend the discriminated field schema with attachments, stable question ID, nonblank label, required, integer maxFiles 1–5 default 3, allowLinks default true. Reject duplicate IDs. Keep resource ownership separate from public fields. |
| AttachmentFolder | Unique bookingId, frozen question JSON, revision, decisionAt, expiresAt. Create even for empty enabled bookings. Organizer comes from Booking.userId. |
| AttachmentBlob | Random ID, backend, private object key or ordered chunks unique by (blobId, ordinal), byte length, checksum, lifecycle and creation time. Immutable after sealing. |
| StagedUpload | Opaque ID, hashed attempt secret, event, question, blob, sanitized basename, reported MIME, createdAt, expiresAt, claim batch. Receiving → sealed → claimed once or expired at 24 hours. Index expiry. |
| EventResource | ID, eventTypeId, ownerId, owner credit snapshot, blob, filename, MIME, size, createdAt. Lock event for five-original limit and snapshot at creation. |
| BookingAttachment | UUID, unique database sequence bigint rendered F-<decimal>, folderId, questionId and allowance key or resource lineage, origin, contributor name/email and normalized email, optional blob, name, MIME, size, state, generation, safe error, timestamps. Allocate number on reservation, expose when ready. Sequence gaps allowed. |
| AttachmentJob | ID, kind, folder, optional entry, generation, revision, encrypted temporary source, dueAt, leaseUntil, startedAt, status, delivery key. Unique operation key per recipient or destination. Index due work. |
| Submission | Unique attempt and client operation ID, request digest, committed occurrence/seat mapping. Identical replay returns existing result. Reject changed payload. |

Lock folder before counting live rows indexed by (folderId, questionId, allowanceKey). Use a non-null ordinary booking key or stable seat identity independent of contributor credit. Count pending, failed and ready. Required means at least one accepted entry at submission. Resource lineage always consumes zero slots. Lock source and destination in stable order for reuse. Check effective expiry in every read and write.

Local and reused files start ready. Links move pending → ready or failed. Retrying failed entries increments generation in place. A replacement stages a candidate separately and swaps only on success under the original number and allowance. Preserve original on failure. Remove invalidates all generations. Compare generation, state and lifetime before publication. A valid pre-start import can finish after start. Cancel outstanding writes on cancellation or rejection. Erase source secrets on terminal outcome and request the URL again for retry.

Move folder to successor on whole reschedule, retaining numbers and recalculating expiry from new end + 90 days. For a single seat move transfer only its allowance rows, keep shared materials at source and use destination resources. On session merge preserve both sets of numbered copies and remap seats. Lock both sessions and invalidate old access. Cancellation/rejection replaces expiry with decision + 30 days. Seat departure revokes that seat link.

Detach removed references immediately. Daily sweep expired rows and abandoned writes, retry physical deletion only after locking the blob and confirming no remaining reference. Mark deleting before external I/O to prevent new references. Queue cleanup before parent cascades. Sum logical live sizes across stages, originals and copies for instance usage and only copies grouped by organizer for user usage. Track physical bytes separately for capacity.
