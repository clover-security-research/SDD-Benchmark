# Research: Meeting Polls

## Decisions

### 1. Put poll behavior in a feature module and expose it through split tRPC routers

**Decision**: Add `packages/features/meeting-polls` with services, repositories, and shared schemas. Put unauthenticated poll reads and participant actions under `publicViewer`, signed-in organizer actions under `viewer`, and instance controls under `viewer/admin`. Render organizer pages in the existing use-page wrapper and public poll pages in the booking-page wrapper.

**Rationale**: This matches Cal.diy's feature/service/repository separation and the existing public, viewer, and admin router boundaries. Authorization belongs in the relevant procedures and feature services, not layouts or repositories.

**Alternatives considered**: Putting all logic in one large tRPC router or Next.js route handlers was rejected because it would mix transport, persistence, and poll lifecycle policy. Creating a standalone app was rejected because polls depend on existing account, booking, email, and calendar behavior.

### 2. Persist poll domain state separately from bookings

**Decision**: Create feature-owned Poll, ProposedTime, Participant, Response, Comment, Claim, Activity, and instance settings records. Store times as UTC instants and convert only at display time. Normalize participant email addresses before lookup and enforce uniqueness per poll at the database boundary. Store only digests of participant and co-organizer link secrets.

**Rationale**: Poll responses and sign-up claims have lifecycles and privacy rules that are distinct from bookings. Separate records allow a poll to be edited, closed, duplicated, exported, and audited without treating every answer as a booking. Normalized unique email identity and hashed link tokens support the return/update and revocation requirements without exposing credentials.

**Alternatives considered**: Reusing Booking rows for votes was rejected because votes are not bookings and would pollute booking lists and side effects. Storing all poll data as one JSON field was rejected because it makes uniqueness, concurrent capacity enforcement, and querying/export difficult.

### 3. Create poll bookings through the existing booking lifecycle

**Decision**: Add a poll booking adapter/service that creates an accepted, no-payment booking through the regular booking service lifecycle, with owner as organizer, the selected attendees, and poll provenance in booking metadata. Reuse normal cancellation for unclaims. Ensure booking-created and booking-cancelled webhooks are emitted with poll provenance, including when a poll has no related event type; use owner-level webhook selection for eventType-less poll bookings.

**Rationale**: `RegularBookingService` and the existing cancellation service coordinate calendar sync, references, notification jobs, and webhooks. Directly inserting a Booking would omit those effects. Existing webhook selection has an event-type-oriented path, so owner-level handling must cover the poll case without inventing a fake event type.

**Alternatives considered**: Direct Prisma booking inserts were rejected because they bypass normal calendar, email, and webhook behavior. Requiring an event type for every poll was rejected because the spec permits standalone polls.

### 4. Make one poll finalization and sign-up claim atomic

**Decision**: Run poll state transitions, response/claim validation, and booking linkage in database transactions. Lock the poll/time and participant rows in a consistent order when accepting a claim; count active claims while holding those locks, create the booking and claim together, and roll back both if a limit is reached. Use a unique poll-to-finalized-booking relationship plus a conditional OPEN-to-FINALIZED transition to prevent duplicate group bookings. Retry bounded serialization/deadlock conflicts and return a clear retry or unavailable response.

**Rationale**: Concurrent requests must never oversubscribe a slot, exceed a participant's poll-wide limit, accept a claim after closure, or finalize the same poll twice. The row locks serialize only writes to the affected time and participant, while ordinary poll reads remain independent.

**Alternatives considered**: Checking capacity before a non-transactional insert was rejected because simultaneous requests can all observe the last place. A process-local lock was rejected because it does not coordinate multiple Cal.diy servers. A globally serialized claim queue was rejected as unnecessary for the stated scale and latency target.

### 5. Separate public poll identity from personal authorization

**Decision**: Use an unguessable but non-secret poll UID for the shareable poll path. Give each respondent a separate high-entropy personal token for returning to their row; co-organizer permission is attached to the participant and authorized through that participant's personal token. Persist token digests only, rotate/revoke the personal credential when role access changes, rate-limit failed token attempts, and avoid including tokens in analytics or third-party referrers.

**Rationale**: A public link must not grant edit rights to another participant's row or reveal management data. A personal link gives an account-free participant a durable capability while allowing an owner to revoke co-organizer access.

**Alternatives considered**: Treating the public poll UID as an edit credential was rejected because it would let anyone edit any response. Requiring an account for co-organizers or returning participants was rejected by the feature requirements.

