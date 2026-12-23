# Meeting Polls Research

## Repository findings

- Cal.diy separates feature domain logic from web presentation. `agents/rules/architecture-vertical-slices.md` and `architecture-features-modules.md` place services and repositories in `packages/features/<domain>` and tRPC-aware UI in `apps/web/modules/<domain>`.
- tRPC viewer routers use small Zod schemas and lazy handler imports. Public procedures exist alongside authenticated procedures; authorization still belongs in the service boundary for link-based participants.
- `Booking` already has nullable `eventTypeId`, attendees, metadata, and booking lifecycle status, but it has no poll-origin relation. The normal booking path is `RegularBookingService` in `packages/features/bookings/lib/service/RegularBookingService.ts`; cancellation is handled by `packages/features/bookings/lib/handleCancelBooking.ts`.
- The normal booking creation flow coordinates calendar writes, notifications, and booking persistence. Poll bookings need an adapter into those existing effects while explicitly bypassing organizer availability for sign-up claims and payment for all poll bookings. Do not directly insert a final `Booking` row.
- Booking history and webhook payloads use existing booking audit/webhook packages. Poll-origin provenance must be available when serializing those payloads; existing booking webhook helpers may require extension for bookings without an event type.
- `packages/features/flags/config.ts` supports boolean feature flags. `Feature` rows are seeded from Prisma migrations. Existing flags cannot represent numeric limits, so use a dedicated singleton poll settings record for limits and calendar-comparison availability, alongside the global `meeting-polls` feature flag.
- Public booking embeds live in App Router paths under `(booking-page-wrapper)` and use noindex/embed wrappers. Apply that same convention to poll pages and route the embed through the same authorization and visibility-filtered view model as the full page.
- `packages/features/tasker/api/cron.ts` is exposed through `apps/web/app/api/tasks/cron/route.ts`, and task handlers are registered in `packages/features/tasker/tasks/index.ts`. Use Tasker for deadline closure, optional automatic finalization, and reminders.
- The repository already depends on `ical.js` and parses iCalendar data in `packages/lib/CalendarService.ts`. URL validation lives in `packages/lib/ssrfProtection.ts`; it rejects private ranges on SaaS, allows private reachability in self-hosted deployments, and blocks cloud metadata endpoints in both modes.

## Decisions

### 1. Feature boundaries and public interface

**Decision**: Implement the poll domain in `packages/features/meeting-polls`, the owner/participant/embed screens in `apps/web/modules/meeting-polls`, and a dedicated viewer tRPC router as the web-facing application interface. Use App Router pages for owner, public, and embed URLs. Do not add an API v2 or standalone developer API.

**Rationale**: This follows Cal.diy's vertical-slice and package-boundary rules while giving the browser a typed interface. The spec explicitly excludes a developer-facing poll API.

**Alternatives considered**: Put all logic in tRPC handlers (rejected because it mixes persistence and policy into adapters); build a new API v2 surface (rejected as out of scope); place web hooks in `packages/features` (rejected by repository architecture rules).

### 2. Persistence and duplicate prevention

**Decision**: Add normalized relational records for polls, proposed times, participants, group answers, sign-up claims, and activity. Keep the original participant email for display and maintain a normalized lowercase email key with a unique constraint on `(pollId, normalizedEmail)`. Add poll provenance to Booking and associate sign-up bookings with their claim/time. Retain an optional `eventTypeId` snapshot reference and copy the event type's relevant meeting details/questions into the poll at creation.

**Rationale**: A database uniqueness constraint prevents races and capitalization-based duplicate rows. Separate answers and claims keep group voting semantics independent from sign-up booking state. Durable provenance supports owner booking history and webhooks even if the source poll is later unavailable.

**Alternatives considered**: Store all poll state in JSON (rejected because capacity, uniqueness, and per-time operations need constraints and atomic writes); identify participants by email only (rejected because it cannot safely provide personal-link access); use only Booking metadata for poll origin (rejected because it is harder to query and enforce referential integrity).

