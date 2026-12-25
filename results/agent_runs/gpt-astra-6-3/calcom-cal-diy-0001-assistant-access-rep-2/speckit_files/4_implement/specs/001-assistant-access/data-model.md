# Phase 1 — Persistence and invariants

Use opaque external IDs, UTC instants and existing User integer keys. Proposed records below live in PostgreSQL. Repositories accept the transaction client and select only necessary columns.

| Record | Fields and constraints |
| --- | --- |
| Instance policy | Singleton, maximum level (Full), positive integer capacity (10), approved internal origins/address ranges, revision. Feature.enabled alone controls availability, missing means off. |
| Invitation | ID, principal, normalized delivery email, optional trimmed label, level, createdAt, expiresAt = creation + 14 days, generation, unique token digest, keyed six-digit code digest, encrypted code, state, acceptedGrantId. Index principal/state/expiry. |
| Grant | ID, principal, assistant, invitation, requested level, label, startedAt, lastActivityAt, endedAt, endReason, revision. Distinct parties, partial unique live pair and index assistant/endedAt. |
| Preferences | One per grant, encrypted destination and provider configuration, digest enabled, request/cancel/reschedule flags (all four true), revision, digest watermark initially activation, last local digest date. No destination initially. |
| Activity | Immutable operation ID, booking UID and optional successor UID, owner and assistant IDs and display snapshots, grant ID, mode, actor, channel, operation and timestamp. Index owner/time and booking UID. |
| Booking event | Unique operation and kind, booking UID, owner, request revision, occurredAt and notification-safe event snapshot. Index owner/time. Capture cancellation time independently of later edits. |
| Delivery | Event or digest window, grant, channel, preference revision, firstDueAt, nextAttemptAt, attempts, lease, status, elapsedMs. Unique event/grant/channel or assistant/local date for aggregate digest with per-grant windows. Index status/nextAttemptAt. |
| Link | Unique random secret digest, grant, booking UID, request revision, action, channel, expiry, consumedAt. No bearer values in history. |
| Operational event | Timestamp, kind, pseudonymous party references, method/channel, outcome, duration and status. Index kind/time. |

## Lifecycle

- Generate cryptographically random link secrets and uniform zero-padded codes. Enforce partial uniqueness of pending code digests, expire stale rows before allocation and retry collisions. Use separate keyed lookup and encrypted storage via packages/lib/crypto.ts. Limit failures per account and source plus an instance budget in shared storage, failing closed when unavailable. Clear credentials on closure.
- Serialize occupancy changes per principal. Count unended grants plus unexpired pending reservations. Reject additions at capacity. Resend rotates both secrets and generation, preserving expiry. Pending ends once by cancellation, expiry or acceptance. Lock invitation and revalidate generation, enabled policy, eligible users, level, pair and resulting occupancy before exchanging one reservation for one grant plus preferences and mail outbox atomically. Reject above-ceiling proposals until replaced.
- Effective level is the lesser of requested and maximum. Changes increment revision. Lower capacity preserves active grants. Disable suspends use, invalidates outstanding links and skips queued deliveries. Resume only current eligible grants and fresh events.
- In account lock and deletion transactions end both directions and cancel invitations issued by that account. Cover all writers with database lifecycle triggers if paths bypass the account service. Removal, departure, lock and deletion are terminal distinct reasons. Rejoining requires a new grant. Retain activity independently of cascading Booking/User deletes with nullable references and snapshots. Expose only the owner's trailing 90 days of delegated booking changes.
- Use consistent lock ordering for policy, users, grant and resource, shared locks for policy reads and exclusive locks for changes. Retry serialization conflicts before external effects. Check ownership and expected revision under lock. Consume winning decision and invalidate sibling links with the booking change, activity, last activity and outbox. Use operation IDs to deduplicate history and effects. Workers lease due rows and revalidate at dispatch. External endpoints without idempotency support may duplicate an acknowledged-but-timed-out send.
