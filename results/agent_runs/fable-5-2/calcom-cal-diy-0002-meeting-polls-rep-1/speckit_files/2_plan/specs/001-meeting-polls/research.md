# Phase 0 Research: Meeting Polls

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Nobody was available to answer questions during planning. Every open point below was decided from the
spec and from what the repository actually contains; each decision records why and what was rejected.
"Verified" means the fact was read in this checkout; "to confirm in implementation" marks the few
places where the exact call signature was not read end to end.

## Repository facts the plan relies on

| Fact | Where | Consequence |
|------|-------|-------------|
| Yarn 4 / Turbo monorepo, TypeScript 5.9, Next.js 16 App Router, tRPC 11, Prisma 6.16 on PostgreSQL, Zod 3, Vitest 4, Playwright 1.57 | root and workspace `package.json` | No new language or framework. |
| Bookings are created by `RegularBookingService.createBooking({ bookingData, bookingMeta })`; it always loads an **event type** (`getEventType`) and derives users, length, location options, booking fields, confirmation and payment from it | `packages/features/bookings/lib/service/RegularBookingService.ts` | A poll booking needs an event type (R2). |
| `bookingMeta` already supports `skipAvailabilityCheck`, `skipEventLimitsCheck`, `noEmail`, `userId`, `userUuid` | `packages/features/bookings/lib/dto/types.d.ts` | The owner-availability bypass (FR-032, FR-037) needs no new core switch. |
| "Confirmed by default" is `!requiresConfirmation && price === 0` on the event type | `handleNewBooking/getRequiresConfirmationFlags.ts` | "Already accepted, no payment" is achieved by the event type the booking runs against. |
| Cancellation goes through `getBookingCancelService()` | `packages/features/bookings/di/BookingCancelService.container.ts` | Unclaim uses it. |
| Booking history is the `booking-audit` feature: actors (`makeUserActor`, `makeGuestActor`, `makeSystemActor`, `makeAttendeeActor`), sources (`WEBAPP`, `SYSTEM`, `MAGIC_LINK`, …) and an optional `context` object (today: `impersonatedBy`) | `packages/features/booking-audit/lib` | FR-053 is an actor choice plus a small, optional addition to `context`. |
| `Booking.metadata` is a string record, flows from the booking request into the row and the webhook payload | `packages/prisma/zod-utils.ts`, `RegularBookingService.ts` | Poll reference for webhooks (FR-052). It is also client-suppliable on the public booking API, so it is informational only (R12). |
| `validateUrlForSSRF` returns "valid" for **any** http/https URL when `IS_SELF_HOSTED` is true (only cloud-metadata hostnames are blocked), does not pin the resolved address, allows DNS failures, and is not applied per redirect | `packages/lib/ssrfProtection.ts` | It cannot be used for the calendar check. A stricter fetcher is required (R7). |
| The ICS-feed calendar app calls bare `fetch(url)` and parses with `ical.js` inside `getAvailability` | `packages/app-store/ics-feedcalendar/lib/CalendarService.ts` | Parsing logic is extracted and shared; its fetching is not reused (R7). |
| `checkRateLimitAndThrowError` is a **no-op when `UNKEY_ROOT_KEY` is unset** (it returns success) | `packages/lib/rateLimit.ts` | Most self-hosted instances have no working rate limit today. FR-051/FR-046 need a limiter that works without Unkey (R8). |
| Feature switches: `Feature` table + `AppFlags` + cached repositories + admin flags page; seeding is done by migration | `packages/features/flags`, `agents/rules/data-prisma-feature-flags.md` | Feature on/off and the calendar-check switch are flags (R9). |
| `Deployment` is a single-row settings table (`id @default(1)`) | `schema.prisma` | Pattern for instance-wide poll limits (R9). |
| Internal tasker: `Task` rows with `scheduledAt`, processed by `/api/tasks/cron` every minute, retries, `maxAttempts` | `packages/features/tasker` | Deadline, reminder and claim-booking jobs (R6, R10). Trigger.dev is optional and not required. |
| Row locking precedent: `SELECT … FOR UPDATE` inside `prisma.$transaction` | `handleSeats/create/createNewSeat.ts` | Same technique for claim capacity (R6). |
| Cookie set from a tRPC handler via `res.setHeader("Set-Cookie", serialize(...))`, with `SameSite=None; Secure` for embeds | `viewer/slots/reserveSlot.handler.ts` | Precedent for the remembered-browser cookie (R3). |
| `next.config.ts` already sets per-path headers (`X-Frame-Options: DENY` for `/auth`, CORP for `/:path*/embed`) | `apps/web/next.config.ts` | Framing rules for poll pages are added there (R15). |
| `packages/lib/csvUtils.ts#sanitizeValue` quotes commas/quotes/newlines but does **not** neutralise formulas | verified | Export needs its own formula guard (R13). |
| `packages/lib/random.ts#randomString` uses `Math.random` | verified | Not used for any poll identifier or secret (R3, R17). |
| `.specify/memory/constitution.md` is the unfilled template | verified | Gates come from `CLAUDE.md` and `agents/rules/` (plan.md, Constitution Check). |

