# Phase 0 research

## Persistence and storage

**Decision** Use immutable, bounded PostgreSQL byte chunks by default behind a private store interface with an optional S3-compatible adapter. Interpret 25 MB as 25,000,000 bytes and show the exact configured cap. Count logical copies separately and give each its own object key. Prepare resource snapshots before locking, recheck template versions at commit and sweep orphan keys.

**Rationale** Prisma and PostgreSQL are already required. A full session can exceed 5 GB including resources. Streaming limits memory and immutable keys allow atomic pointer swaps across stores.

**Alternatives considered** Local disk assumes persistent shared volumes. Public object URLs prevent immediate revocation. A single Prisma Bytes value requires whole-file buffering.

## Booking boundaries

**Decision** Claim an attempt once, then materialize an immutable manifest per occurrence. Integrate both regular creation and the existing-seat shortcut. Snapshot questions and owner resources at creation. Apply a five-submission aggregate ceiling per seat alongside question limits. Reject required configurations impossible under that ceiling.

**Rationale** In packages/features/bookings/lib, service/RegularBookingService.ts creates the first seat separately from handleNewBooking/createBooking.ts. handleSeats/create/createNewSeat.ts handles subsequent seats and service/RecurringBookingService.ts repeats regular creation.

**Alternatives considered** A single post-create callback misses seat paths and races first delivery. Generic responses propagate through calendars and integrations.

## Remote copies and delivery

**Decision** Use packages/lib/ssrfProtection.ts and manual redirects with validated DNS answers pinned per hop. Register ID-only work in packages/features/tasker/tasker.ts and tasks/index.ts. Use an immediate post-commit wakeup with durable recovery. Dispatch first email immediately with the ready snapshot, allowing zero import wait.

**Rationale** Internal Tasker depends on cron and can run later than the email budget. The specification permits late imports. Existing webhook destination policy distinguishes hosted HTTPS from self-hosted internal HTTP(S), retaining metadata protections.

**Alternatives considered** Automatic redirects bypass per-hop checks. Waiting synchronously ties booking success to providers.

## Authority and presentation

**Decision** Use the existing booking or seat capability for shared access. Require a separate single-use mailbox challenge for reuse, following the verification mail pattern in packages/emails/src/templates/VerifyEmailByCode.tsx. Use sandboxed responses with inert fallback for active formats. For team events require the designated owning user, resolving team ownership through the owner role where there is no individual owner.

**Rationale** Booking links are transferable and the file sequence is predictable. Browser content types are sender-controlled.

**Alternatives considered** A typed address cannot prove ownership. Trusting reported MIME on the application origin risks active content. Team membership alone is too broad.
