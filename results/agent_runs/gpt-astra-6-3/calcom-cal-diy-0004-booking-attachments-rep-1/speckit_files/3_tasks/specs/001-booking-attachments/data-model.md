# Attachment persistence and invariants

Extend packages/prisma/schema.prisma and migrations additively. Leave existing bookings empty. Use UTC instants, opaque random IDs and explicit Prisma selects excluding bytes and protected fields by default.

| Record | Fields and constraints |
|---|---|
| Question | Extend EventType.bookingFields JSON with stable key, attachments type, label, required, maxFiles integer 1–5 default 3 and allowLinks default true. Snapshot rules on booking. |
| Object | Random key, backend, byte count as bigint, original filename and reported type, creation time, state writing/sealed/deleting. Unique (key, ordinal) for private default chunks. Each live copy owns one sealed object. |
| Attempt and stage | Attempt digest, event, browser secret digest, expiry, claimed submission ID. Stage binds attempt, question, object, completion and expiry at creation +24h. Index expiry. Unique stage claim. |
| Submission | Unique attempt and idempotency key, input digest, attendee identity, protected manifest and occurrence destinations. Unique (submission, occurrence, item). Purge transient sources after fan-out or abandonment. |
| Resource | Event, owner user, version, object. Serialize template writes on event row, maximum five. Unique booking snapshot per (booking, source resource ID), independent of template deletion. |
| Scope | Booking ID, ordinary or stable seat key, current BookingSeat.id mapping, attendee identity, start/end, decision time and revision. Unique non-null scope key. Retain tombstone on seat deletion since BookingSeat cascades. Never convert detached seats to ordinary access. |
| Attachment | Scope, optional question, origin upload/link/reuse/resource, immutable contributor name/email, status, generation, object, nullable unique bigint number from noncycling PostgreSQL sequence, safe failure code, protected pending URL, timestamps. Index scope/question/status and retention deadline. Resources use booking scope without question. |
| Challenge | Mailbox, destination scope, requester digest, source number, hashed code, attempts, expiry and consumed time. Consume atomically after verification. |
| Dispatch and audit | Unique (scope, revision, effect, recipient), queued time, lease and completion for outbox. History records actor email, action, number, time and booking. Import attempts record generation, sanitized domain, status and elapsed milliseconds. |

## Transitions

- Stream into writing objects, seal only on validation. Lock attempt and booking/scope in consistent order. Verify event, browser, expiry, current rules and distinct stages before claiming. Replay identical requests with stored result, reject changed input. Publish booking, seat mapping, claims, ready copies, pending rows and effects atomically. Failed occurrences expose nothing. Fence abandoned or compensated bookings before dispatch.
- Serialize every admission on scope including retries and reuse. Count pending, failed and ready attendee rows per question and across a seat. Retry updates one failed row to pending with a fresh generation. Allocate F-number only at first ready commit. Gaps are valid. Replacement prepares a candidate separately, swaps only on success and preserves number. Old content survives candidate failure.
- Compare generation, scope state and presence under lock before worker publication. Allow initial imports to finish after start, recheck start for edits. Removal or cancellation invalidates outstanding work. Remove references immediately and retry object deletion durably. Expired or deleted records cannot be reused. Never reset sequence on purge.
- Move scope and update deadlines atomically on reschedule. For split sessions move only departing submissions, independently snapshot shared resources for a new destination. On merge retain destination resources once per source, preserve moved submission numbers. Revoke stale seat mappings. For cancellation/rejection freeze affected scope and retain ready files until decision +30 days, otherwise end +90 days. Check expiry on reads and sweep daily. Sweep unclaimed stages at 24h and unreferenced objects after active leases expire. Templates persist until owner deletion.
- Sum live sealed bytes across stages, resources and booking copies for instance usage, group booking copies by Booking.userId for organizer totals. Report configured capacity only when known. Reconcile physical cleanup separately.
