# Phase 0 research

## Booking boundary

**Decision** Use the Prisma transaction in packages/features/bookings/lib/handleNewBooking/createBooking.ts and the locked path in handleSeats/create/createNewSeat.ts. Resolve a submission once per recurring series and give each committed occurrence a separate copy. Keep submission handles outside generic answers.

**Rationale** RegularBookingService branches into seat handling before normal creation. Generic responses propagate into downstream messages. Reschedules may create successor rows.

**Alternatives considered** A success-page upload loses unpaid bookings. A single post-create hook risks partial publication and misses seat joins.

## Private storage and viewing

**Decision** Use bounded PostgreSQL byte chunks by default and an optional private S3-compatible adapter. Plan approval for an S3 client before implementation. Share immutable bytes with independent logical references. Serve authenticated streams with restrictive sandbox headers.

**Rationale** PostgreSQL already runs on each installation. Sharing avoids remote copies inside transactions. A sandbox without same-origin or scripts isolates active SVG and mislabeled HTML.

**Alternatives considered** Local disk needs shared persistent volumes across replicas. Public bucket URLs bypass revocation. Whole-file Prisma reads multiply memory use.

## Fetch and deadlines

**Decision** Use packages/lib/ssrfProtection.ts and the webhook deployment policy on every hop. Persist jobs with booking writes, wake workers immediately and run a continuous due-job loop plus tasker recovery.

**Rationale** packages/features/tasker/internal-tasker.ts depends on scheduled processing. Cron alone cannot guarantee prompt imports or email release. Follow the authenticated apps/web/app/api/cron/calendar-subscriptions-cleanup/route.ts pattern for daily deletion.

**Alternatives considered** Automatic redirects bypass destination checks. Waiting inside booking requests ties remote latency to confirmation.

## Identity and policy choices

**Decision** Use Booking.uid for ordinary bookings and BookingSeat.referenceUid for seat contributors. Resolve organizer and Host assignments separately. For ownerless team events require an explicit single resource owner designated by team ownership authority before configuration. Use 25 × 1024² bytes as the default cap.

**Rationale** EventType.owner is nullable. Editing permission alone cannot establish ownership. Typed email matching is an explicit reuse exception with impersonation risk.

**Alternatives considered** Granting every team editor access broadens privileges. Verified-email reuse would change the specified workflow.
