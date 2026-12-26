# Phase 0 Research: Meeting Polls

**Feature**: `001-meeting-polls` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions during planning. Every choice below was made from the
specification and from what the repository already does; each is recorded as Decision / Rationale /
Alternatives. Items marked **VERIFY** are facts the implementation must confirm before relying on them.

Findings in the codebase that shaped the decisions are quoted with their paths so they can be re-checked.

---

## R1. How poll bookings go "through the normal booking path"

**Finding**: `RegularBookingService.createBooking` (`packages/features/bookings/lib/service/RegularBookingService.ts`)
cannot run without an event type: `getEventType` throws unless `eventTypeId` or a dynamic slug is given, and
title, length, locations, booking fields, confirmation and payment are all read from the event type.
`CreateBookingMeta` (`packages/features/bookings/lib/dto/types.d.ts`) already offers server-only switches
`skipAvailabilityCheck` and `skipEventLimitsCheck`, used today by `CalendarSyncService`.

**Decision**: Every poll owns one **backing event type** (`EventType` row, `hidden: true`, owned by the poll
owner, slug `poll-<publicId>`), created in the same transaction as the poll and kept in sync when the
organizer edits title, description, duration, location or booking questions. It has
`requiresConfirmation: false`, no payment app metadata, `minimumBookingNotice: 0`, `disableGuests: false`,
no limits, no seats. Poll bookings call `getRegularBookingService().createBooking()` with
`eventTypeId = backing id`, `bookingMeta.userId = owner id`, `skipAvailabilityCheck: true`,
`skipEventLimitsCheck: true`. Destination calendar, conferencing, confirmation emails and webhooks then
behave exactly as for any booking (FR-033, FR-037), bookings are accepted regardless of the source event
type's confirmation setting, and no payment can be collected (FR-002).

The backing event type must not become a second, uncontrolled way to book:

- **Booking guard (single choke point)**: `getEventTypesFromDB` additionally selects the poll back-relation;
  the booking handler refuses (`404 event_type_not_found`) any booking on a backing event type unless
  `bookingMeta.pollBooking` is present. `bookingMeta` is built server-side by callers
  (`apps/web/pages/api/book/event.ts`, recurring, API v2) and is never read from the request body, so a
  visitor cannot supply it. Without this guard anyone could post to `/api/book/event` with the backing id and
  bypass sign-up limits, the Open/deadline rule and invited-only.
- **Not listed, not resolvable**: owner event-type listings, the public profile
  (`packages/features/eventtypes/lib/getEventTypesPublic.ts`), the public event page / slots lookup and
  API v2 event-type listings exclude rows that back a poll. Editing/deleting a backing event type through
  the event-type routers is refused.
- On poll deletion the backing event type is deleted; existing bookings keep working with
  `eventTypeId = null` (the existing relation is optional, as for any deleted event type).

**Rationale**: Reuses the whole booking pipeline unchanged apart from one guard; the alternative of teaching
a 2,700-line handler a second "no event type" mode is far riskier.

**Alternatives considered**:
- *Book on the source event type*: rejected — polls can exist without one, and its confirmation, price,
  limits and notice settings would apply.
- *Dynamic/default event (`getDefaultEvent`)*: rejected — designed for dynamic group links; cannot carry the
  poll's title, location or questions.
- *Insert `Booking` rows directly*: rejected — violates FR-033/037 (no calendar, video, emails, webhooks).

**VERIFY**: (a) inventory of every query that lists or resolves event types (web, tRPC, API v2, kysely) so
the exclusion is complete; (b) the event-name template: `eventName` is set so the booking title is the poll
title, with template braces in the title neutralised (see commit `ef7954d16a` on literal insertion).

## R2. Attendees of a finalized group poll

**Decision**: The booking's responder is the owner (name/email of the owner, spec Assumptions); selected
participants and extra people are passed as `guests`. Maximum 50 attendees besides the owner per finalize
(FR-032 "reasonable maximum"). After the booking is created the poll service fills in attendee names from
participant rows (guests are created by the booking handler with an empty name).

**Rationale**: Matches the spec's stated default and needs no change to the booking handler.

**Alternatives considered**: first participant as responder (misrepresents who booked); adding attendees one
by one through `BookingAttendeesService` (sends "attendee added" mails instead of the normal confirmation).

