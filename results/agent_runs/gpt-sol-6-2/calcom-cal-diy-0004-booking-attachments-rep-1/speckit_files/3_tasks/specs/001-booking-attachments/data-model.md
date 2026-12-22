# Data model — Booking Attachments

| Entity | Fields and relationships |
|---|---|
| Attachment question | One optional variant in an event type's booking field configuration. Stable field key, label, required, maximum 1–5 (default 3), allow links (default true). Snapshot policy on booking or seat submission for later edits. |
| Stored object | Opaque object ID, backend, private key or ordered PostgreSQL chunks, total size and lifecycle timestamps. Immutable bytes, with one independently collectible object per attachment, resource or stage. |
| Booking flow and stage | Opaque flow credential scoped to event type and booking attempt. Stage ID, flow ID, object ID, sanitized display name, reported media type, byte count, created/expiry times and optional consuming submission ID. |
| Booking attachment | Booking ID, nullable seat ID, owner attendee identity for attendee files, uploader name/email snapshot, source (upload, link, reuse or resource), numeric sequence rendered with an F- prefix, display name, size, reported media type, object ID and state. Keep revision, failure code, and timestamps. Store pending link work separately with encrypted URL and bounded retention. |
| Event type resource | Event type ID, owner identity, display name, reported media type, byte count, object ID and timestamps. Up to five current resources. Booking copies retain credited owner and source information even after original deletion. |
| Booking lifecycle | Retention anchor derived from current end time or explicit cancelled/rejected timestamp. Existing rows may lack attachment policy and attachments. |
| Reuse challenge | Source number, destination booking/seat, destination actor binding, normalized email, code digest, expiry, attempts and consumption state. |
| Subscriber grant | Opaque token digest, subscription ID, booking/attachment ID, scope and revocation state. Check current subscription authorization on retrieval. |
| Activity and delivery work | Booking and attachment number, action, actor and timestamp. Outbox items carry idempotency key, revision, schedule/deadline and retry state. First-email intent has one effective first send per existing recipient/message flow. |

Use a database sequence with a unique index across booking attachments. Gaps are allowed. Index booking/seat lists, stage expiry, coarse organizer usage, object deletion work and audit lookup. Use batched projections and paginate operator inventory. Treat file number as a reference across surfaces.

## Validation and transitions

- Validate extension case-insensitively and enforce the same configured byte limit at all ingresses. Preserve raw bytes and reported media type. Sanitize names for display and response headers. Use a separate safe viewing classification.
- A stage is claimable until its 24-hour expiry and can transition once to claimed. Commit the claim with the booking, its seat and any recurring copies. A failed transaction keeps the stage claimable. Retried request IDs resolve to the prior committed result.
- A link entry begins pending, then becomes ready or failed. Pending and failed entries occupy a slot. A retry advances the revision. Use conditional commits on current revision and visibility so late workers cannot revive removed or superseded entries.
- A replacement may use an upload or link when allowed. Keep the existing ready object available during replacement and on failure. On success, atomically swap the object under the same number and queue old-byte deletion. Confirm mutation eligibility at acceptance and again before publication against current lifecycle and revision.
- Serialize changes against the destination booking/seat policy and resource edits against the event type. Enforce the attendee limit within that transaction. Resources are outside the question count. Preserve numbers on reschedule and recalculate eligibility and retention against the new booking timing.
- Logical deletion revokes access immediately and updates usage. Cancel pending work using revision checks, audit the deletion and retry physical deletion durably. Daily expiry evaluates stage creation + 24 hours, booking end + 90 days or cancellation/rejection + 30 days. Event originals remain until owner removal.