---

## R1. Where the code lives

**Decision**: A new vertical slice `packages/features/polls` (repositories, services, DI modules, pure
libs, tasker tasks), tRPC routers `viewer.polls` (signed-in owner), `viewer.admin.polls` (instance
admin) and `publicViewer.polls` (everything reachable from a poll link), web UI in
`apps/web/modules/polls`, routes under `apps/web/app`. The outbound fetcher is domain-agnostic and
lives in `packages/lib`.

**Rationale**: `agents/rules/architecture-vertical-slices.md`, `architecture-features-modules.md`
(no tRPC in `packages/features`; tRPC hooks/UI in `apps/web/modules`), `patterns-dependency-injection.md`.

**Alternatives considered**: An app-store app (polls are not a third-party integration); putting
services in tRPC handlers (violates repository/service rules).

## R2. How a poll becomes "an ordinary booking"

**Decision**: Each poll owns one **backing event type**: a hidden, personal event type of the poll
owner, created with the poll and referenced by `Poll.bookingEventTypeId` (unique). It carries the
poll's copied title, description, duration, location and booking questions, and is configured so the
normal booking path produces what the spec demands: `requiresConfirmation = false`, `price = 0` with no
payment app data, `minimumBookingNotice = 0`, no booking/duration limits, no seats, no recurring
config, `hidden = true`, slug `poll-<independent random>` (not derived from the poll's public
identifier), and `disableRescheduling = true` for sign-up sheets. `PollBookingService` calls
`RegularBookingService.createBooking` with `skipAvailabilityCheck: true`, `skipEventLimitsCheck: true`
and server-built booking data. Finalizing with "Book another time" sets the backing event type's
length to the chosen duration immediately before booking (the poll is single-use at that point).

Three guards keep the backing event type from becoming a side door around the poll's rules:

1. **Booking guard** — the booking service refuses a *new* booking on an event type that backs a poll
   unless the call carries a server-only `pollBooking` marker in `bookingMeta`. `bookingMeta` is built
   by server code and never parsed from a request body, so a visitor cannot set it. Without this, anyone
   could `POST /api/book/event` with the (enumerable, integer) event type id and book the owner's
   calendar, bypassing "Invited people only", capacity and deadlines. Reschedules of an existing booking
   follow the event type's normal rules.
2. **Public page guard** — the public event lookup (`getPublicEvent` / the `[user]/[type]` page) treats
   a poll-backing event type as not found unless a valid `rescheduleUid` for it is present.
3. **Listing filter** — owner-facing event type listings (event types page, pickers, API listings)
   exclude poll-backing event types through one shared repository filter, so polls do not clutter them.

**Rationale**: The spec requires "the same path as any other booking (destination calendar, video
link, confirmation emails, webhooks)" and that poll bookings "behave as ordinary bookings". The booking
service is event-type-centric throughout (users, length validation, location resolution, booking
fields, confirmation, payment, webhooks by event type, reschedule/cancel pages). A real event type
makes every one of those work unchanged, including later reschedule and cancellation pages, and
"copied at creation; later changes to the source do not alter the poll" (FR-003) falls out naturally.
It also means payment can never be taken (the backing type has no price) regardless of the source.

**Alternatives considered**:
- *Book against the source event type*: polls without a source would have nothing; a source that
  requires confirmation or payment would force overrides inside the booking service; later edits to the
  source would change the poll.
- *Dynamic default event (`eventTypeId` 0)*: fixed 30-minute length and Cal Video location, group-name
  titles, weak reschedule support.
- *New code path that writes bookings directly*: explicitly not "the normal booking path"; would
  re-implement calendar, video, email and webhook orchestration.