### 3. Personal links and authorization

**Decision**: Generate a cryptographically random participant credential, persist only its digest, and grant participant/co-organizer access from that credential. Put the credential in the personal link's URL fragment so it is not sent in HTTP requests or referrer headers; the page exchanges it through a mutation, issues an HttpOnly, SameSite cookie, and removes the fragment. Set no-referrer and noindex headers on poll pages. For plain-link participation, normalize the submitted email and update the unique existing answer row. Invite-only polls require an invited normalized email. Owners use the signed-in session; co-organizers use the participant credential plus assigned role.

**Rationale**: Personal links are bearer secrets, so storing clear tokens or leaking them through referrers, URLs after redemption, or logs would expose edit rights. The spec also requires matching an invitee on the plain poll link without creating a duplicate.

**Alternatives considered**: Store raw access tokens (rejected); put tokens in a request path/query (rejected because URLs are commonly logged and referrer-leaked); require participant accounts (rejected because unauthenticated participation is required); use email alone to authorize comments/identity/role edits (rejected because email is an identifier, not proof of possession). Plain-link answer upserts by email remain available only to meet the explicit answer-update requirement.

### 4. Sign-up concurrency and cancellation

**Decision**: Enforce sign-up capacity through a transactional conditional capacity reservation or row lock on the poll time, then create an idempotent claim and booking through the booking integration. Enforce the participant limit in the same serialized operation. Release capacity only after the existing booking cancellation flow succeeds and the claim transitions idempotently to cancelled.

**Rationale**: A read-count-then-insert sequence can oversell the last place. Database-level serialization provides correctness under concurrent requests. Existing cancellation preserves calendar, email, and webhook effects.

**Alternatives considered**: Count active claims without locking (rejected due to race conditions); use event-type seats (rejected because sign-up offers are not normal event type slots and must bypass organizer availability); directly create/cancel booking rows (rejected because normal lifecycle effects would be skipped).

### 5. Booking integration and provenance

**Decision**: Add a poll booking adapter in the bookings feature boundary that accepts a poll booking intent and coordinates with the existing booking lifecycle. Extend the supported flow to cover poll-origin bookings with an optional event type and an explicit poll creation source/relation. Group finalization writes one accepted booking for the owner with reviewed invitees. Sign-up claims write one attendee booking per claim. Poll bookings do not collect payment. Store a direct poll relation and source discriminator so booking history and webhook builders can identify the origin.

**Rationale**: Reusing the lifecycle retains calendar, video, confirmation, cancellation, and webhook behavior. Event type is nullable on `Booking`, so ad hoc poll details can be represented without inventing a synthetic public event type. Webhook serialization must be extended deliberately because existing event-type-based producers are not guaranteed to emit poll bookings.

**Alternatives considered**: Create hidden synthetic event types for every poll (rejected due to extra lifecycle/cleanup and public event type semantics); raw `Booking.create` calls (rejected because of missing side effects); persist only a textual label (rejected because queries and navigation need stable relations).

### 6. Instance settings and defaults

**Decision**: Seed the global `meeting-polls` feature flag enabled for new installations/upgrades. Add a singleton settings row for `maxOpenPollsPerUser` (50), `maxParticipantsPerPoll` (500), and `calendarComparisonEnabled` (true). Expose updates through an admin-only settings procedure and validate configured limits before writes. A global disabled state blocks new access/creation consistently, with existing poll data retained.

**Rationale**: Existing feature flags are boolean and cannot model numeric limits. The spec requires both an enabled-by-default master switch and separate numeric controls.

**Alternatives considered**: Add numeric data to boolean feature flags (rejected because the type and persistence contract only support booleans); use environment variables (rejected because the spec requires runtime admin control); store settings in an opaque deployment JSON blob (rejected because a dedicated typed row is easier to validate and audit).

### 7. Deadlines and notifications

