# Phase 1 data model

Proposed additive Prisma models in packages/prisma/schema.prisma and a reviewed PostgreSQL migration. Use server UTC timestamps, foreign keys and explicit field selections. No eager booking backfill.

| Record | Fields and invariants |
| --- | --- |
| User, EventType | Each gains bookingRepliesEnabled default true. Missing event type uses the owner setting. Missing owner fails closed. Existing seatsShowAttendees must be explicitly true to expose peers. |
| Booking | Nullable unique replyToken generated with 192 random bits encoded as lowercase hex. Conditional update then reread handles concurrent sends. Booking.id identifies one thread, including all seats on that booking. Keep old tokens reserved when disabled. |
| MailReference | Unique canonical message ID, direction, bookingId when matched, original receipt key, content digest, createdAt. Index bookingId. Index a fallback digest over original From, Date, subject and normalized new text plus attachment count for copies missing ID. Keep unmatched tombstones without content. |
| Delivery | One per trusted attempt with source, receivedAt, envelope/header addresses, subject, authentication summary, nullable reference and booking, match method, status, attempts, sanitized reason. Index receivedAt and source/time. Delete after 30 days in daily batches. |
| InboundWork | Unique canonical key, restricted normalized headers/text, count, dueAt, leaseUntil, retry count and stage. Index stage/dueAt. Purge payload on terminal processing. Duplicate deliveries link to the original and never restart it. |
| ConversationEntry | bookingId, id, createdAt, channel, unique source key (mail or host-scoped client UUID), nullable original Message-ID, role, address, display name, user/attendee/seat association, text, attachment count, audience (participants or owner only), optional attempt and outcome. Index bookingId/createdAt/id. Count and paginate after authorization. |
| ReplyAttempt | Unique inbound reference, bookingId, claimed address, verified actor and seat if any, keyword, reason, receivedAt, outcome, decidedAt, EMAIL_REPLY origin and stable operation ID. Append transitions to host-restricted history through packages/features/booking-audit. Preserve failures even without a visible entry. |
| Verification | Unique digest of random single-use token, purpose, attempt or view scope, booking, actor, seat, expiry and consumedAt. Bind command and reason immutably. Expire after 15 minutes, consume atomically, never log raw tokens. |
| RelayDay | Composite bookingId and UTC receipt date, count 0–50. Reserve once per new relayable entry by conditional increment in the entry transaction. |
| Effect | Unique operation/step/recipient key, destination association, outbound Message-ID or external operation key, state, lease, attempts, dueAt and safe result code. Index state/dueAt. Include private notices separately from relay work. |

## Lifecycle

- Trusted receipt transitions from queued to processed, ignored (including duplicate or automatic), or failed. Retry transient errors after 10, 30 and 90 seconds. Acquire leases atomically. Reclaim expired work only after checking committed effects.
- Attempt progresses from requested to denied, awaiting proof, expired, in progress, succeeded or failed. Lock and compare current booking or seat state against expected state before mutation. Record the winning operation with the state transition. Separate new requests against completed state fail privately.
- Commit entry, quota decision and effect intents together. One successful action produces one attributed system entry. Unauthorized text yields a message with a separate private failure. Awaiting proof holds eligible commands out of relay. On expiry record failure and send generic guidance.
- Effects progress from pending to sending to accepted, known failure or uncertain. Reconcile uncertain outcomes before resuming. Persist only a minimal durable key after completion. Cascade booking-owned conversation data on booking deletion and null operational references. Preserve aggregate counters without personal data.