- *An "event type override" parameter in the booking service*: touches dozens of places in a 2,700-line
  core function that read the event type; much higher regression risk than one guard.

**Cost accepted**: one extra `EventType` row per poll, and three small, explicit touch points in
existing code (the guards above), each covered by tests.

## R3. Participant identity, personal links and remembered browsers

**Decision**

- **Identifiers and secrets** come from `node:crypto.randomBytes`: poll public identifier 16 bytes
  (base64url, 22 chars); personal-link secret, browser-session token and confirmation token 32 bytes
  each. Only **SHA-256 hashes** of the three secrets are stored. They therefore cannot appear in any
  query result, payload, log or export, and an organizer's browser can never receive them (FR-012).
- **Personal link** is `GET /poll/{uid}/k/{secret}`, a route handler (not a page). It looks up the
  participant by `(poll, hash(secret))`, creates a browser session, sets the cookie and answers
  `303 → /poll/{uid}`. The secret is thus gone from the address bar and history entry of the rendered
  page, is never present in page HTML, and cannot leak by `Referer` (poll routes also send
  `Referrer-Policy: no-referrer`). An unknown, expired or reset secret produces the *same* redirect
  with no cookie, so nothing reveals whether a link was ever valid.
- **Remembered browser** is a server-side session row (`PollParticipantSession`: token hash,
  participant, scope, expiry = 180 days) referenced by a cookie named per poll
  (`cal_poll_{uid}`), `HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=180d`. `HttpOnly` satisfies
  FR-014; the per-poll name plus the session row's poll binding scopes it to one poll.
- **Signed-in recognition**: a session user is recognised as a row only when `user.emailVerified` is
  set and the lower-cased account email equals the row's email. The link to the account is stored on
  the row. A signed-in user without a verified email is treated as an ordinary visitor.
- **Email identity**: emails are trimmed and lower-cased before storage; `(pollId, email)` is unique in
  the database, so two rows with the same address cannot exist even under concurrent saves (the loser
  of the race is handled as "existing email").
- **Existing email from an unrecognised browser** (FR-011): nothing on the row changes. The submitted
  name/answers/comment are stored as a `PollPendingSubmission` (token hash, 24 h expiry, one live
  pending submission per participant — a newer one replaces the older) and a "confirm it's you" email is
  sent to the row's address.
- **Confirmation link requires a click.** The link opens `/poll/{uid}/confirm/{token}`, a page that
  shows the held answers and a "Save these answers" button; only the button's POST applies them, creates
  the session and sets the cookie. A bare GET never changes data.
- **Re-sending a link** issues a new secret (the old one cannot be recovered from its hash), so the
  previously emailed link stops working while remembered browsers continue. Someone who knows an
  invited address can therefore cause that person to receive a fresh invitation (at most 3 per hour,
  10 per day per address, R8) whose link supersedes the older email; they gain nothing else.
- **Reset link** (FR-013): rotates the secret hash, deletes all of the participant's sessions and
  pending submissions, emails the new link. **Removing a participant** deletes the row and, by cascade,
  sessions and pending submissions.

**Rationale**

- Hash-only storage turns "never delivered to anyone else" from a rule every query must remember into
  something the data cannot violate.
- A route-handler redirect is the simplest way to meet "no longer present in the page address".
- The explicit click on confirmation matters: mail gateways and link scanners open every URL in an
  email. If opening the link applied the held answers, an attacker could type a victim's address,
  submit answers, and have the victim's own mail scanner "confirm" them — recreating exactly the
  takeover the spec's FR-009/FR-011 exist to prevent. The personal link itself is safe to prefetch
  because it only gives the *prefetcher* a session.
- Server-side sessions (rather than a signed, self-contained cookie) make reset, removal and
  co-organizer demotion effective immediately (FR-013, FR-026).

**Alternatives considered**: storing the personal-link secret in clear so organizers could "copy
link" (contradicts FR-012/FR-030); `?k=` query parameter cleaned up by client script (secret reaches
page HTML, logs and referrers before cleanup); signed stateless cookie (cannot be revoked per
participant); applying held answers on GET (see above).

## R4. What each viewer receives (visibility, FR-020–FR-024)

**Decision**

- The server builds one of two **differently shaped** DTOs, chosen from the actor's role resolved on
  the server for that request: `PollManagementView` (owner, co-organizer in a non-embed session) or
  `PollParticipantView` (everyone else). They are returned by different procedures
  (`publicViewer.polls.getManagementView` vs `publicViewer.polls.getParticipantView`); the page loads
  the one its actor is entitled to.