**Known limitation**: confirmation emails to guests are sent by the existing pipeline before names are
patched, so they address guests by email. Accepted for v1.

## R3. Recognising participants (personal link, browser memory)

**Decision**:
- **Poll identifier**: `publicId` = 16 random bytes (`crypto.randomBytes`), base64url (22 chars). Never an
  auto-increment id (FR-005).
- **Personal-link secret**: 32 random bytes, base64url. Only its SHA-256 hash is stored
  (`PollParticipant.linkTokenHash`). The plain secret exists only in the email being sent.
- **Link shape**: `https://<host>/poll/<publicId>#k=<secret>`. The secret travels in the URL **fragment**,
  which browsers do not send to servers, proxies or as a referrer. The poll page reads it, sends it in the
  body of a POST (`polls.redeemLink`), and immediately removes it with `history.replaceState` (FR-012).
  The poll page also sends `Referrer-Policy: no-referrer`.
- **Remembered browser**: on redeem (or on creating a new row) the server creates a `PollSession` row with a
  fresh 32-byte token (hash stored) and sets cookie `cal_poll_<publicId>` =
  token, `HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=180d` (FR-011). Inside an embed the cookie is set
  `SameSite=None; Secure; Partitioned` and the session is flagged `embed`.
- Sessions record how they were proven: `CREATED_ROW` (typed an email, nothing proven), `EMAIL_LINK`
  (personal or confirmation link from the inbox), `ACCOUNT` is not a session — signed-in users are resolved
  from the NextAuth session on every request.
- **Reset / removal** (FR-018): reset replaces `linkTokenHash`, deletes all sessions of the row and emails a
  new link. Removing a row cascades its sessions. Changing a row's email (organizer-only) does the same as a
  reset, towards the new address.
- All secret-bearing calls are tRPC **mutations** (POST body). tRPC queries put their input in the URL and
  would leak into access logs.

**Rationale**: Hash-only storage means a database leak does not yield working links; fragment transport is
the only way to keep the secret out of reverse-proxy logs that a self-hosted admin does not control.

**Alternatives considered**:
- *Secret in path/query with a redirecting route handler*: rejected — appears in proxy/access logs (FR-012).
- *Signed stateless cookie (JWT)*: rejected — cannot be revoked immediately on reset/removal/role change.
- *Identity by email typed (PRD)*: rejected by the spec (FR-015).

**Risk**: a few mail gateways rewrite links and drop fragments. Mitigation: the page shows "Open the link
from your email again or ask the organizer to reset your link" when no fragment and no cookie is present.

## R4. Holes in recognition the design must close

These follow from FR-015/FR-019/FR-021/FR-022 and SC-007 once the mechanism in R3 is chosen.

1. **Email scanners must not confirm pending answers.** Many mail systems open links automatically.
   Opening the FR-015 confirmation link therefore only *shows* the held answers; they are applied when the
   person presses "Confirm" (a POST). Same for nothing-else: redeeming a personal link only sets a cookie in
   the opener's own browser.
2. **A row created by typing an address proves nothing about the inbox.** Someone can pre-create a row with
   another person's address on an open poll. Therefore:
   - Organizer abilities are granted only to (a) the signed-in owner, (b) a co-organizer row reached through
     a session with proof `EMAIL_LINK`, or (c) a signed-in user whose verified account email equals the
     co-organizer row's email. A `CREATED_ROW` session never carries organizer abilities.
   - "Make co-organizer" issues a **new** personal-link secret, deletes the row's `CREATED_ROW` sessions and
     emails the new link (this is also the FR-023 notification).
   - When the inbox owner confirms pending answers (FR-015) or redeems an emailed link, `CREATED_ROW`
     sessions of that row are deleted, so the earlier typist loses access.
3. **Embed sessions never carry organizer abilities** (FR-049), in addition to the embed page not rendering
   management UI. The non-embed poll page must not be frameable (`X-Frame-Options`/`frame-ancestors` as
   already configured in `apps/web/next.config.ts` for non-embed routes — **VERIFY** the `/poll/*` route is
   covered and `/poll/*/embed` is the only frameable variant).
4. **Cross-site requests.** The NextAuth session cookie is `SameSite=None` on HTTPS
   (`packages/lib/default-cookies.ts`) and embed poll cookies are `SameSite=None; Partitioned`. Every poll
   mutation therefore passes an origin check (the `Origin` header, when present, must equal the web app
   origin; otherwise `Sec-Fetch-Site` must be `same-origin`/`none`).
