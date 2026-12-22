# Booking Attachments Research

## Booking creation and identity

**Decision.** Extend the existing Zod booking question configuration and use an optional attachment submission envelope on the web booking request. Finalize attachments in the booking persistence transaction; claim staging once per attempt and copy that claim to each committed occurrence under a unique occurrence/seat/source key. Key participant scope by persisted attendee or seat identity. Verify booking and seat together on every access. Use a purpose-bound one-time email challenge for reuse, bound to the destination attempt or attendee and canonical attendee email.

**Rationale.** `packages/features/bookings/lib/handleNewBooking/createBooking.ts` persists a fresh booking, while `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts` handles an existing session and `packages/features/bookings/lib/service/RecurringBookingService.ts` coordinates occurrences. `RegularBookingService.ts` branches into payment after creation. `packages/features/auth/lib/verifyEmail.ts` and `verifyCodeUnAuthenticated.ts` establish email delivery and verification patterns, but their email-only verification does not bind a reuse authorization to a destination. Reuse and pending import retries need persisted intent identity.

**Alternatives considered.** Payment success as a snapshot hook leaves paid and pending bookings without their resources. A raw booking number or typed email provides insufficient proof for reuse.

## Storage, streaming and lifecycle

**Decision.** Store metadata and a bounded sequence of byte chunks in PostgreSQL for built-in storage, with a private S3-compatible adapter for deployments opting into external storage. Plan to use the AWS SDK S3 client for signing and object operations, subject to repository dependency approval during implementation. Use fresh objects for copies and replacements. Track incomplete writes and cleanup work durably. Stream both uploads and retrieval. Serve Open from an operator-configured cookieless, separate origin via capability exchange and sandboxed delivery. Preserve original bytes and media type; use attachment disposition for Download and for content the browser cannot safely render inline.

**Rationale.** The repo has no shared S3 storage adapter. PostgreSQL already serves all app replicas and workers, including deployments without a shared persistent filesystem. Chunking avoids buffering complete objects in application memory; private S3 lets operators separate byte capacity from PostgreSQL. Separate objects give each snapshot independent retention and clear byte accounting.

**Alternatives considered.** Local disk needs a shared persistent volume. A publicly readable bucket defeats participant authorization. Hand-coded S3 signing adds maintenance overhead. Shared immutable blobs with reference counts could save space but complicate lifecycle and admin accounting.

## Remote sources

**Decision.** Build provider URL normalization for Google Drive, Dropbox, OneDrive and Box, with ordinary direct URL support, around an import-only transport policy. Use `packages/lib/ssrfProtection.ts` as the webhook baseline and independently enforce authorized destinations at every hop, including provider rewrites. Limit schemes to HTTP(S), deny infrastructure metadata destinations, require explicit operator approval for private destinations, validate the resolved connection address, keep TLS identity checks, bound redirects, and fail closed on destination validation failures. Apply one 60-second deadline across resolution and streaming. Enforce the configured cap on actual stored bytes. Derive a sanitized filename from the response or final path. Retain only a safe failure category and remote status when available.

**Rationale.** The shared webhook policy permits broad private access in self-hosted settings and does not supply all protections needed for fetching attendee-submitted URLs. Tasker logs job payloads. Persist source URLs in restricted encrypted records until terminal processing and enqueue opaque IDs. Record hostname, duration and outcome without URL credentials.

**Alternatives considered.** Passing provider URLs directly to an auto-following fetch cannot enforce per-hop policy. Provider OAuth grants are unnecessary for links with direct-download access.

## Worker deadlines and communication

**Decision.** Use `packages/features/tasker/` for durable recovery, with an always-running deadline-aware worker lane that wakes promptly for committed work and due email deadlines. Persist the first notification intent and deadline at creation, release via an atomic gate when all relevant imports finish or at 90 seconds, and use idempotency keys for retries. Use daily cron with the existing authenticated cron convention for abandonment, retention, and deletion reconciliation.

**Rationale.** `apps/web/app/api/tasks/cron/route.ts` has minute-based polling, and task dispatch can retry. Polling alone cannot guarantee the email deadline. Leases and version checks keep stale workers from publishing over a newer replacement, expiry or deletion. The deadline is for release to the mail transport; delivery depends on the transport.

**Alternatives considered.** Holding the booking request open would add unpredictable booking latency. A single in-process timer would lose work on restart.

## Delivery, operations and metrics

**Decision.** Build recipient-specific projections at `BookingEmailSmsHandler.ts` and its tasker service. Cover requested and awaiting-payment communications as well as scheduled/rescheduled flows. Use shared resource metadata for shared calendar and conference descriptions before `EventManager.ts` fans out. Require an explicit booking attachment scope and signing secret in `packages/features/webhooks/lib/service/BookingWebhookService.ts` and subscription settings. Publish post-commit ready-set changes and recheck access on Open. Use the existing admin user settings and admin tRPC router for metadata-limited accounting and deletion. Extend booking audit actions and use internal aggregate queries plus structured import metrics.

**Rationale.** Notification and webhook channels can have different audiences from the booking page. Independent projections protect seat-private files. Counts for active resource users and question adopters support SC-001. Interview follow-ups and support-thread comparisons require external launch reporting for SC-002 and SC-003.

**Alternatives considered.** A booking-wide payload reused for all recipients exposes private metadata. Giving admins participant permission solely for cleanup conflicts with the storage requirement.

## Rollout and time boundaries

**Decision.** Use the existing feature flag configuration under `packages/features/flags/config.ts` for designated beta enablement and a release-controlled default flip, with an explicit operator disable override. Use database UTC timestamps and the current committed booking schedule. An attendee may mutate before start, including on bookings awaiting payment or confirmation. Cancelled or rejected bookings permit authorized reads until retention ends and reject new attendee mutations. Move files with the appropriate booking or seat on reschedule and keep their numbers.

**Rationale.** A release-controlled default keeps local clocks from enabling an unshipped feature. Using persistence time for policy avoids client-clock and reschedule discrepancies.

**Alternatives considered.** Calendar-date-only enablement could activate older or unprepared deployments. Creating new numbers on reschedule breaks previously delivered links.