- `PollParticipantView` is produced by a single pure function,
  `projectForParticipant(pollData, viewerParticipantId | null)` in
  `packages/features/polls/lib/projectForParticipant.ts`. It is the only code that turns stored rows
  into what a participant may know:
  - *Everyone sees everything*: names, answers, comments of all rows; totals; no emails except the
    viewer's own.
  - *Hidden*: the viewer's own row and totals only.
  - *Anonymous*: others keyed and labelled by a stable per-poll ordinal ("Participant n"), with answers
    and comments, no names, no internal ids; the viewer's own row in full; totals.
  - Never: other people's emails, roles' email-bearing data, activity log, secrets (not stored in
    readable form anyway), internal numeric ids, or anything about the owner's calendar.
- **"View as participant"** (FR-023) runs the *same function* in the organizer's browser over the
  management data the organizer already legitimately holds. It is instant, needs no request, and cannot
  drift from what real participants get because there is only one implementation.
- **Owner-calendar information** is never part of either poll payload. Conflict *flags* (boolean per
  time) are part of the management view; conflict *details* (title, time, calendar name) come from a
  separate signed-in, owner-only procedure `viewer.polls.getTimeConflicts`. Both are computed live from
  the owner's connected calendars at request time (FR-022) and the participant projection has no input
  from which they could be derived.
- **Caching** (FR-024): no viewer-specific payload is cached across requests. Poll pages are rendered
  dynamically and answered with `Cache-Control: private, no-store`; the view procedures are queries that
  always hit the service; nothing viewer-specific is wrapped in `unstable_cache` or keyed only by the
  poll identifier. Mutations invalidate the client query so the next load shows saved changes.

**Rationale**: The spec's SC-006 is measured on "everything delivered to a participant's device". Two
DTO types make it a type error to hand management data to the participant path, and one projection
function gives one place to test every mode exhaustively (including that serialised output contains no
other participant's email under any mode).

**Alternatives considered**: one payload with a `viewMode` flag (the PRD's design; rejected by the
spec); per-poll cached payload with client-side filtering (same leak); separate projection code for the
preview (two implementations to keep equal).

**Known and accepted**: in a Hidden poll with very few participants, totals can imply how others
answered. The spec explicitly delivers totals in Hidden mode.

## R5. Roles and authorization (FR-016, FR-025, FR-026)

**Decision**

- `PollAccessService.resolveActor(pollUid, requestContext)` returns, per request, exactly one of
  `owner` (signed-in user id equals poll owner), `coOrganizer`, `participant`, `anonymous`, plus the
  session scope (`full` | `embed`). It reads the participant's **current** role from the database each
  time; nothing about role is trusted from the client or cached in the cookie.
- Every service method that changes something takes the resolved actor and checks a small, central
  permission table (`can(actor, action)`), then loads child records **through the poll**
  (`where: { id, pollId }`) so a participant id, time id or claim id from another poll cannot be
  acted on.
- **Signed-in management** (`viewer.polls.*`: list, create, duplicate, delete, conflict details) always
  filters by `ownerId = ctx.user.id`. A poll that is not the caller's is reported as not found.
- **Account-less management** (co-organizers have no login) lives in `publicViewer.polls.manage.*`.
  These are public procedures whose first step is `resolveActor` and a permission check; they are not
  protected by being hard to find.
- **Input shapes are separate and strict.** `saveMyAnswers` accepts only `name`, `answers`, `comment`
  (plus `email` when creating a row) and rejects unknown keys; it never has a `role`, `participantId`
  or an editable email for an existing row. Organizer row edits (`manage.upsertRow`) and role changes
  (`manage.setRole`) are different procedures with their own schemas.
- **Delete** is only on `viewer.polls` (owner). Co-organizers have no route to it.
- **Embed sessions** resolve to at most `participant` (R15), enforced in `resolveActor`.
- **Immediate effect**: because the role is read per request, a demoted or removed person's next
  request is refused. Open browsers drop the management view when a management query/mutation returns
  "forbidden" and on the client's periodic/focus refetch of the actor.

**Rationale**: Co-organizer powers are reachable from an emailed link, so they must be checked where
the action happens, against current state. Separate schemas remove the "one save shape" hazard the spec
calls out.

**Alternatives considered**: `authedProcedure` for all management (co-organizers have no account);
role inside the cookie (stale after demotion).

## R6. Sign-up sheets: capacity under load (FR-037–FR-039, SC-005)

**Decision**: A claim is two steps.

1. **Reserve (in the request, one short transaction)**
   `SELECT … FOR UPDATE` the participant row, then the proposed-time row (always in that order, so
   concurrent claims cannot deadlock); re-check that the poll is accepting claims; count *active*
   claims for the time and for the participant; if either limit is reached, return a definite refusal
   with the remaining free times; otherwise insert a `PollClaim` in status `RESERVED` and commit.
   A partial unique index additionally forbids two active claims by the same participant on the same
   time. The request returns "accepted" with the claim, or "full" / "limit reached", immediately.
2. **Book (after the response)** `PollClaimBookingService.fulfil(claimId)` creates the booking through
   the normal path (R2), stores `bookingId` on the claim and marks it `CONFIRMED`. It is started
   in-process right after the response is sent and is *also* queued as a tasker task
   (`pollClaimBooking`) as a safety net; the task is idempotent (a claim that is already confirmed or
   released is skipped; the claim row is locked while it is being fulfilled so the two triggers cannot
   both book). The confirmation screen shows the reserved time at once and the booking details as soon
   as the claim is confirmed (it polls the claim).

   If booking creation still fails after the task's retries, the claim is marked `FAILED` (which frees
   the place), and the participant and owner are told.

