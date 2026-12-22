# Meeting Polls Research Decisions

## Booking persistence and capacity

- **Decision.** Thread a server-only poll context and caller-owned transaction into the booking persistence path in `packages/features/bookings/lib/handleNewBooking/createBooking.ts`. Reuse `RegularBookingService.ts` for owner configuration and booking behavior, with poll-only bypass of availability, event scheduling limits, approval and payment. Resolve provider configuration from owner-owned references and handle disconnected providers using existing booking fallback rules. Atomically write accepted booking, poll result or claim, and durable delivery intent. Use the booking's unique idempotency key for group finalization and a distinct key for each claim generation. Dispatch regular calendar, conference, email and webhook effects after commit with deduplicated delivery and retries.
- **Rationale.** Existing booking behavior carries owner configuration and integrations, while a separate transaction for poll state could leave duplicate or orphan bookings. External calls inside the transaction increase claim latency and cannot roll back with PostgreSQL.
- **Alternatives considered.** A synthetic event type per poll would couple poll lifetime to public scheduling. Calling the public booking endpoint would separate booking persistence from capacity enforcement.
- **Decision.** Follow the row-lock precedent in `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`. Claims take a shared poll lock plus exclusive participant and slot locks in that order. Settings changes, close, deletion and finalization take an exclusive poll lock. Serialize quota admission per owner and participant admission per poll. Check active retry before new-claim eligibility, then recheck current permissions, wall clock, and both limits after locks. Capacity counts accepted active bookings. Reconcile claim cancellation in the ordinary booking cancellation path, with the same lock order and atomic persistence.
- **Rationale.** Different slots contend on the participant only when required. Exclusive poll changes cannot pass a claim or save in flight. No provider I/O is needed while locks are held.
- **Alternatives considered.** A single exclusive lock for every claim is simpler but serializes unrelated claims. Counting without locks permits write skew.

## Deadlines and delivery

- **Decision.** Reuse `packages/features/tasker/` and `apps/web/app/api/tasks/cron/route.ts`. Key scheduled reminder and close/finalize tasks by poll and deadline revision. Reread current settings and state under the mutation lock. Rank current answers by Yes count, UTC start and ID for deterministic equal starts. Keep failed auto-finalization retryable and the response window expired.
- **Rationale.** Task execution can lag or retry. Time predicates still close admissions at the exact deadline. Opaque IDs in task payloads avoid personal data in task creation logs.
- **Alternatives considered.** Request-time finalization would depend on traffic and make GET requests change state.

## Guest identity and visibility

- **Decision.** Use atomic first-time insertion for open-access group votes. An email collision takes the generic recovery path. Claims require proof before booking. Match authenticated accounts using persisted verified email. Use hashed, expiring, poll-and-row-scoped grants, generic email recovery and secure HttpOnly browser sessions. In embeds use a partitioned secure session where supported with a top-level proof flow as fallback. Lookup the current role, policy and access version on each operation. Require proof of a changed address before it can recover or access a reassigned row.
- **Rationale.** Address entry is sufficient for collecting a first open-access vote, while retrieving an existing row or creating a booking requires proof. Shared server projections prevent participant and embed responses from inheriting organizer metadata.
- **Alternatives considered.** Cookie-only identity would fail across devices. Long-lived self-contained role claims would keep permissions after demotion. Client-side masking would expose the underlying data.

## Web integration and configuration

- **Decision.** Add a static route beside `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/[status]/page.tsx`, link from `apps/web/modules/bookings/views/bookings-view.tsx` and add the event-type action in `apps/web/modules/event-types/components/EventType.tsx`. Reuse the web workspace's QR dependency and `WithEmbedSSR`. Resolve discovery eligibility in `apps/web/server/lib/[user]/getServerSideProps.ts` and render a sibling CTA in `apps/web/modules/users/views/users-public-view.tsx`. Preserve card visibility when the single-event redirect would hide an eligible poll. Rank by publication time with ID as tie-breaker. Reuse `packages/features/flags/config.ts` and admin flag controls with separate validated instance limits and destination policy settings.
- **Rationale.** These surfaces already own organizer navigation, public event display, embedding and feature control. Live eligibility keeps discovery current after edits and deadlines.
- **Alternatives considered.** A public poll index would change discovery scope. A cached event-type pointer would require invalidation across all state changes.

## Calendar prefill

- **Decision.** Reuse the `ical.js` parsing approach in `packages/app-store/ics-feedcalendar/lib/CalendarService.ts` behind a transient, bounded adapter. Handle recurring events, exceptions, time zones and busy transparency over the proposed time range. Use `packages/features/busyTimes/services/getBusyTimes.ts` for connected-calendar reads scoped to the participant; organizer reads separately use owner calendar conflict details. Use half-open intervals for overlap.
- **Rationale.** The existing calendar service has provider parsing behavior, while subscription fetches require separate destination controls and privacy-safe diagnostics.
- **Alternatives considered.** Reusing the credentialed feed fetch directly would bypass the required lookup bounds and destination checks.
- **Decision.** Convert webcal to HTTPS, require policy approval on every redirect, and build on the address classification in `packages/lib/ssrfProtection.ts`. Bind connections to validated destinations with TLS identity checks. Default to public HTTPS and allow internal destinations only by explicit instance policy scoped to host, port and permitted addresses. Block sensitive infrastructure destinations. Bound redirect count, decoded bytes and elapsed time across fetching and cancellable parsing. Log hostname, outcome, latency and byte count only.
- **Rationale.** Internal services need explicit authorization, and destination policy must hold throughout the request. Subscription paths and query strings can carry credentials.
- **Alternatives considered.** Automatic redirects or preflight-only validation cannot enforce the policy at connection time.

## Audit and reporting

- **Decision.** Extend the existing booking audit source context and webhook payload with optional poll ID. Attribute booking creates to the owner and unclaims to the guest. Record the actual delegate or automation in poll management activity. Use aggregate domain counters and timers for weekly creation, source share, median finalize latency, calendar checks, duplicate attempts and peak claim attempts per minute. Measure stored duplicate polls separately for SC-002. Log outcome codes and opaque IDs.
- **Rationale.** Existing consumers keep their booking events, and usage reporting needs no participant or feed credentials. Track case-insensitive collisions in aggregate even though storage prevents duplicate rows.
- **Alternatives considered.** The integration analytics payload in `packages/features/tasker/tasks/analytics/schema.ts` requires contact information unrelated to these reports.
