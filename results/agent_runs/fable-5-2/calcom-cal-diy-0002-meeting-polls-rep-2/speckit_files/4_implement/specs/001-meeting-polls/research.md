# Phase 0 Research: Meeting Polls

**Feature**: `001-meeting-polls` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

Nobody was available for clarification. Every open point below was decided from the
specification and from what the repository actually contains today. File references are
to the state of the checkout at planning time. Items marked **Verify during
implementation** are facts the plan depends on that were read from code but not
exercised.

No `NEEDS CLARIFICATION` markers remain.

---

## R1. How poll bookings are created

**Decision**: A new `PollBookingService` (in `packages/features/polls`) creates the
`Booking` row and its `Attendee` rows itself, **inside the same database transaction**
that finalizes the poll or records the claim, with `status = ACCEPTED`,
`eventTypeId = null`, the poll's own title, description and location, and
`metadata.pollId`. After the transaction commits, the standard post-acceptance pipeline
`handleConfirmation` (`packages/features/bookings/lib/handleConfirmation.ts`) is run for
that booking. That function is what the existing "organizer confirms a pending booking"
and "payment succeeded" paths already use, and it performs calendar event creation on
the owner's destination calendar, conferencing, booking references, the normal
confirmation emails, scheduled webhook triggers and the `BOOKING_CREATED` webhook.

**Rationale**:

- `RegularBookingService.createBooking` (the public booking entry point) cannot
  express a poll booking. It requires an event type, always computes the title with
  `getEventName`, derives ACCEPTED/PENDING from the event type's
  `requiresConfirmation` and price (`getRequiresConfirmationFlags.ts`), derives payment
  from the event type's price, and models attendees as one booker plus unnamed guests.
  There is no flag to override any of these.
- The spec requires a claim and its booking to succeed or fail together (FR-043),
  a poll to be finalized at most once under simultaneous requests (FR-038), and the
  claim outcome to be settled in under 300 ms at p95 (SC-005).
  `RegularBookingService` performs external calendar and conferencing calls inline,
  which takes seconds and cannot be part of a database transaction. Writing the booking
  row in the same transaction as the claim gives real atomicity and a fast response;
  the slow external effects happen after commit.
- Not linking the source event type (`eventTypeId = null`) is what makes the booking
  independent of that event type's price, confirmation setting, seats, workflows,
  `disableCancelling` and later deletion, as the spec requires (FR-038, edge case
  "Source event type deleted"). `Booking.eventTypeId` is already nullable and
  `handleConfirmation` already types `booking.eventType` as nullable.
- `/reschedule/[uid]` returns 404 for a booking with neither an event type nor a
  dynamic slug (`apps/web/lib/reschedule/[uid]/getServerSideProps.ts`), which matches
  the spec's decision that sign-up bookings are not rescheduled. The `CalendarEvent`
  passed to emails is built with `disableRescheduling: true` so the reschedule link is
  not shown (`packages/emails/src/components/ManageLink.tsx`).

**Alternatives considered**:

- *Call `RegularBookingService` with new server-only override flags.* Rejected: five
  separate overrides inside a 2,700-line handler, no transactional coupling with the
  claim, and no way to meet the 300 ms target.
- *A hidden per-poll or per-owner event type.* Rejected: it would appear in the owner's
  event type list, could be edited (for example given a price), and adds clean-up work.
- *The existing "dynamic" event (`eventTypeId: 0`)*. Rejected: requires
  `allowDynamicBooking`, forces the title "Group Meeting", and still runs inline.
- *Reserve the place first, call the booking service, compensate on failure.* Rejected:
  needs an intermediate "held without booking" state and a reaper, which the spec
  forbids at rest and which is harder to prove correct.

**Consequences and follow-ups**:

- `BookingRepository` gets one generic method that creates a booking with attendees
  inside a caller-supplied transaction. The existing
  `createBookingForManagedEventReassignment` is use-case specific and requires an
  event type; it is not reused.
- Attendee email blocklists that the normal flow applies to guests
  (`BLACKLISTED_GUEST_EMAILS`, watchlist) are applied by `PollBookingService` to every
  attendee before the transaction, so polls cannot be used to bypass them.