### 6. Implement calendar subscription checking as bounded, ephemeral fetching

**Decision**: Add a dedicated server-side calendar-check service. Accept only HTTPS and normalized `webcal` URLs, reject URL credentials and unsupported ports, validate DNS and destination IPs before every request and redirect, pin the resolved destination for the request, and block loopback, link-local, multicast, unspecified, and known cloud metadata addresses. Permit private network destinations needed by self-hosted internal calendars. Enforce a 10-second total deadline and 5 MB streaming limit, parse with the existing `ical.js` dependency, return only busy/free suggestions, and discard the URL and body after the request. On parse/read errors, return an explanatory error and at most 300 characters of response preview.

**Rationale**: The repository's calendar subscription feature handles provider integrations and cached calendar events, not arbitrary URL-fed iCalendar data. Connected calendar busy-time logic already uses credential-scoped services and can be reused for signed-in users. The spec explicitly permits internal calendar URLs, so private network access is a deliberate behavior with an SSRF risk; validating every redirect and resolved address, blocking metadata/control addresses, restricting ports, and applying strict time/size bounds reduce that risk while preserving the required internal use case.

**Alternatives considered**: Storing or caching supplied URLs was rejected because the spec says they must not be retained. Routing arbitrary URLs through the existing OAuth subscription sync was rejected because it is not designed for anonymous, one-shot input. Blocking all private IPs was rejected because it would break the stated self-hosted internal-calendar use case. Unbounded platform `fetch` was rejected because it exposes the server to SSRF and resource exhaustion.

### 7. Store feature controls as typed instance settings

**Decision**: Add a singleton Meeting Polls settings record with `enabled`, `maxOpenPollsPerOwner`, `maxParticipantsPerPoll`, and `calendarChecksEnabled`. Seed/default new installs and GA upgrades to enabled, 50, 500, and enabled respectively. Expose changes through the admin router and apply limits in services before creating records or making calendar requests.

**Rationale**: Existing feature flags represent booleans and do not cover the two numeric instance limits. A typed settings record keeps configuration explicit and allows consistent enforcement across web and tRPC entry points.

**Alternatives considered**: Hard-coding the limits was rejected because administrators must configure them. Encoding numeric values in boolean feature flags was rejected because it is not type-safe or discoverable. Environment variables alone were rejected because the requirements call for administrator controls.

### 8. Use normal Cal.diy email and localization facilities

**Decision**: Implement poll-specific email templates under `packages/emails`, dispatch notices through the existing email/tasker infrastructure, and add user-facing strings to `packages/i18n/locales/en/common.json`. Keep booking confirmations and cancellations on the regular booking notification path.

**Rationale**: The repository already provides templates, translations, and asynchronous notification patterns. Reusing them keeps mail delivery and locale behavior consistent.

**Alternatives considered**: Sending mail directly from tRPC handlers was rejected because it couples request latency and delivery failure to user mutations. Hard-coded UI text was rejected by repository conventions.

## Repository Evidence

- `packages/features/bookings/lib/service/RegularBookingService.ts` and `packages/features/bookings/lib/handleNewBooking/createBooking.ts` own normal booking creation and its effects.
- `packages/features/bookings/lib/handleCancelBooking.ts` is the normal cancellation path; poll unclaims must use it.
- `packages/features/bookings/lib/handleConfirmation.ts` and the booking webhook handlers define existing booking notification behavior. Event-type-less poll bookings need explicit owner-scoped webhook selection.
- `packages/features/bookings/lib/handleNewBooking/createBooking.ts` persists booking metadata and `CreationSource`; poll provenance can be added in metadata without pretending the booking was created through a different API version.
- `packages/features/calendar-subscription/` implements provider subscription/cache/sync, not arbitrary URL fetching.
- `packages/features/busyTimes/services/getBusyTimes.ts` and `packages/trpc/server/routers/viewer/availability/calendarOverlay.handler.ts` provide credential-scoped busy times; the latter checks credentials belong to the viewer.
- `apps/web/app/(use-page-wrapper)/(main-nav)/bookings/` and `apps/web/app/(booking-page-wrapper)/[user]/[type]/` provide authenticated booking management and branded public booking route patterns.
- `packages/trpc/server/routers/{publicViewer,viewer}/` split unauthenticated and authenticated procedures; admin settings are under `viewer/admin`.
- `packages/emails/` contains mail templates, while booking notification jobs use feature tasker services.
- The constitution at `.specify/memory/constitution.md` contains placeholders only; repository engineering rules are in `AGENTS.md`.