5. **Signed-in recognition** (FR-016) uses `User.emailVerified IS NOT NULL` and the user's primary email,
   lower-cased. **VERIFY** that no path sets `emailVerified` without proof of the inbox when the
   `email-verification` flag is off (e.g. sign-up, admin-created users, SSO with unverified claims
   — see `next-auth-options.ts` lines ~844–1040). If one exists, FR-016 recognition additionally requires
   that flag to be on; otherwise signed-in users go through the FR-015 confirmation like everyone else.

## R5. One place that decides who the viewer is and what they may do

**Decision**: `PollViewerService.resolve(poll, request context)` returns a discriminated union:
`owner | coOrganizer | participant | visitor`, computed from the NextAuth session and the poll cookie and
re-read from the database on **every** request (so removing a co-organizer or a row applies to the next
action, FR-021, US6-3). `PollPolicy` is a pure module mapping (viewer, poll state, action) → allow/deny.
Every tRPC procedure obtains the viewer from a shared middleware and calls the policy; no procedure accepts
role, email-of-actor or participant-of-actor in its input (FR-022). Participant-level inputs are parsed
with strict Zod schemas that simply do not contain `role` or `email`; organizer row edits are separate
procedures (FR-019).

**Rationale**: A single resolver and a pure policy table are unit-testable exhaustively (viewer × state ×
action) and remove the "same row shape for everyone" weakness called out in the spec's Assumptions.

**Alternatives considered**: per-handler ad-hoc checks (easy to miss one of ~30 procedures).

## R6. Delivering to each viewer only what they may see

**Decision**: Projection happens on the server in `PollViewService`, producing explicit DTOs
(`packages/lib/dto/`), one per audience, validated by strict Zod output schemas so an accidentally added
field fails tests rather than leaking (FR-024, SC-006):

- `PollParticipantViewDto` (participants and visitors): poll details, proposed times, per-time totals,
  `me` (own row), and `rows` depending on visibility — *Everyone*: name, role, answers, comment; *Anonymous*:
  label "Participant n", answers, comment, nothing else; *Hidden*: no rows. Invited-only + unrecognised
  visitor: no rows and no totals. Never contains emails, participant ids, link data, invite status,
  activity, or anything about the owner's calendar.
- `PollOrganizerViewDto` (owner, co-organizers): all rows with id, name, email, role, invite status,
  answers, comments, claims, plus activity. Fetched by a separate procedure.
- Anonymous ordering: rows are ordered by `HMAC(poll.anonymizationKey, participant.id)`; labels are the
  position in that order. Stable between requests, unrelated to creation order, and no identifier or
  timestamp is delivered for other rows.
- "View as participant" (FR-026): the organizer's client fetches both DTOs up front and toggles locally.
  The preview request can only lower entitlements.
- Owner calendar (FR-025): conflict details come from an owner-only authed procedure; co-organizers get a
  boolean per proposed time from a separate procedure; the participant DTO has no such field. The
  availability week view in the editor is available to the signed-in owner only; co-organizers edit times
  with the per-time busy indicator.
- Freshness (FR-027): no shared/server cache of poll views in v1; responses are `Cache-Control: private,
  no-store`; pages are dynamic; the client refetches every 5 s while the tab is visible and immediately after
  its own mutations.

**Alternatives considered**: one payload + client-side hiding (PRD; rejected by spec); server cache keyed by
poll (risk of serving an organizer view to a participant; not needed at this scale).

**Residual, accepted**: per-time totals in Hidden polls and row arrival timing in Anonymous polls let a
participant infer a little about others in very small polls; this is inherent to the modes as specified.
Co-organizers can learn the owner's busy/free state for any time they add as a proposed time; rate-limited
and visible in the poll activity.

## R7. Sign-up sheets under concurrent claims

**Decision**: A claim is two steps.

1. **Reserve** (one short Postgres transaction, the only thing on the 300 ms path): lock the participant row
   then the proposed-time row (`SELECT … FOR UPDATE`, always in that order to avoid deadlocks), re-check
   poll Open + deadline, count the participant's active claims against "times per participant", count the
   time's active claims against its places, insert `PollClaim(status = RESERVED)`. A unique index on
   (`pollTimeId`, `participantId`) blocks double-click duplicates. Commit → respond confirmed/refused
   (FR-038, SC-005).