"Active" is defined from the truth of the booking, not from a flag kept in sync: a claim is active when
its status is `RESERVED`, or `CONFIRMED` **and** its booking is not cancelled/rejected. Therefore a
booking cancelled from the Bookings list or the email link frees the place with no hook in the
cancellation code (FR-039, edge case "Booking cancelled outside the poll").

**Unclaim**: participant (own claims only) or organizer (any) → `BookingCancelService` for the booking
(emails, calendar removal, webhooks), then the claim is `RELEASED`. Removing a participant releases
their claims the same way.

**Rationale**

- The limits are enforced by the database under a row lock, so they hold for any number of simultaneous
  requests and any number of app instances; no check-then-act window exists.
- The normal booking path calls calendar and video providers synchronously and routinely takes seconds;
  it cannot sit inside a 300 ms answer or inside a row lock. Splitting reserve from book gives the
  participant their definite answer in one indexed transaction and keeps the lock held for milliseconds.
- A refusal happens before any booking work, so a refused claim leaves no booking, calendar event or
  email (FR-038).
- 400 claims in two minutes is ~3–4 per second; serialising per time row is far inside PostgreSQL's
  capacity.

**Deviation recorded**: the spec's assumption says the 300 ms covers "the definite accepted/refused
answer and the booking shown on the confirmation screen". With this design the accepted/refused answer
and the reserved place are definite within the target; the booking record (uid, links) appears on the
confirmation screen typically a few seconds later, together with the calendar event and email. This is
the smallest departure that keeps both FR-037 ("via the normal booking path") and SC-005. It should be
confirmed with the spec's authors.

**Alternatives considered**: booking inside the request after reserving (correct, but p95 is seconds);
optimistic counter with retry (more complex, same guarantee); advisory locks (no advantage over row
locks that already exist); Redis counters (not available on every instance); creating the `Booking` row
directly and syncing calendars later (not the normal path).

## R7. "Check against my calendar": fetching an address supplied by a stranger (FR-041–FR-046)

**Decision**: A new, self-contained fetcher `fetchPublicResource` in `packages/lib/safeFetch/`, used
only through `PollCalendarCheckService`. It does not call `validateUrlForSSRF`, whose self-hosted mode
allows private destinations.

*What it accepts*
- `https://` only; `webcal://` and `webcals://` are rewritten to `https://`. `http://` is refused.
- No credentials in the URL. Public destinations: port 443 only. Admin-permitted hosts may name a port.
- Hostnames equal to the instance's own (`NEXT_PUBLIC_WEBAPP_URL`, `NEXT_PUBLIC_WEBSITE_URL`,
  `NEXTAUTH_URL`, API URL) are refused even if they resolve to public addresses.

*How it decides where it may connect*
- Resolve the hostname once (A and AAAA). **Every** returned address must be acceptable, otherwise the
  request is refused. A failed lookup is a refusal (unlike the existing helper, which lets it through).