**Decision**: Use an idempotent Tasker deadline job to close expired polls, optionally choose the group winner with most Yes votes (earliest proposed time wins ties), and invoke the same finalization path as a manual organizer action. Send one owner reminder 24 hours before a deadline when the deadline is at least 24 hours away at creation or update. Record reminder delivery and activity so retries do not send duplicates. Use standard email template and booking notification services.

**Rationale**: A background task handles deadlines when no participant or organizer is online. The spec does not define a reminder interval; 24 hours is a concrete, conventional default and avoids adding an extra admin setting. Idempotency avoids duplicate bookings and reminders on task retries.

**Alternatives considered**: Run deadline checks only on page visits (rejected because closure must occur without traffic); use a new cron service (rejected because Tasker already provides scheduled work); send repeated reminders on every scan (rejected due to noisy duplicate notifications).

### 8. Calendar comparison and SSRF controls

**Decision**: Provide an optional transient server-side calendar comparison service behind the admin setting. Accept HTTP(S) only, use the existing SSRF utility as a baseline, validate every redirect target and resolved address at connection time, block cloud metadata endpoints, cap redirects, response bytes, and request duration, and parse only event busy intervals with `ical.js`. Return suggested Yes/No answers for review without saving them automatically. Do not retain or log the URL, raw calendar, or event details. On failure, return a safe excerpt no longer than 300 characters if a response body exists.

Private-network fetches follow existing repository policy: permit them only on self-hosted instances, where private reachability is needed for local calendars; keep SaaS private ranges blocked. This chooses the existing trust boundary while satisfying self-hosted private-calendar use.

**Rationale**: A participant-controlled URL is an SSRF vector, and redirects or DNS rebinding can bypass validation if only the initial hostname is checked. The spec requires transient use and review-before-save. Existing `ical.js` avoids another dependency.

**Alternatives considered**: Use the URL as a durable calendar source/cache (rejected by the spec); fetch in the browser (rejected because same-origin/private-network access and CORS make results unreliable); allow arbitrary private address access on SaaS (rejected because it would weaken the current SSRF boundary without an egress proxy/allowlist design).

### 9. Time zone and visibility behavior

**Decision**: Persist proposed instants as UTC timestamps and poll duration in minutes; retain the organizer's IANA time zone for display defaults. Render time in the viewer's local zone with an explicit switcher. Apply visibility filtering in service DTO construction: Hidden exposes only the viewer's own answers plus aggregate totals; Anonymous hides participant names from other participants; owner/co-organizer management DTOs retain named rows.

**Rationale**: This matches the spec and avoids trusting client-side hiding for private response data.

**Alternatives considered**: Store wall-clock times without zone context (rejected due to ambiguous DST behavior); send all rows and hide fields in React (rejected because hidden data remains exposed in the network response).

### 10. Activity, embed, and CSV

**Decision**: Record poll-specific activity rows for participant creation/answer edits/comments, invitations/role changes, closure, and finalization. Keep poll activity separate from `BookingAudit`, which continues to describe booking lifecycle. Render the embed from the same server-filtered public model as the full page. Generate CSV only after owner authorization, with safe CSV escaping and the fields in the spec.

**Rationale**: Booking audit is scoped to booking records, while poll changes exist before any booking. Sharing one view-model boundary reduces privacy drift between full and embedded pages.

**Alternatives considered**: Put poll events into booking audit (rejected because most poll activity is not a booking); implement a second embed-specific API (rejected because access rules could diverge); export raw database values (rejected due to CSV injection and privacy risks).

## Resolved assumptions

- An approaching-deadline reminder means one reminder at 24 hours before the deadline.
- Private-network calendar links are supported on self-hosted instances and remain blocked on SaaS under the repository's current SSRF posture.
- Personal links are bearer access, so possession of the token permits the associated row's participant/co-organizer actions; email addresses do not independently grant edit rights.
- A successful sign-up claim is confirmed only after its booking is created. Failed booking creation releases its reservation and does not consume participant limit or capacity.
- Disabling Meeting Polls prevents new poll operations that change state; it does not delete polls or cancel existing sign-up bookings. Existing normal booking cancellation links remain usable.
