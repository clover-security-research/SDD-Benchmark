# Phase 0 research

## Where to attach routing information

**Decision** — Pass an explicit booking context from BookingEmailAndSmsTaskService through packages/emails/email-manager.ts to a shared final payload decorator in templates/_base-email.ts. Apply it before test capture and transport. Cover reminder cron and workflow sends that bypass this path at their final payload boundary. Persist Message-ID before sending.

**Rationale** — Templates vary by role and lifecycle. Booking.id provides a unique numeric suffix while uid and BookingSeat.referenceUid serve different access scopes. Resolve the current policy at send time.

**Alternatives considered** — Decorating all Nodemailer traffic affects unrelated mail. Template-by-template tokens drift across seats and retries.

## Trust and access

**Decision** — Separate delivery authentication, route lookup and mailbox verification. Use single-use challenges to the stored mailbox with an explicit POST to approve the exact pending content. Treat authenticated owner panel posts as verified. Match VerifiedEmail by userId only.

**Rationale** — Forwarded identifiers, reported authentication headers and team addresses cannot establish owner authority. The public bookings-single-view.getServerSideProps.tsx resolves seat context for rendering. Conversation needs fresh access checks independent of page rendering.

**Alternatives considered** — A From match or shared booking URL alone cannot identify a private seat. Mandatory account creation excludes guests.

## Booking actions

**Decision** — Extract the decision orchestration from packages/trpc/server/routers/viewer/bookings/confirm.handler.ts into a shared feature service, retaining handleConfirmation and decline side effects. Use BookingCancelService in packages/features/bookings/lib/handleCancelBooking.ts with canonical actor and validated scope.

**Rationale** — Missing seatReferenceUid can enter whole-booking cancellation. Existing decision entry points support broader authorization and series operations than replies permit.

**Alternatives considered** — Direct status writes skip payment and calendar behavior. Fabricating a tRPC session bypasses identity boundaries.

## Parsing and durable execution

**Decision** — Use existing Next.js Node handlers and FormData for hosted adapters. Propose mailparser for streaming raw MIME and HTML conversion after dependency review. Discard attachment streams. Use PostgreSQL transactions and Tasker with a scheduled recovery scan.

**Rationale** — No direct MIME parser was found in the workspace lockfile. The internal tasker works without a hosted queue and task-processor.ts can log payloads, so jobs carry IDs only. Delivery identifiers change across providers.

**Alternatives considered** — Parsing MIME with regex loses nested parts. Synchronous fan-out risks the acknowledgement deadline. Queue retries alone cannot deduplicate SMTP or payment effects. SMTP acceptance followed by a crash is uncertain, so require reconciliation before resending. Missing original IDs also limit perfect duplicate detection. Validate these limits during beta.

All planning choices are resolved. Dependency and schema review belong to implementation.
