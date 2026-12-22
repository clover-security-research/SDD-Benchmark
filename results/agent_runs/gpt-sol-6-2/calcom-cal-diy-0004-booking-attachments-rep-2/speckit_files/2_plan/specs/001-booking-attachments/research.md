# Research decisions

## Storage and copy ownership

**Decision.** Use PostgreSQL for metadata and transactionally managed references to immutable blobs. The built-in adapter stores bounded binary chunks in PostgreSQL, so existing single-node and multi-replica deployments use their existing database. The optional S3 adapter stores private objects, with each blob recording its backend and opaque object key. Use an S3-compatible client as an implementation dependency subject to repository dependency review. Stream through the web application for uploads and reads. Publish references only after the entire payload is persisted and validated. Copies of resources, recurring files and reused files have independent metadata and retention and may point to the same immutable bytes.

**Rationale.** The default deployment requires no storage setup. Database-backed staging survives restarts and supports multiple web replicas. Immutable references let booking creation snapshot resources without network I/O in the booking transaction. Replacing a file swaps its reference and cannot change the bytes of previous copies.

**Alternatives considered.** A local directory would require persistent shared volumes in multi-replica deployments. Public objects or direct presigned delivery would bypass the application's current attachment authorization and response policy. Full physical duplication would add writes to each recurring occurrence and resource copy.

## Creation, concurrency and expiry

**Decision.** Claim staged uploads and insert resource snapshots, pending links and durable work in the same database transaction as each booking or seat insertion. Extend the existing booking write boundary using a transaction client. Use guarded claim updates, create-request idempotency, and a locked booking row to serialize edits and retention transitions. Use database-issued F-numbers from a non-recycling sequence. Retain a durable purge job for unreferenced bytes and use reserved upload rows to discover incomplete writes.

**Rationale.** A failed transaction rolls back claims and rows together. A retried request returns its prior result. The booking lock covers count checks even when the scope starts empty. Durable purge handles transient failures and allows cleanup to safely race with reuse and removal.

**Alternatives considered.** Post-create attaches can leave successful bookings without required files. Client counts and independently committed claim updates cannot enforce the concurrency requirements.

## Participant identity and delivery

**Decision.** Resolve actor and scope on the server using the existing booking and seat access paths and assignment data. Bind attendee edits to the attendee represented by their link or authenticated identity. Use an email challenge with single-use verification, bound to the target attendee and booking, for reuse. Keep file content behind a fresh authorization check and use a fixed inline allowlist of browser-viewable types with byte/type validation, download headers for all other cases, and an isolated, sandboxed content response. Keep subscriber links revocable and scoped to a single file and subscription.

**Rationale.** Guessable numbers and claimed email addresses carry no read authority. A booking or seat proof has a narrower scope than verified cross-booking ownership. Rechecking ACLs also covers later removals, reassignment and revoked subscriptions.

**Alternatives considered.** Bare F-numbers, typed emails and general-purpose booking tokens for subscribers grant wider access than the feature requires.

## Link imports and jobs

**Decision.** Use provider-specific download resolution for Google Drive, Dropbox, OneDrive and Box share URLs, followed by the same instance source policy used for direct URLs. Validate every destination and redirect, and connect only to the validated address with hostname and TLS verification. Reject private and special-use destinations by default and permit only narrowly scoped operator-defined internal services. Apply one 60-second wall-clock deadline across resolution, redirects and streaming, and enforce the byte limit during transfer. Persist only redacted source details in normal logs and UI; protect the original link in restricted job storage while retry remains available.

**Rationale.** A single destination gate provides consistent protection against unsafe outbound requests. Streaming caps protect worker memory and limit storage spent on failed imports. Durable jobs allow retries across process restarts.

**Alternatives considered.** Browser-side import would depend on source CORS behavior and the attendee's session; storing links alone would lose access after revocation.

## Communications, rollout and measurement

**Decision.** Project attachments per recipient for email and per audience for calendar; use their shared access intersection for group descriptions. Persist a first-email deadline at creation and release the existing initial email flow when all initial imports settle or the 90-second deadline arrives. Emit authorized, signed change events after committed mutations. Keep a beta gate through the repository feature system and schedule the GA default in the v6.4 release configuration. Measure active attachment configuration, bookings containing files, resource downloads and redacted import outcomes through existing reporting and audit seams.

**Rationale.** Durable timing keeps the wait bounded across retries and process restarts. Recipient projection protects seats through channels outside the Files card. Release configuration avoids activating the feature based on the local server clock.

**Alternatives considered.** A synchronous wait inside the create request delays booking confirmation. A shared notification payload can expose seat information. A staged rollout expressed only as date logic would lack instance-level control.

## Repository integration findings

- `RegularBookingService.ts` dispatches regular and seated bookings. `handleNewBooking/createBooking.ts` owns the regular transaction, and `handleSeats/create/createNewSeat.ts` already locks the booking for existing-slot joins. Recurring creation commits occurrences separately, so use one series claim with authorized per-occurrence copies.
- Booking webhook delivery spans legacy calls and `WebhookTaskerProducerService`. The legacy sender signs only when a secret exists. Require a signing secret for subscriptions that opt in to attachment delivery.
- The internal tasker has a minute cron entry at `apps/web/app/api/tasks/cron/route.ts`. Use it for durable retries and recovery. Enter the deadline path promptly after booking commit and use a deadline-capable worker for the 90-second wait.
- Reuse the rate-limited verification patterns in `packages/features/auth/lib/verifyEmail.ts` and the tRPC auth router, the flag registry in `packages/features/flags/config.ts`, and the booking audit action registry and producer. Use local reporting aggregates for operational and product metrics.
- Use the existing URL and IP validation primitives in `packages/lib/ssrfProtection.ts` where applicable. Attachment imports additionally require destination checks and connection binding for each hop.