2. **Book**: immediately afterwards, outside the transaction, the booking is created through R1. Success →
   claim `CONFIRMED` with `bookingId`. Failure → claim deleted, place free again, participant told to try
   again (edge case "Booking for a claim fails"). The work continues past the HTTP response using the
   `waitUntil` precedent already in `next-auth-options.ts`; the poll cron (R10) completes or releases any
   reservation older than 2 minutes, cancelling an orphan booking if the process died between the two writes.

Release: mark claim `RELEASING` under the same locks, cancel the booking through the existing cancellation
path (`handleCancelBooking`), then delete the claim.

**Rationale**: Row locks give a hard guarantee for any number of app instances without new infrastructure
(Redis is optional in this repo). The booking pipeline talks to external calendars and cannot finish in
300 ms, so it must not be inside the lock.

**Deviation to confirm with product**: within 300 ms the participant sees "your place is held"; the booking
itself appears a moment later (typically 1–3 s). The spec's assumption reads the 300 ms as covering
"reserving the place and showing the booking". Doing both synchronously is not achievable with the existing
booking pipeline; the plan treats the reservation as the acknowledgement SC-005 measures.

**Alternatives considered**: count-then-insert (PRD; over-books under load); serializable isolation with
retries (unpredictable latency under a rush); advisory locks (equivalent, less visible in the schema);
seated event types (`seatsPerTimeSlot` gives one shared booking, not "their own booking", and has no
per-participant limit).

## R8. Finalizing exactly once

**Decision**: Compare-and-set on the poll row: `UPDATE Poll SET status = 'FINALIZING' WHERE id = ? AND
status = 'OPEN'`. Only the request that changes one row proceeds to create the booking; then
`FINALIZED` + `bookingId`. Failure → back to `OPEN`. A second attempt gets "already finalized / being
finalized" (FR-034). `FINALIZING` is internal: it is presented as Open-but-locked and refuses answers.
The cron (R10) recovers a `FINALIZING` poll older than 5 minutes (adopts an existing booking on the backing
event type, else reverts to Open). Manual finalize and auto-finalize share this code.

**Alternatives considered**: `Booking.idempotencyKey` alone (the handler derives it itself; not under our
control); a lock table (more moving parts for the same effect).

## R9. Check against my calendar (server-side fetch of a visitor-supplied address)

**Finding**: `packages/lib/ssrfProtection.ts` exists but is unsuitable as-is: on self-hosted instances it
allows every HTTP(S) destination including private addresses, it lets DNS failures pass, it does not pin the
connection to the address it checked, and nothing re-checks redirects. The ICS Feed app
(`packages/app-store/ics-feedcalendar/lib/CalendarService.ts`) uses a bare `fetch(url)`.

**Decision**: A dedicated `SafeCalendarFetcher` in the polls slice (reusing `isPrivateIP` /
`ipaddr.js` from `packages/lib`), with these rules (FR-043–FR-045):

- Accept `https://` and `webcal://` (rewritten to `https://`) only. Reject credentials in the URL and
  non-default ports unless the host:port is on the admin allow-list. Reject IP-literal hosts unless
  allow-listed.
- Refuse the instance's own hostnames (`WEBAPP_URL`, `WEBSITE_URL`, `NEXTAUTH_URL`, booker URL).
- Resolve the hostname ourselves; if **any** returned address is not a public unicast address (loopback,
  private, link-local, unique-local, CGNAT, reserved, IPv4-mapped/NAT64/6to4 forms of those), refuse —
  unless the hostname is exactly on the allow-list. DNS failure = refuse. Cloud metadata endpoints and
  link-local addresses are refused even if allow-listed.
- Connect with `node:https` using a custom `lookup` that returns only the vetted address, so the connection
  cannot be re-pointed between check and use (DNS rebinding).
- Redirects are followed manually, at most 3, each hop passing all rules again; no cookies or auth headers.
- One 10-second deadline for the whole chain; stream the body and abort past 5 MB; request identity encoding.
- Each hop is tagged `public` or `allowlisted`. Outcomes:
  - `ok` → busy/free per proposed time.
  - `blocked` → generic "this address can't be checked"; nothing was fetched; no detail.
  - `unreadable` → "We couldn't read this as a calendar"; the first 300 characters (control characters
    stripped, rendered as text) **only** when every hop was `public`. For any allow-listed hop: no preview,
    and connection errors, timeouts and non-calendar replies all map to the same message.
  - `too_large_or_slow`.
