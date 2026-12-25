# Booking Replies data model

Proposed PostgreSQL records managed by Prisma. Use UTC timestamps and server-generated IDs. Repositories select only fields needed by services.

| Record | Fields, relationships and constraints |
|---|---|
| User, EventType | Each gains bookingRepliesEnabled default true. Keep seatsShowAttendees default false. Deployment domain, flag, guide selection and credentials live in server configuration. |
| Booking | Nullable unique replyToken. Encode 10 random bytes as 16 lowercase base32 characters [a-z2-7]. Retry unique collisions and conditionally set only when null, rereading the winner. Never rotate by seat or send. |
| InboundReceipt | One per delivery with source, receivedAt, sender, To/Cc, subject, auth reports, nullable bookingId (set null on deletion), route method, operation ID, status and safe error code. Index receivedAt descending. Delete after 30 days. |
| ReplyOperation | Unique dedup key, channel, first receipt time, booking, claimed role/address, attendee and seat binding, command, status, expiry and single-use continuation digest. Keep minimal replay tombstones independent of diagnostic expiry. Purge temporary normalized content after processing or terminal failure. |
| MailReference | Indexed normalized Message-ID, direction, booking and operation, unique per booking and ID. Store incoming and outgoing references including relays. Multiple booking matches are ambiguous. Cascade with booking. |
| ConversationEntry | Unique operation, booking FK cascade, createdAt, role, claimed name/address, nullable attendee FK set null, audience (host or participants), plain text, truncated flag, omitted count, mail reference, command/result and deliveryLimited. Index booking, createdAt, id. Remove pending content on booking deletion too. |
| RelayDay | Unique booking and UTC acceptance date, count constrained to 0–50. Increment conditionally under row lock once per eligible message including host-only messages. Save excess entries with deliveryLimited and no relay work. |
| ReplyEffect | Unique operation, effect kind and target (recipient, seat or external resource), state, attempt, nextDue, lease expiry, stable outbound ID, external receipt and error code. Index state and nextDue. Discard private payloads after use. |
| BookingAudit | Extend typed source/action and actor handling for email requests and outcomes. Correlate by operationId and bookingUid, retaining claimed sender separately from verified actor, command, time and result. No message body or capability. Deduplicate by operation and outcome stage. |
| Hourly aggregates | UTC bucket, source, route and outcome with counts. Write once per committed event. Keep booking-level first reply and successful action attribution for cohort reports. No addresses or tokens in metric dimensions. |

## Consistency and transitions

- Authenticate each source before deduplication. Use normalized original Message-ID and canonical sender across providers, with a source-independent digest of stable original headers, sender, subject and normalized new content when ID is absent. Preserve original Date in adapters. Identical ID-less mail can be indistinguishable. Treat conflicting reuse as a diagnostic failure without replay. Web retries reuse an actor- and booking-scoped request UUID.
- Receipt moves from queued to processed, ignored or failed. Duplicate receipts link to the original operation and are ignored. One transaction creates the operation and due work. Workers claim due rows with SKIP LOCKED and expiring leases. Retry definite transient failures three times per effect. Reclaim abandoned processing, reconcile interrupted external sends before replay.
- Matched commands progress from requested to awaiting authority, denied, invalid or succeeded. Expired or superseded requests close without mutation. Lock booking then applicable seat, recheck authorization and state, consume continuation once, commit transition, history, successful action entry and effect intents together. Distinct commands observe the winning state. Never repeat an external call with uncertain outcome without reconciliation or downstream idempotency.
- Commit message, quota allocation and recipient intents together. Snapshot eligible targets at acceptance, recheck membership before sending and never expand to later joiners during retry. Suppress revoked targets. Apply audience and current access predicates before pagination and counting. History projections enforce the same privacy.