- "Acceptable" is an allow rule, not a block list: the address's `ipaddr.js` range must be plain
  `unicast` after unwrapping IPv4-mapped IPv6. Loopback, private, link-local, unique-local, CGNAT,
  unspecified, multicast, reserved, benchmarking, 6to4, Teredo and NAT64-embedded ranges all fail
  this. Cloud metadata names and addresses are refused always, even if an admin lists them.
- The connection is made **to the vetted address** (custom lookup on a dedicated `undici` agent), with
  the original hostname for TLS/SNI and `Host`. The name is not resolved a second time, so a DNS answer
  that changes between check and connect cannot redirect the request.
- **Admin-permitted internal hosts** (`PollInstanceSettings.calendarCheckAllowedHosts`): exact,
  lower-cased `host[:port]` entries, no wildcards, no IP ranges. A hop is permitted when its host is in
  the list (address class not checked, metadata still refused) *or* it passes the public rule.

*Redirects*: `redirect: "manual"`, at most 3 hops; each `Location` is parsed and put through the whole
procedure again. No cookies or auth headers are carried between hops.

*Limits*: one 10-second deadline covering DNS, all hops and the body; the body is read as a stream and
abandoned at 5 MB of decoded bytes; `Content-Length` over the cap is refused before reading. Environment
proxy settings are not used.

*What comes back to the browser*
- Success: for each proposed time, `busy` or `free`. Never titles, attendees or any event detail.
- Failure: the fixed sentence "We couldn't read this as a calendar" plus one plain-language reason from
  a closed list (`looks_like_web_page`, `not_a_calendar`, `too_large`, `too_slow`, `could_not_reach`).
  Refused destination, failed lookup, connection error, TLS error and non-success status on a
  non-public hop are **all** reported as `could_not_reach`, and refused/unresolvable requests are held
  to a small minimum response time so they are not distinguishable from quick network failures.
- The 300-character preview is returned only when **every** hop was a public destination. If any hop
  was an admin-permitted host, or the request was refused, no received content is returned. The preview
  is sent as a JSON string, control characters removed, and rendered as a text node.

*Parsing*: the VEVENT → busy-interval logic currently inside `ICSFeedCalendarService.getAvailability`
is extracted to a pure function in `packages/app-store/ics-feedcalendar/lib/` and used by both the
calendar app and the check, so "links that work in the ICS-feed connection are read the same way"
(FR-041) holds by construction. Recurrence expansion is bounded to the poll's time range.

*Nothing is kept*: the URL and body exist only in memory for the request. The operational log line has
destination host, outcome, duration and byte count (FR-054) — no path, no query string, no content.

*Gating*: refused when the feature or calendar-check flag is off, or the poll is not accepting answers;
rate-limited per visitor and per poll (R8).

*Connected calendars* (FR-047): a separate signed-in procedure that takes only the poll identifier and
uses the session's user id; no user id is accepted from the client.

**Rationale**: This endpoint lets someone with no account make the server issue requests. On a typical
self-hosted install the server sits next to databases, admin panels and cloud metadata. The properties
above — allow-rule on the address actually connected to, re-checked per redirect, nothing echoed for
non-public hops — are what stop it being a window onto that network, and they have to be true on
self-hosted installs, which is precisely where the existing helper relaxes.

**Alternatives considered**: reuse `validateUrlForSSRF` (permits private addresses when self-hosted, no
pinning, no per-hop check); validate then call plain `fetch` (DNS rebinding and redirect gaps); an
egress proxy (new infrastructure for every self-hoster); changing the ICS-feed app's own fetching (out
of scope — it is an authenticated user's stored credential — though it can adopt the fetcher later).

## R8. Rate limits that work without Unkey (FR-046, FR-051)

**Decision**: `PollRateLimitService` with two back ends behind one interface: the existing Unkey
limiter when `UNKEY_ROOT_KEY` is configured, otherwise a PostgreSQL fixed-window counter
(`PollRateLimitBucket`, one atomic upsert-increment per check, old windows deleted by the nightly task
cleanup). Keys are hashes (visitor = hashed IP from `getIP`; plus poll id, participant id or hashed
email as appropriate), never raw addresses.

Limits (constants in one file, tuned during beta):

| Action | Key | Limit |
|--------|-----|-------|
| View poll / open personal link | visitor | 120 / min |
| Open personal or confirmation link (failed lookups) | visitor | 20 / 10 min |
| Save answers, comment | visitor + poll | 20 / min |
| Create a new row | visitor + poll | 10 / hour |
| Any email to one address (personal link, confirm, invitation re-send) | hashed address | 3 / hour, 10 / day |
| Claim / unclaim | participant | 30 / min |
| Calendar check | visitor; poll | 5 / min; 60 / min |
| Send invitations | actor + poll | 5 batches / hour |