- The URL and the calendar content are never stored or logged; the log line has host, outcome, duration,
  bytes (FR-042). The call is a mutation (URL in POST body).
- Admin allow-list entries are exact lower-case hostnames with optional port; no wildcards.
- ICS parsing: `ical.js` (already a dependency), expanding recurrences only inside the poll's time range
  with an iteration cap; transparent/cancelled events are ignored.
- "Use my connected calendars" (FR-046): signed-in user only, their own credentials, via the existing
  `getBusyCalendarTimes` (`packages/features/calendars/lib/CalendarManager.ts`).
- Disabled instance-wide by the admin switch (FR-051); the procedure refuses and the UI hides the option.

**Alternatives considered**: reuse `validateUrlForSSRF` then `fetch` (bypass on self-hosted, TOCTOU, no
redirect re-check); a blanket "allow private ranges" switch (re-creates the PRD problem); adding `undici`
with a custom dispatcher (new dependency; not needed).

## R10. Background work: deadlines, auto-finalize, clean-up

**Decision**: One cron route `apps/web/app/api/cron/polls/route.ts`, authenticated like the other cron
routes (`CRON_API_KEY`), scheduled every minute in `apps/web/vercel.json` (self-hosters call it from their
scheduler like the existing crons). It: closes polls whose deadline passed (auto-finalizing group polls per
FR-035 through R8, skipping past times), sends the owner's deadline reminder (24 h before) and "closed
without a booking" notice, expires pending answers (24 h), completes/releases stale reservations (R7),
recovers stale `FINALIZING` (R8), and prunes expired sessions and rate-limit buckets. It does nothing while
the feature is off. The Open/deadline rule itself is enforced on every write against the clock, not by the
cron (FR-007).

**Alternatives considered**: Tasker tasks with `scheduledAt` per poll (must be re-scheduled on every deadline
edit and cancelled on delete; more state for no gain); Trigger.dev (off by default on self-hosted).

## R11. Limiting abuse (emails, calendar checks, link guessing)

**Finding**: `packages/lib/rateLimit.ts` is a no-op unless `UNKEY_ROOT_KEY` is set, which self-hosted
instances normally do not have. `getIP` trusts forwarding headers.

**Decision**: A small Postgres fixed-window counter (`PollRateLimitBucket`) behind `PollRateLimitService`,
always on, with the existing Unkey limiter (`checkRateLimitAndThrowError`) layered on top where configured.
Keys are hashes (no raw email/IP stored). Initial limits: emails to one address per poll 3/hour and 10/day;
emails triggered by one visitor 10/hour; invitations per poll bounded by the participant limit; calendar
checks 5/min and 30/hour per visitor, 120/hour per poll; link redeem failures 10/min per visitor per poll;
claims 20/min per participant. Per-address and per-poll limits are the real control; per-visitor (hashed IP)
limits are best-effort because the IP can be shared or forged behind misconfigured proxies.

**Alternatives considered**: Unkey only (silently unlimited on self-hosted); Redis (optional in this repo).

## R12. Instance settings and the feature switch

**Decision**: The on/off switch is a global feature flag `meeting-polls` in the existing `Feature` table,
seeded **enabled** by migration (FR-050; pattern in `agents/rules/data-prisma-feature-flags.md`), added to
`AppFlags` in `packages/features/flags/config.ts`, toggled from the existing admin flags screen and from the
new admin polls page. Limits, the calendar-check switch and the allowed internal hosts live in a single-row
table `PollInstanceSettings` edited at `/settings/admin/polls` through `authedAdminProcedure` (FR-051).
When the flag is off every poll procedure answers NOT_FOUND, poll pages return `notFound()`, navigation
entries and the booking-page link disappear, and the cron idles; data is untouched.

**Alternatives considered**: environment variables (not changeable by the instance admin in the UI);
`Deployment` table columns (unrelated single-row table).

## R13. Booking history and poll activity

**Finding**: the booking-audit producer (`BookingAuditProducerService.queueCreatedAudit`, actors in
`packages/features/booking-audit/lib/makeActor.ts`) exists, but nothing in this repository queues a
`CREATED` audit when a booking is created.