- **Verify during implementation**: (a) `handleConfirmation` with
  `booking.eventType = null` end to end (calendar event, conferencing link, emails,
  webhook); (b) `handleCancelBooking` with `eventTypeId = null` (it uses optional
  chaining throughout, and dynamic bookings already take this path); (c) the bookings
  list and booking detail pages render a booking without an event type; (d) the
  attendee cancellation email title, which is recomputed by `getEventName`
  (`packages/emails/email-manager.ts`) and, with no custom event name, becomes
  "{poll title} between {host} and {attendee}".

## R2. When the post-commit effects run

**Decision**: One `PollBookingSideEffectsService.run(bookingId)` wraps
`handleConfirmation`, the booking audit entry and the poll-specific emails. It is
idempotent (it does nothing if the booking already has references or is no longer
ACCEPTED).

- **Finalize (manual)**: run inline and awaited after commit, so the organizer sees
  the result. If it throws, a retry task is queued and the organizer is told the
  booking exists but notifications are delayed.
- **Claim**: the response is returned right after commit. The effects are queued as a
  task on the existing internal tasker (`@calcom/features/tasker`, `Task` table,
  processed by `/api/tasks/cron`), new task type `pollBookingSideEffects`, payload
  `{ bookingId }` only.
- **Auto-finalize**: already runs inside a task; effects run inline there.

**Rationale**: This is the only way to meet SC-005 while still using the normal
confirmation pipeline. The spec's assumption explicitly allows the confirmation email
and the external calendar event to follow shortly after the claim. The tasker is
already an operational requirement of the instance (webhook delivery uses it), has
retries, and needs no new infrastructure. Task payloads are logged by
`TaskRepository.create`, so they carry only ids.

**Alternatives considered**: Trigger.dev (optional infrastructure, not configured on
most self-hosted instances); firing the effects without awaiting them in the request
(lost on serverless and on process restarts).

**Known limit**: the task cron handles about 100 tasks per run, once a minute. Under
the reference load of 400 claims in two minutes, confirmation emails for the last
claims can lag by a few minutes. The claim outcome itself is unaffected.

## R3. Concurrency control

**Decision**: PostgreSQL row locks inside short interactive transactions, issued from
the repository with `SELECT … FOR UPDATE`.

- **Claim**: lock the participant row, then the proposed-time row (always in that
  order), re-read the poll status and deadline, delete this participant's stale claims
  for the time, count active claims for the time and for the participant, insert
  booking, attendee and claim, commit.
- **Finalize**: lock the poll row, require `status = OPEN` and type group, insert the
  booking, set `FINALIZED`, commit. The second concurrent request finds `FINALIZED`
  and is told so.
- **Row creation and invitations**: lock the poll row, count participants against the
  instance limit, insert.
- **Poll creation**: a transaction-scoped advisory lock on the owner id, then count
  open polls against the instance limit.

An "active claim" is a claim whose booking is `ACCEPTED`. Capacity is therefore always
derived from the booking's real status, so a booking cancelled by any route frees the
place even if the clean-up hook (R4) did not run.

**Rationale**: Correctness under simultaneous requests is a hard requirement
(FR-038, FR-042). Row locks give it with five or six statements per claim, well within
300 ms, and need no extra infrastructure. Claims on different times do not block each
other.

**Alternatives considered**: a counter column with a conditional `UPDATE` (cannot
enforce the per-participant limit in the same statement); serializable isolation with
retries (retry storms on a hot time); Redis locks (Redis is optional here).

## R4. Freeing a place when a booking is cancelled elsewhere

**Decision**: Unclaiming calls the normal `handleCancelBooking`. A single call is added
inside `handleCancelBooking`, after the status update, to
`PollBookingLinkService.onBookingCancelled(bookingId)`, which deletes the claim row and
writes a poll activity entry. The call is wrapped so a failure never breaks
cancellation.