**Rationale**: FR-051 exists to prevent flooding, mass email and link guessing on pages that need no
account. In this repository the limiter silently allows everything without an Unkey key, which is the
normal state of a self-hosted instance, so relying on it would leave the requirement unmet exactly where
the feature is aimed.

**Alternatives considered**: Unkey only (no protection for most installs); in-memory counters (wrong
with more than one process, reset on deploy); Redis (not guaranteed to exist).

## R9. Instance admin controls (FR-050)

**Decision**: Two feature flags seeded by migration (enabled once the final delivery slice lands, R19; on by
default for new installs and upgrades from then on) and added to `AppFlags`:
`meeting-polls` and `meeting-polls-calendar-check`. One single-row table `PollInstanceSettings`
(`maxOpenPollsPerUser` 50, `maxParticipantsPerPoll` 500, `calendarCheckAllowedHosts` empty). An admin
page `settings/admin/polls` shows all four controls; `viewer.admin.polls.*` uses
`authedAdminProcedure`. Allowed-host entries are validated on save (hostname syntax, optional port,
lower-cased, no scheme/path/wildcard, metadata names rejected).

When `meeting-polls` is off: `viewer.polls.*` and `publicViewer.polls.*` refuse, navigation entries are
hidden, poll pages render "unavailable"; data and existing bookings are untouched.

**Alternatives considered**: environment variables (not changeable by an instance admin in the UI);
columns on `Deployment` (unrelated table); booleans in the settings table (flags are the repository's
convention and already have a cached read path).

## R10. Deadlines, reminders and auto-finalize (FR-034, FR-035, FR-040)

**Decision**: "Is this poll accepting answers?" is always computed at request time from status,
deadline and opens-at. It never depends on a job having run. Jobs only do the *side effects*:
`pollDeadline` (scheduled at the deadline: group poll with auto-finalize → pick most Yes, earliest on
ties, book with all Yes/If-need-be respondents as the system actor; no Yes → close and notify; sign-up
sheet → close) and `pollDeadlineReminder` (24 h before, or immediately). Each task carries the deadline
it was scheduled for and does nothing if the poll's deadline has since changed or the poll is no longer
open, so editing a deadline simply schedules new tasks. Auto-finalize failure closes the poll and
notifies the owner.

**Rationale**: Enforcement cannot hinge on a once-a-minute cron; idempotent, self-validating tasks avoid
task cancellation bookkeeping.

## R11. Finalizing exactly once (FR-032)

