# Logical data model

Proposed Prisma additions use UTC timestamps and opaque internal IDs unless indicated. Keep Booking.id as the displayed number and slot key. Never group by event type, series or time alone.

| Record | Fields and invariants |
| --- | --- |
| Booking | Unique nullable replyToken. Generate 10 random bytes as 16 lowercase base32 characters at creation. On legacy enabled send, conditionally set only if null and reread the winner. Retry unique collisions. Preserve across updates and all seats. |
| User, EventType | bookingRepliesEnabled boolean default true on each. Resolve Booking.userId live. Missing owner fails closed. An absent event type has no event veto. |
| MailReference | Unique normalized RFC Message-ID, direction, bookingId, optional recipient/seat binding, timestamp. Index inbound and outbound parents for the booking lifetime. Reject conflicting ownership. |
| InboundDelivery | Provider, delivery ID, receivedAt, reported From, To/Cc, subject, reported checks, nullable bookingId, route, status, safe error code and original key. Index receivedAt with ID. Purge after 30 days, null booking link on deletion. |
| ReplyWork | Unique original key, normalized sender, routing evidence, bounded text, attachment count, truncated flag, bookingId if resolved, attempts, nextRunAt, lease expiry and state. Index due work. Clear temporary content after processing or challenge expiry. Retain minimal deduplication tombstones independent of diagnostic expiry. |
| Verification | Unique token digest, original key, booking, matched principal and seat, registered address, content digest, expiry (15 minutes), consumedAt. Atomic single use. |
| ConversationEntry | Booking, createdAt, ID, unique origin (mail key or panel submission ID), claimed name/address, role, verification, actor ID, attendee and seat identity snapshot, audience ceiling, text and optional successful action. Index (bookingId, createdAt, id). |
| CommandAttempt | Unique original key, booking, EMAIL_REPLY, reported address, nullable verified actor, scope, command, reason, time, outcome and safe cause. Awaiting proof → succeeded, denied, expired or failed. |
| RelayDay | Unique (bookingId, UTC date), allocated count 0–50. Reserve once per distinct eligible entry with conditional increment in the same transaction as recipient effects. |
| Effect | Unique (origin, effect kind, canonical recipient or action scope), stable provider key, status, attempts and receipt. Pending → claimed → sent, suppressed, retryable, uncertain or failed. |

Cascade booking-owned references, history, attempts, challenges, quotas and pending work on deletion. Never widen visibility when an attendee or seat disappears. Preserve immutable identity snapshots without retaining private link values. Keep only irreversible duplicate fingerprints after content deletion.

## Transaction boundaries

Authenticate before persistence. Record each delivery and claim the original atomically. Prefer original RFC Message-ID across providers, reject conflicting payload reuse, otherwise fingerprint canonical sender, original date, routing identifiers, normalized content and attachment metadata. Identical ID-less submissions can collapse. Duplicate receipts are ignored and reference the original outcome.

Commit work before queue notification. Lease due rows with conditional updates. Recover missed enqueue operations by cron. Retry transient failures after 1, 5 and 15 minutes, then mark failed. Terminal ignored includes automation and empty mail. Processed includes privately handled denials and queued verification. Track pending proof separately.

Serialize booking mutations across UI and mail with a shared conditional state or seat claim. Revalidate inside that boundary. Persist transition and effect intents together, mapping existing service side effects to stable keys. Resume only unfinished effects. Reconcile uncertain external calls against receipts or operator evidence before retry. Never rerun a whole action to repair a notification.

Snapshot the maximum permitted audience by stable principal and seat at receipt. Intersect with current access at every projection and send. Unverified host-only forwarding has a separate provisional restriction. On proof update the same entry within its original ceiling and exclude the already notified host. Permanently private entries never expand.