**Rationale**: Every cancellation route (cancel link, owner's Bookings list, API)
funnels through `handleCancelBooking`; there is no post-cancel event hook today
(`BookingEventHandlerService` only has created and rescheduled). Because capacity is
derived from booking status (R3), the hook is for tidiness and history, not for
correctness.

**Alternatives considered**: a periodic sweep only (activity entries would be late and
anonymous); a database trigger (not used anywhere in this codebase).

## R5. Poll link identifier

**Decision**: `Poll.publicId` is 16 bytes from `crypto.randomBytes`, base64url encoded
(22 characters, 128 bits), unique. The poll page is `/poll/{publicId}`. The internal
`Poll.id` (uuid) is used for owner pages (`/bookings/polls`), booking metadata and
webhooks, and grants nothing by itself.

**Rationale**: FR-006 requires an identifier that cannot be guessed or derived. The
existing helpers are unsuitable: `generateHashedLink` is uuidv5 of id and time and
`randomString` uses `Math.random`.

**Supporting measures**: `robots: noindex, nofollow` metadata plus an
`X-Robots-Tag: noindex` header and `Referrer-Policy: no-referrer` on `/poll/*`
(the id is a capability and must not leak through the `Referer` of outbound links such
as a location URL); polls are never added to any listing other than the owner's own
list and the opt-in booking page link.

**Risk**: a top-level `poll` folder takes precedence over the `[user]` route, so an
existing account with the username `poll` would lose its public page. The migration
PR checks for such a username and the name is added to the reserved list if one
exists in the codebase at implementation time.

## R6. Personal links and remembered browsers

**Decision**:

- **Personal link**: `{WEBAPP_URL}/poll/{publicId}#k={participantId}.{mac}` where
  `mac = HMAC-SHA256(linkKey, pollId | participantId | linkVersion)`, base64url.
  `linkKey` is derived with HKDF-SHA256 from `CALENDSO_ENCRYPTION_KEY` and a fixed
  label. Nothing secret is stored in the database. Resetting a link is
  `linkVersion + 1`.
- **The secret travels in the URL fragment**, which browsers never send to the
  server. The poll page reads it, removes it from the address bar with
  `history.replaceState` before doing anything else, and sends it in the body of a
  `POST` (`polls.redeemLink`). Opening the link is therefore not a state-changing
  `GET`.
- **Remembered browser**: an `HttpOnly` cookie per poll, value
  `{participantId}.{sessionVersion}.{issuedAt}.{scope}.{mac}` signed with a second
  derived key, `Max-Age` 180 days, `Secure`, `Path=/`, `SameSite=Lax`, with the
  `__Host-` prefix when the instance is served over HTTPS. Every request re-reads the
  participant row and rejects the cookie if the row is gone, belongs to another poll,
  or `sessionVersion` differs. At most 20 poll cookies are kept per browser; the
  oldest is cleared when a new one is set.
- **Two counters** on the participant row: `linkVersion` (invalidates emailed links)
  and `sessionVersion` (invalidates remembered browsers).

| Event | linkVersion | sessionVersion |
|---|---|---|
| First confirmation of the email through a link (FR-021) | unchanged | +1, then a new cookie for this browser |
| Organizer resets the link (FR-023) | +1 | +1 |
| Organizer changes the email (FR-023) | +1 | +1, `emailVerifiedAt` and account link cleared |
| Row made co-organizer (FR-035) | +1 | +1 |
| Co-organizer removed, participant removed (FR-014) | n/a | role and row are read from the database on every request |

**Rationale**:

- Query strings are written to logs in this codebase
  (`defaultResponderForAppDir.ts` records the full `req.url`; Sentry's HTTP
  integration is active). FR-016 forbids personal-link secrets in server logs, so the
  secret must not be in the path or query. A fragment satisfies this without touching
  shared logging code.
- A `GET` that changed state would let email security scanners that pre-open links
  trigger "first confirmation" (FR-021) or consume the link.
- FR-019 requires sending "the row's personal link" to anyone who types a known
  address. If links were random values stored only as hashes, each such request would
  have to rotate the link, letting anyone who knows an address keep invalidating the
  real participant's link. A derived link can be re-sent unchanged.
- No secret at rest means a database read does not yield working links.
- `CALENDSO_ENCRYPTION_KEY` is used rather than `NEXTAUTH_SECRET` because rotating the
  latter is a routine way to sign everyone out and would silently break every link
  already sitting in a mailbox.

**Alternatives considered**: random token with SHA-256 hash stored (rotation problem
above); token stored encrypted (secret at rest); a server-side session table (extra
table and lookups with no benefit over version counters); secret in the query string
with redaction added to loggers (fragile, many log sinks).

**Residual risk recorded**: whoever holds a personal link acts as that participant
(spec edge case). Links do not expire on their own; organizers can reset them.

## R7. Who the viewer is

**Decision**: One function, `resolvePollViewer`, is the only place identity is decided,
and every procedure calls it. Order:

1. **Owner**: a Cal.diy session whose user id equals `poll.userId`, and the request is
   not embed-scoped.
2. **Remembered participant**: a valid poll cookie. The role (participant or
   co-organizer) is the row's current role in the database.
3. **Signed-in participant**: a Cal.diy session whose primary email is verified
   (`emailVerified` set) and equals a row's email. The row is linked to the account.
   This grants participant capabilities only.
4. **Anonymous**.

Typing an email never changes who the viewer is.

**Rationale**: FR-013 and FR-014 require authorisation against the role at the time of
the action; reading role and versions on each request gives that. Rule 3 implements
FR-020 and US3 scenario 3.

**Decision on co-organizers with an account**: management access for a co-organizer is
granted only through a cookie obtained from the emailed link, not through rule 3.
This follows FR-035 and US6 scenario 2 literally ("management access starts only from
the newly emailed link"). A co-organizer who has an account opens the emailed link
once, like everyone else. On instances that do not verify emails, rule 3 never
matches and those users use the link flow.

## R8. Returning participants and the invited-only response

**Decision**: `polls.saveAnswers` from a viewer who is not already that row's
participant, with an email that already has a row: nothing is written, the row's
personal link is emailed (subject to R12 throttles), and the response is
`{ outcome: "LINK_SENT" }`. The answers stay in the browser's `localStorage` under the
poll id for up to 24 hours and are offered for saving after the link is redeemed
(a link from an email normally opens in a new tab, so `sessionStorage` would not
work).

For invited-only polls the plain link offers only "send me my link"
(`polls.requestLink`). The response body is the same fixed message whether or not the
address is on the poll, the email is dispatched without awaiting it, and no row is
ever created on this path.

**Rationale**: FR-019, FR-021, FR-022. Not awaiting the send keeps the response time
from revealing whether the address is invited.

**Accepted by the spec**: on "Anyone with the link" polls, the "open the link from
your email" response reveals to a link holder that the typed address already has a
row. This is inherent to US3 scenario 1.

## R9. Per-viewer payloads

**Decision**: A pure function `buildPollView(poll, viewer)` in
`packages/features/polls/lib` produces the payload, and each role has its own strict
Zod output schema (unknown keys rejected) that the tRPC procedure declares as its
`output`. The function is the only code that turns stored rows into something sent to
a browser.

- Organizers receive the full data and the same pure function is imported by the
  client to compute "View as participant" instantly (FR-031).
- Non-organizers never receive another row's email or database id. Other rows are
  keyed by ordinal position. In Anonymous polls the ordinal is the creation order and
  the name is omitted; the client renders "Participant n".
- Per-time totals are computed on the server for Hidden polls.
- No response is cached anywhere in v1. The `polls` tRPC endpoint sets
  `Cache-Control: private, no-store`, and there is no server-side memoisation
  (FR-030).

**Rationale**: FR-026 to FR-030 and SC-006 are about what is delivered, not what is
drawn. A strict output schema turns an accidental extra field into a server error
instead of a leak, and makes the "inspect everything delivered" test a schema test.

**Alternatives considered**: one payload plus client-side hiding (the PRD's design,
rejected by the spec); separate queries per role with hand-written selects (three
places to keep in step).

## R10. Requests from other websites and the embed

**Decision**:

- Every poll mutation requires an `Origin` header equal to the instance's own origin
  (`WEBAPP_URL`, plus the request's own host) and, when the browser sends it,
  `Sec-Fetch-Site: same-origin`. This is a tRPC middleware on the `polls` router.
- The non-embed poll page is sent with `Content-Security-Policy: frame-ancestors
  'self'` and `X-Frame-Options: SAMEORIGIN`. Only `/poll/{publicId}/embed` may be
  framed.
- The embed route renders participant functions only. Inside the embed the remembered
  browser uses a separate cookie (`SameSite=None; Secure; Partitioned`) carrying
  `scope = embed`. Management procedures refuse embed-scoped sessions and refuse any
  request whose `Referer` path ends in `/embed`, including for the signed-in owner.

**Rationale**: FR-024 and FR-047. There is no CSRF protection on tRPC today and no
`Origin` helper. Requests made by the embedded page carry the instance's origin, so
one check covers both the page and the official embed. Next-auth cookies are
`SameSite=None` on HTTPS (`packages/lib/default-cookies.ts`), so the owner's session
is present inside any frame; blocking framing of the management page and refusing
management from the embed route is what stops an embedding site from steering an
organizer's clicks. A partitioned cookie also keeps an embed session on one site from
being usable from another.

**Verified**: the only `Access-Control-Allow-Origin: *` in `next.config.ts` is scoped
to specific static/embed assets, not to `/api/trpc`. **Verify during implementation**
that no header rule matches `/api/trpc/polls`.

**Limitation**: browsers that block all third-party cookies and do not support
partitioned cookies will not remember a participant inside an embed; they can still
answer once, and return through their emailed link on the full page.

## R11. Check against my calendar

**Decision**: A new `SafeCalendarFetcher` in `packages/features/polls/lib/calendar-check`
built on Node's `https` module, with these rules:

1. Accept `https://` and `webcal://` (rewritten to `https://`). Reject other schemes,
   URLs with embedded credentials, and non-default ports unless the host and port are
   on the admin allow-list.
2. Refuse the instance's own host names.
3. If the host (with port) is on the admin allow-list, skip the address check.
   Otherwise resolve it, and require **every** resolved address to be public unicast
   (IPv4-mapped IPv6 unwrapped; NAT64, 6to4 and Teredo ranges refused). The test is
   "is public unicast", not "is not on a block-list".
4. Connect to the address that was checked, by passing a custom `lookup` to the
   request so there is no second resolution, with the original host name for TLS.
5. Do not follow redirects automatically. For each redirect (maximum 3) repeat
   steps 1 to 4 on the new location.
6. One 10-second deadline for the whole operation, 5 MB body limit enforced while
   streaming (and on `Content-Length` up front), `Accept-Encoding: identity`, no
   cookies, no credentials, fixed user agent, no connection reuse.
7. Parse with `ical.js` in a bounded function: only the window spanned by the poll's
   proposed times, at most 5,000 events, at most 1,000 recurrence iterations per event
   and 20,000 in total, 2-second budget.
8. Return only a Yes/No per proposed time. On failure return one of a fixed set of
   codes (`WEB_PAGE`, `NOT_FOUND`, `ACCESS_DENIED`, `TOO_LARGE`, `TIMED_OUT`,
   `UNREADABLE`). Refused destinations, unresolvable names, connection and TLS
   errors and too many redirects all map to `UNREADABLE`. Refused destinations are
   answered after a short randomised delay so the response time does not single
   them out. Nothing from the response body is ever returned or logged.
9. Log host, outcome, duration and byte count. The URL is sent in a `POST` body and
   is never stored or passed to a logger.

"Use my connected calendars" uses the session user's own busy times through the
existing `BusyTimesService` and returns the same Yes/No shape.

**Rationale**: FR-051 to FR-056, SC-008.

- The existing `validateUrlForSSRF` (`packages/lib/ssrfProtection.ts`) cannot be
  used: on self-hosted instances (`IS_SELF_HOSTED`) it allows any HTTP(S) URL
  including private addresses, it lets DNS failures through, it does not pin the
  resolved address for the connection, and it does not look at redirects. Its
  `isPrivateIP` helper and the already-present `ipaddr.js` dependency are reused for
  range classification.
- The ICS Feed app (`packages/app-store/ics-feedcalendar/lib/CalendarService.ts`)
  fetches with a bare `fetch`, with no destination check, timeout, size limit or
  redirect control, and its parsing is inline in a class that needs a stored
  credential. Its interpretation rules (recurrence through `ical.js` iterators,
  sub-daily rules skipped, transparency not honoured, synthesised time zone) are
  followed so results match, and fixture tests assert parity. The app itself is not
  modified by this feature.
- No new dependency is needed (`ipaddr.js` and `ical.js` are already declared).

**Alternatives considered**: `fetch` with `redirect: "manual"` after a DNS check
(resolves twice, so a hostile DNS server can answer differently the second time);
adding `undici` with a custom dispatcher (new dependency, same result); returning the
first 300 characters on failure (the PRD's design, rejected by the spec).

**Who may call it**: anyone who may answer the poll (on invited-only polls, recognised
participants only), while the poll is open and the admin setting is on.

## R12. Throttling

**Decision**: two layers.

1. `checkRateLimitAndThrowError` with per-call options, keyed by hashed IP and poll
   (row creation, link requests, link redemption, claims, calendar checks, owner
   calendar conflict lookups).
2. Limits stored in the database, which hold even when layer 1 is unavailable:
   - per row: personal-link emails at most once per 10 minutes and 5 per day
     (`linkEmailLastSentAt`, `linkEmailCountToday`);
   - per poll: the participants-per-poll limit bounds rows and invitations;
   - per poll: calendar checks counted in a rolling window on the poll row;
   - per process: at most 2 calendar checks parsing at once.

**Rationale**: FR-050 says "MUST be throttled", but the existing rate limiter is a
no-op when `UNKEY_ROOT_KEY` is not set and fails open on errors, which is the normal
state of a self-hosted instance. The mailbox-flooding and place-exhaustion cases are
therefore bounded by data, not by the optional service. Sign-up places are bounded by
the per-participant claim limit.

**Limitation recorded**: without the rate-limit service there is no per-requester
(IP) throttle, only per-row and per-poll ones. `getIP` trusts forwarding headers, so
per-IP limits also assume a correctly configured reverse proxy.

## R13. Instance settings

**Decision**:

- On/off: a global feature flag `polls`, seeded enabled, using the existing `Feature`
  table and `FeaturesRepository`. It is toggled from the existing admin flags page
  and from the new polls admin page.
- Everything else: a new single-row `PollSettings` table (open polls per user,
  participants per poll, calendar check on/off, allowed internal calendar hosts),
  edited on a new admin page `/settings/admin/polls` through `authedAdminProcedure`.

**Rationale**: Feature flags here are boolean only, and there is no instance settings
store (`Deployment` holds only licence and branding). The flag is the convention for
switching a feature off and already feeds the client flag map used to show or hide
navigation.

**Note**: `FeaturesRepository` caches flags in process for five minutes, so switching
the feature off can take up to five minutes to reach every server process, as for
every other flag. `PollSettings` is read uncached.

**Alternatives considered**: environment variables (not editable by an instance admin
in the product, which FR-049 requires); new columns on `Deployment` (unrelated table).

## R14. Deadlines, reminders and auto-finalize

**Decision**: internal tasker tasks keyed by the poll id as `referenceUid`:
`pollDeadline` at the deadline and `pollDeadlineReminder` 24 hours before it (or one
hour after scheduling when less than 24 hours but more than two hours remain;
skipped below that). Changing or clearing the deadline cancels and re-creates them.
Handlers re-read the poll and act only if it is still open and the stored deadline
has passed, so a stale task is harmless.

Closing answers at the deadline does **not** depend on a task: every write compares
`deadline` with the current time.

Auto-finalize picks the time with most Yes answers, earliest on a tie, with attendees
everyone who answered Yes or If need be, and goes through the same finalize
transaction as a manual finalize. If there is no Yes or the winner is in the past the
poll is closed and the owner emailed.

**Rationale**: `Tasker.create(type, payload, { scheduledAt, referenceUid })` and
`cancelWithReference` already exist and are the simplest "run at time T" here.

## R15. Linking bookings, webhooks and history to the poll

**Decision**:

- `Booking.metadata` gets `pollId` (the internal id) and `pollSource`
  (`finalize` or `claim`). Metadata values must be strings
  (`bookingMetadataSchema`), which these are. `Poll.bookingId` and
  `PollClaim.bookingId` are real relations for queries.
- The bookings list shows a "From poll" link when `metadata.pollId` is present.
- `BOOKING_CANCELLED` payloads, built inline in `handleCancelBooking`, do not include
  booking metadata today. An optional `metadata` field is added to that payload. This
  is an additive, non-breaking change. `BOOKING_CREATED` sent through
  `handleConfirmation` is checked for the same field and extended the same way if
  missing.
- Booking history uses the existing booking audit feature: a new additive
  `BookingAuditSource` value `POLL`, an optional `poll` object on the audit context
  (poll id and the trigger's role), `data.hostUserUuid` set to the owner, and the
  actor set to who actually acted: the owner as a user actor, a co-organizer or
  participant as a guest actor (or user actor when the row is linked to an account),
  and auto-finalize as the system actor.
- The same facts are always written to poll activity, because booking audit is only
  recorded for users with the `booking-audit` feature.

**Rationale**: FR-039, FR-058, FR-059. No new webhook events.

## R16. Public booking page link

**Decision**: the `[user]` page loader adds, per public event type, the `publicId` of
the most recent poll that is open, not past its deadline, "Anyone with the link",
opted in by the owner, and not Hidden. The opt-in can only be set by the owner (not a
co-organizer) and only while those conditions hold; the conditions are checked again
at render time. The event type row on the page is restructured so the "Vote on a
time →" link is not nested inside the existing row link.

**Rationale**: FR-046. The Hidden exclusion follows the independent test of User
Story 8 ("Hidden polls … never appear"). Owner-only because it changes the owner's
public page.

**Limitation recorded**: when a user has exactly one public event type, the `[user]`
page redirects straight to it, so the link is not shown there. This behaviour is not
changed.

## R17. CSV export

**Decision**: the server builds the CSV. A new `sanitizeSpreadsheetCell` in
`packages/lib/csvUtils.ts` prefixes an apostrophe to any cell beginning with `=`,
`+`, `-`, `@`, tab or carriage return, before the existing quoting. Only the polls
export uses it.

**Rationale**: FR-008. The existing `sanitizeValue` escapes quotes, commas and
newlines only. The existing bookings export is left as it is in this feature and the
gap is reported to maintainers separately.

## R18. User-supplied text

**Decision**: fixed length limits validated by Zod at the API boundary and repeated
in the service (title 200, description 5,000, name 100, comment 500, invitation
message 1,000, email 254, at most 30 proposed times, at most 200 invitation lines per
request). Text is rendered as React text nodes on pages and in emails; no Markdown
or HTML rendering, and never through translation interpolation into raw HTML.
Email subjects have line breaks removed. A description prefilled from an event type
is converted to plain text.

**Rationale**: FR-032. Email templates here use `escapeValue: false` for translations
and some components render Markdown, so poll emails use their own components that
only place user text as children.

## R19. Owner's calendar conflicts

**Decision**: a separate management query returns, for the owner, overlapping events
per proposed time (title, start, end, calendar name), fetched live with the pattern of
`calendarOverlay.handler.ts`; for a co-organizer it returns only a boolean per time.
The two shapes are separate strict output schemas. It is never part of the
participant payload and is not cached.

**Rationale**: FR-029. Titles are only available from providers that implement
`getAvailabilityWithTitles` (Google, Office 365); other providers show "Busy". The
calendar name is resolved from the owner's connected calendars and falls back to the
integration name.

## R20. Operational events and product metrics

**Decision**: structured log lines from a `polls` sub-logger for poll created,
finalized, claim and calendar check (ids, outcome, duration; no email addresses, no
links). The product figures in SC-011 are computed from stored data (poll creation
and finalize times, source event type, a "used calendar check" marker on the
participant row, duplicate-address attempts and claims in poll activity) and shown on
the admin polls page.

**Rationale**: FR-061. There is no server-side analytics or metrics facility in the
repository; Sentry and the logger are what exist.

## R21. Technology and placement

**Decision**: follow the repository as it is.

| Concern | Choice |
|---|---|
| Schema | Prisma models and one migration per PR in `packages/prisma` |
| Data access and business logic | `packages/features/polls` (repositories, services, DI modules with `@evyweb/ioctopus`, pure libs) |
| API | tRPC sub-router `viewer.polls`, endpoint `/api/trpc/polls`, handler-per-file |
| Pages, views, tRPC hooks | `apps/web/app/**` and `apps/web/modules/polls/**` |
| Emails | `packages/emails` templates |
| Strings | `packages/i18n/locales/en/common.json` |
| UI | Existing `@calcom/ui` components, the weekly calendar view, `TimezoneSelect`, `qrcode` (already a dependency of `apps/web`) |
| Tests | Vitest unit tests next to sources, `*.integration-test.ts` against a real database, Playwright E2E |

No new npm dependency is required.

**Repository rules that need a human decision** (recorded because nobody was
available): schema changes and changes across several packages are "ask first" in
`CLAUDE.md`. This plan documents them; nothing is changed by the planning step.