**Decision**: Finalize first takes a claim on the poll with a single conditional update
(`status ≠ FINALIZED AND (finalizingAt IS NULL OR finalizingAt < now − 2 min)` → set `finalizingAt`).
Only the request that updates one row proceeds to create the booking; it then sets `FINALIZED`,
`bookingId`, `finalizedAt` in one update. Any other request gets "already finalized" (or "being
finalized"). On booking failure the claim is cleared and the poll returns to its previous state.

**Alternatives considered**: check status then book (double booking under concurrency); holding a row
lock across the booking call (seconds-long lock).

## R12. Poll reference on bookings, webhooks and history (FR-052, FR-053)

**Decision**
- Authoritative link: database relations (`Poll.bookingId`, `PollClaim.bookingId`).
- Webhooks: `metadata.pollUid` and `metadata.pollBookingKind` (`finalize` | `claim`) on the booking,
  set by `PollBookingService`. The public booking endpoints strip these two keys from client-supplied
  metadata so an ordinary booking cannot claim to come from a poll.
- History: the booking-audit `context` gains optional `pollUid` and `onBehalfOfUserUuid`. Actors:
  owner finalizes → user actor; co-organizer finalizes → guest actor (name, email) with
  `onBehalfOfUserUuid` = owner, and the owner is emailed; claim → guest actor = participant; unclaim →
  guest actor = whoever unclaimed; auto-finalize → system actor, source `SYSTEM`.
  *To confirm in implementation*: how the created/cancelled audit entries receive their actor from
  `RegularBookingService` / `BookingCancelService` (an actor parameter may need to be threaded through
  `bookingMeta` / cancel meta).

No new webhook event types.

## R13. Export (FR-008)

**Decision**: CSV built on the server from the management data, only for owner/co-organizer. Each cell:
if it starts with `=`, `+`, `-`, `@`, tab or carriage return (after trimming leading whitespace), it is
prefixed with `'`; then normal CSV quoting. `packages/lib/csvUtils.ts` is not changed in behaviour for
other callers; the guard is a new exported helper next to it.

## R14. Emails (FR-027, FR-035, FR-056)

**Decision**: Five new templates in `packages/emails` following the existing class + React pattern:
invitation, personal link / confirm it's you, co-organizer appointed, poll finalized, deadline
reminder. All strings via `t()` with keys in `packages/i18n/locales/en/common.json` (including
`poll_answer_if_need_be`). User-supplied values are rendered as text (React escaping; no
`dangerouslySetInnerHTML`, no Markdown), and stripped of CR/LF before use in a subject line. Emails go
out only if the per-address limit allows (R8).

To avoid two emails for one event, people selected as attendees get the normal booking confirmation
(which carries the calendar attachment); the "poll finalized" email with attachment goes to the
remaining participants.

## R15. Embed (FR-049)

**Decision**: A dedicated route `/poll/{uid}/embed` using the existing embed wrapper. Framing rules in
`next.config.ts`: `/poll/:uid` and its sub-routes (other than `/embed`) send
`Content-Security-Policy: frame-ancestors 'none'` and `X-Frame-Options: DENY`; only the embed route may
be framed. Inside a third-party frame the normal `SameSite=Lax` cookie is not sent, so the embed uses
its own cookie (`cal_poll_e_{uid}`, `SameSite=None; Secure; Partitioned; HttpOnly`) whose session rows
have scope `embed`. `resolveActor` caps an `embed`-scope session at `participant` regardless of the
row's role, and the embed route never renders or requests the management view. Mutations require a JSON
content type, and state-changing procedures check `Origin` for `full`-scope sessions.

**Rationale**: "Management not available inside an embed" must hold even if a hostile page frames the
poll and a co-organizer is identified in that browser; capping by session scope on the server and
forbidding framing of the full page achieve that without relying on the UI.

## R16. Discovery (FR-048)

**Decision**: Poll routes send `X-Robots-Tag: noindex, nofollow` and the equivalent metadata; they are
absent from sitemaps and search. The public profile's event-type list gets, per event type, at most the
identifier of the newest poll that is open, not past deadline, "Anyone with the link", created from that
event type and has `showOnBookingPage = true`. The switch is rejected on the server for polls without a
source event type or that are invited-only, and is cleared if the poll becomes invited-only.

## R17. Text handling and limits (FR-055)

**Decision**: Zod limits at the tRPC boundary: title 200, description 5,000, name 100, comment 1,000,
invitation message 2,000, email 254, location per existing location schema, 1–10 times, invite batch
≤ 200 lines. Descriptions copied from an event type are converted to plain text. Everything is rendered
as text nodes.

## R18. Testing approach

**Decision**: Vitest unit tests for pure logic and services with repository fakes (projection for every
mode × viewer, permission table, strict schemas, address rule, redirect handling, CSV guard, winner
selection). Vitest integration tests (`*.integration-test.ts`, real PostgreSQL) for database-enforced
guarantees: unique email, claim capacity under parallel requests, finalize once. Local in-process HTTP
servers for fetcher tests (redirect to loopback, slow body, oversized body). Playwright e2e for the
user stories. See [quickstart.md](./quickstart.md).

## R19. Delivery slicing

**Decision**: The feature is far larger than the repository's PR limits (< 500 lines, < 10 files), so
it is delivered as a sequence of small PRs in dependency order, all behind the `meeting-polls` flag
(which the *last* PR's migration flips to enabled so a half-built feature is never on by default):
schema → safe fetcher → identity/access → poll CRUD → participant view and answering → management →
booking guards and finalize → sign-up claims → invitations and emails → calendar check → admin →
discovery and embed → e2e. `/speckit-tasks` owns the exact breakdown.

## Open items for the spec's authors

1. Claim confirmation timing (R6): definite answer within 300 ms, booking details seconds later.
2. "Poll finalized" email goes to non-attending participants only; attendees get the booking email (R14).
3. Confirmation links require a click on the page before held answers are applied (R3).
4. `http://` calendar links are refused; only `https://` and `webcal://` (fetched as https) work (R7).