**Decision**:
- `PollBooking` (authoritative link) stores, per booking created from a poll: poll, booking uid, kind
  (finalize / claim), on whose behalf (owner), trigger (`OWNER`, `CO_ORGANIZER`, `PARTICIPANT`,
  `AUTO_DEADLINE`) and the triggering participant. Release/cancel records who released.
- The poll service queues booking-audit entries itself for poll bookings (created, cancelled) with the real
  actor — user actor for the owner, guest actor (name + email) for a co-organizer or participant, system
  actor for the deadline — and a new optional `poll` object in `BookingAuditContextSchema`
  (`publicId`, `onBehalfOfUserUuid`, `trigger`). The booking history view renders "Created through poll …
  by …" (FR-052).
- `PollActivity` rows back the management panel list (FR-053).
- The poll reference put into `Booking.metadata` (`pollId` = public id) is informational, for webhooks
  (US3-8). Booking metadata is accepted from the public booking request body, so it is **never** used to
  decide whether a booking belongs to a poll; `PollBooking` is.

**Alternatives considered**: record the owner as actor (PRD; rejected by spec); a new `BookingAuditSource`
enum value (schema churn in audit enums for no extra information).

## R14. Emails

**Decision**: New templates in `packages/emails` following the existing `BaseEmail` + React template
pattern: invitation, personal link, confirm answers, co-organizer, finalized (with an `.ics` attachment via
the `ics` package already in use), deadline reminder / closed notice to the owner. Booking confirmation and
cancellation mails are the existing ones. All user-provided text is rendered as text; subjects have line
breaks stripped; names pass `sanitizeDisplayName` (FR-028). Every send goes through `PollRateLimitService`
(R11). Email bodies with secrets are never logged.

## R15. Export

**Decision**: CSV built on the server from the organizer DTO. `packages/lib/csvUtils.ts#sanitizeValue` only
handles quoting, so the poll export adds formula neutralisation: any cell starting with `=`, `+`, `-`, `@`,
tab or carriage return is prefixed with `'` before quoting (FR-009).

## R16. Discovery, embedding, real-time

- **Booking-page link** (FR-048): the public profile loader asks one question — latest poll per source event
  type where `showOnBookingPage`, Open, "Anyone with the link", deadline not passed — and renders
  "Vote on a time →". Nothing else on the instance lists polls (FR-047). Poll pages send `noindex`.
- **Embed** (FR-049): `/poll/[publicId]/embed` using the existing `WithEmbedSSR` pattern
  (`apps/web/app/WithEmbedSSR.tsx`); participant actions only; link to open the full page for organizers.
- **Updates within 10 s** (FR-027): polling (R6). No websocket infrastructure exists in the repo.
- **QR code**: `qrcode` is already a dependency of `apps/web`.
- **Time zones**: times are stored in UTC; display uses the viewer-selected zone with `@calcom/dayjs` on the
  poll page (genuine time-zone need per `performance-dayjs-usage`); server-side arithmetic uses native
  `Date`/`date-fns`.

## R17. Measurement (FR-054, FR-055)

**Decision**: Metrics are derived from stored facts — `Poll.createdAt`, `sourceEventTypeId`, `finalizedAt`,
`PollParticipant.usedCalendarCheckAt`, `PollClaim.createdAt`, and `PollActivity` entries of type
`DUPLICATE_EMAIL_HELD` (duplicate-participant attempts) — exposed as an admin-only stats query on the admin
polls page. Operational logs use a `polls` sub-logger for create / finalize / claim / calendar-check with ids
and outcomes only.

## R18. Repository rules that constrain the design

- No new npm dependencies (CLAUDE.md "ask first"); everything above uses packages already present.
- Schema changes are unavoidable for a new feature; they are isolated in the first PR.
- Prisma only inside `packages/features/polls/repositories/Prisma*Repository.ts`; services receive
  repositories through the `moduleLoader` DI pattern; `ErrorWithCode` in services, `TRPCError` only in
  routers; DTOs in `packages/lib/dto`; tRPC hooks and components in `apps/web/modules/polls`;
  all strings in `packages/i18n/locales/en/common.json`.
- PRs stay under ~500 lines / 10 code files: the plan lists a delivery sequence.
