# Research: Meeting Polls

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Findings come from reading this repository at commit `ae027bb70e`. Dependencies are not installed in this checkout, so nothing was run. Items that need confirming at runtime are marked **Verify**.

## Existing behaviour that shapes the design

| # | Finding | Where | Consequence |
|---|---|---|---|
| F1 | Every accepted booking gets a unique `idempotencyKey` built from start, end and host. The extension overwrites any key the caller supplies. | `packages/prisma/extensions/booking-idempotency-key.ts` | A second claim on a time with 2+ places fails. See R3. |
| F2 | The booking service needs an event type or a dynamic group link, and applies seats, limits, notice, duration, payment, confirmation and a decoy response for blocked emails. | `packages/features/bookings/lib/service/RegularBookingService.ts` | Polls cannot call it unchanged. See R2. |
| F3 | Rate limiting does nothing without `UNKEY_ROOT_KEY`, and fails open on errors. | `packages/lib/rateLimit.ts` | Most self-hosted instances have no limits. See R9. |
| F4 | On self-hosted instances the SSRF helper allows private addresses. It checks DNS separately from the connection and accepts DNS failures. | `packages/lib/ssrfProtection.ts` | It cannot meet FR-056. See R11. |
| F5 | Booking codes are derived from the email address alone, so the same code works on any poll and in any browser. | `packages/features/auth/lib/verifyEmail.ts` | It cannot meet FR-014. See R7. |
| F6 | Task payloads are written to the console, and the queue has no lock between overlapping runs. | `packages/features/tasker/repository.ts`, `task-processor.ts` | Payloads hold ids only, and handlers take a lease. See R5. |
| F7 | `docker-compose.yml` has no scheduler. Only `vercel.json` calls `/api/tasks/cron`. | repository root, `apps/web/vercel.json` | Deadlines and retries need a documented scheduler. See R6. |
| F8 | Nothing calls the booking audit producer. It and its consumer also skip bookings without an organization, which is every personal booking here. | `packages/features/booking-audit/lib/service/` | FR-069 needs changes there. See R14. |
| F9 | Guest-list hiding depends on the event type having seats. Google and Office 365 can hide guests; the other calendar apps have no such option in this code. | `packages/app-store/*/lib/CalendarService.ts`, `packages/lib/CalEventParser.ts` | FR-045 needs its own flag. See R13. |
| F10 | `GET /v2/bookings/:bookingUid` works without signing in. | `apps/api/v2/src/platform/bookings/2024-08-13/controllers/bookings.controller.ts` | Hidden guest lists must be filtered there too. |
| F11 | Session cookies are `SameSite=None` over HTTPS so that embeds work. | `packages/lib/default-cookies.ts` | Another site can send them, so FR-021 needs an explicit check. See R8. |
| F12 | The public profile redirects to the event type when there is only one. | `apps/web/server/lib/[user]/getServerSideProps.ts` | The poll link would never be seen. See R16. |
| F13 | `FeaturesRepository` caches flags in memory for five minutes. | `packages/features/flags/features.repository.ts` | Switching polls off would lag. See R17. |
| F14 | `CancelBooking` refuses event types with cancelling disabled, and seated bookings need a seat reference. | `packages/features/bookings/lib/handleCancelBooking.ts` | Unclaiming needs care. See R4. |
| F15 | Google and Office 365 can already return event titles in `overlay` mode without the cache, but do not fetch privacy markers. | `getAvailabilityWithTitles` in both apps | Extend for FR-030. See R12. |
| F16 | The CSV helper does not neutralise formulas. | `packages/lib/csvUtils.ts` | FR-033 needs a poll-specific step. See R19. |

## Decisions

### R1. Code placement and API

- **Decision**: Business logic goes in a new slice, `packages/features/polls`. Endpoints form a new tRPC router, `viewer.polls`. UI goes in `apps/web/modules/polls`, with thin pages under `apps/web/app`.
- **Rationale**: This follows the repository's vertical-slice and dependency rules. `packages/features` must not import tRPC.
- **Alternatives considered**: Extending `packages/features/bookings` would mix two domains. REST route handlers would duplicate session, error and validation handling.

### R2. How poll bookings are created

- **Decision**: Add `PollBookingService`. It inserts the accepted booking in the same database transaction as the claim or finalization. A separate `PollBookingFulfilmentService` then does the external work with the existing building blocks: `EventManager`, `sendScheduledEmailsAndSMS`, `getWebhooks`/`sendPayload`, `scheduleTrigger` and `scheduleNoShowTriggers`. Finalizing and claiming share this path.
- **Rationale**: Limits and "one booking per poll" only hold if the booking and the poll change commit together (FR-043, FR-048, FR-049). The regular service opens its own transaction and calls external providers inline, which also breaks the 300 ms target. "Normal booking process" (FR-042) is met by producing the same booking row, events, emails and webhooks. A parity test compares both outputs so they do not drift.
- **Alternatives considered**:
  - *Call `RegularBookingService` with bypass flags*: it would need about eight new flags in a 2,700-line handler, still not be atomic, and still not support polls without an event type.
  - *Create a pending booking and call `handleConfirmation`*: this is close, but it swallows email and webhook errors, has no retry steps, and drops the poll reference from the webhook.

### R3. Booking uniqueness

- **Decision**: Change the Prisma extension to keep a key supplied by the caller. Polls supply `uuidv5("poll-claim:<claimId>")` or `uuidv5("poll-finalize:<pollId>:<finalizeSequence>")`. Poll booking uids are random, not based on host and time.
- **Rationale**: This allows several bookings at one time for one host, and still gives a database-level guard against repeats. `BookingRepository` already passes a key for managed reassignments, so the implementer must confirm that path is unaffected.
- **Alternatives considered**: Storing no key loses the guard. One shared booking per time contradicts FR-049, which requires a booking per participant.

### R4. Preventing overbooking and freeing places

- **Decision**: Claims run in a short transaction that locks rows in a fixed order: poll (shared), participant (exclusive), time (exclusive). It then counts and inserts. A claim occupies a place only while its booking is accepted, so the count joins `Booking.status`. Nothing external happens while locks are held.
- **Rationale**: Locking the participant enforces the per-person limit across devices, and locking the time enforces places. Reading booking status means every cancellation route frees the place without a hook (FR-052). This matters because at least eight code paths can cancel a booking.
- **Moved bookings**: `saveBooking` in `createBooking.ts` gets one hook, inside its existing transaction. When a poll booking is rescheduled, the claim or poll points to the new booking and the claim is marked moved. A moved claim frees its place but counts towards the participant's limit.
- **Reschedule requested**: a booking cancelled with `rescheduled = true` frees the place but still counts for the participant until it is rebooked or a manager releases it.
- **Unclaiming**: uses `BookingCancelService`. A new option in `CancelBookingMeta` allows cancelling when the event type disables it. The option must not be added to `bookingCancelInput`, because that schema is filled from the public request body.
- **Seated or hosted source event types**: the booking is not linked to the event type, because cancelling and slot counting would treat it as a seat booking. The poll keeps its own link.
- **Alternatives considered**: Serializable isolation causes retry storms when 50 people claim one place. Pre-created place rows with `SKIP LOCKED` complicate limit changes. Redis locks would add a required service.

### R5. External work after a claim or finalization

- **Decision**: The transaction also inserts a `Task` scheduled 30 seconds ahead and a `PollBookingFulfilment` row. After commit, the same process starts the work at once with limited concurrency. If the process dies, cron picks the task up. The fulfilment row records finished steps and a lease.
- **Order**: integrations, emails, webhooks and triggers, audit. Booking status is checked before starting and again after integrations. If the booking was cancelled in between, the created events are removed.
- **Retries**: at least one minute apart. Integrations are tried three times. If they still fail, emails and webhooks go out with the usual "app failed" status. Later steps are tried up to 10 times in total.
- **Rationale**: Success is reported before slow providers respond (FR-050), and an interrupted claim leaves either both records or neither.
- **Known limit**: a crash after a provider creates an event but before its reference is saved can create a duplicate external event. The stable iCal UID reduces this but does not remove it.
- **Alternatives considered**: `after()` from Next.js is unavailable because this repository serves tRPC from `pages/api`. Trigger.dev is optional here and cannot be required.

### R6. Deadlines, opening times and reminders

- **Decision**: Every write compares the opening time and deadline with the database clock, so no job is needed for correctness. A `pollDeadline` task closes or auto-finalizes, and a `pollDeadlineReminder` task runs 24 hours before. Loading an overdue poll also starts the deadline work. Handlers re-read the poll, so a changed deadline makes an old task harmless.
- **Rationale**: This meets the 19:00 opening scenario and the "refused after deadline" rule even if cron is late.
- **Operations**: add an optional `cron` service to `docker-compose.yml` that calls `/api/tasks/cron` every minute, and document it. Add the missing `CRON_SECRET` to `.env.example`. Without a scheduler, reminders do not send and auto-finalize waits for a visit.
- **Alternatives considered**: A dedicated cron route would be one more thing for self-hosters to configure.

### R7. Personal links, remembered browsers and codes

- **Personal link decision**: `/poll/<uid>#k=<participantUid>.<mac>`, where the MAC is HMAC-SHA256 over the participant and its `linkVersion`, with a key derived from `NEXTAUTH_SECRET` by HKDF. The page sends it by POST, then removes the fragment from the address.
  - Fragments never reach servers, access logs or referrers. Mail scanners that only fetch the URL cannot confirm the address.
  - The link is never stored and can be derived when an email is retried. Raising `linkVersion` cancels old links.
- **Remembered browser decision**: one HttpOnly cookie holds a random 256-bit id. The database stores its SHA-256 hash and which participant it stands for on each poll, for up to 180 days. Deleting those rows ends access immediately.
  - One cookie per poll was rejected because people with many polls would exceed header size limits. Signed stateless cookies were rejected because they cannot be revoked per browser.
- **Code decision**: six random digits, stored only as an HMAC, tied to poll, browser and address. They expire after 15 minutes. The attempt counter is raised atomically before comparing, to a maximum of 5. A new code replaces the previous one.
- **Pending answers decision**: they stay in the page and `sessionStorage`, and are sent again with the code. The server does not store unconfirmed data for existing rows.
- **First confirmation**: other remembered browsers for that row are removed, and the current one is kept.
- **Who wins if several identities apply**: the owner's session always gives management. Otherwise a browser remembered for this poll wins over the signed-in email, because it follows an explicit act. "Not you?" clears it.

### R8. Requests from other websites

- **Decision**: All poll mutations use a procedure that requires an `Origin` header matching the instance (`WEBAPP_URL` or the request host) and refuses a missing one. Full poll pages cannot be framed (`frame-ancestors 'self'`). The embed route can be framed but offers participant functions only.
- **Rationale**: Cookies must be `SameSite=None` in embeds, so the cookie alone is not enough. Blocking framing prevents clickjacking of management controls.
- **Cookies**: the full page sets `SameSite=Lax`. The embed uses a separate `SameSite=None; Secure; Partitioned` cookie. If the browser blocks it, the participant uses a link or code.
- **Alternatives considered**: CSRF tokens add state and do not improve on an origin check for JSON POST requests.

### R9. Abuse limits

- **Decision**: Add a small PostgreSQL fixed-window counter, `PollRateLimit`, updated with one atomic upsert. Keys are hashed. If the counter fails, code requests, invitations and calendar checks are refused, while saves and claims continue.
- **Rationale**: It works on every instance (F3). Limits apply mainly per browser, participant, poll and target address, with a high network ceiling so that a school on one address is not blocked (FR-068). `getIP` trusts headers that clients can forge without a proxy, so the network limit is only a backstop.
- **Values**: listed in [contracts/trpc-polls.md](./contracts/trpc-polls.md#abuse-limits).
- **Alternatives considered**: Unkey and Redis are optional services here. In-memory counters fail with several processes.

### R10. Visibility

- **Decision**: One pure function, `projectPollForParticipant`, turns full poll data into what a participant may receive. The server applies it before sending. The browser applies the same function for a manager's "View as participant". Return types differ for managers and participants, and participant output is parsed with a strict Zod schema.
- **Rationale**: One implementation keeps the preview truthful and instant (FR-032). The strict schema makes an added field fail rather than leak.
- **Caching**: poll responses are `private, no-store` and no shared server cache is used, so versions cannot mix (FR-031).
- **Details that are easy to miss**:
  - Other rows get response-local keys such as `p3`, never database ids.
  - An invited person without a name appears as "Invited guest", never as part of their email.
  - Anonymous polls do not list invited people who have not answered.
  - "Outside availability" and conflict markers go only to managers.
  - The booking uid goes only to managers and attendees, because it gives access to the booking page.

### R11. Calendar check

- **Fetch decision**: a dedicated `SafeCalendarFetcher` uses `node:https`/`node:http`. It resolves the name, checks every address, and connects only to a checked address while keeping the original name for TLS. Each redirect repeats the whole process. The existing SSRF helper is not used or changed.
- **Address rule**: allow only ordinary public unicast addresses, instead of listing blocked ranges. IPv4 embedded in IPv6 (mapped, NAT64, 6to4, Teredo) is decoded and checked. The instance's own host names and interface addresses are refused.
- **Always refused, even if approved**: link-local, unspecified, multicast and broadcast addresses, and known metadata addresses outside the link-local range (`fd00:ec2::254`, `100.100.100.200`, `168.63.129.16`, `192.0.0.192`).
- **Ports**: 80, 443, 8080 and 8443 for public hosts. Approved hosts use the approved port, or 80 and 443 if none is given.
- **Other limits**: no credentials in URLs, no cookies, no compressed responses, no proxy from the environment, and one 10-second and 5 MB budget for the whole check.
- **Timing**: failures are padded to at least 1.5 seconds, so a fast refusal does not reveal an internal name.
- **Parsing decision**: a new parser uses the existing `ical.js` 1.5. It first splits the text into events and drops non-recurring ones outside the poll's range. It then parses in batches and yields between them, so a 5 MB file does not stall claims.
- **Why not reuse the ICS Feed parser**: it treats free events as busy, starts recurrences at the wrong point for multi-week intervals, uses fixed offsets, and fetches without limits.
- **Time zones**: `TZID` uses IANA names or the `windows-iana` package already used by the Office 365 app. Floating and all-day events use the participant's zone. An unknown zone falls back to the file's own `VTIMEZONE`.
- **Incomplete results**: if an event cannot be expanded within limits, affected times are returned as "unknown" and left blank, never as free.
- **Alternatives considered**: the global `fetch` cannot pin the address without adding `undici` as a dependency.

### R12. Owner conflicts

- **Decision**: a separate manager-only query, `polls.conflicts`, uses the uncached `overlay` mode on every request. Google requests also select `visibility` and Office 365 requests `sensitivity`. `EventBusyDate` gains optional `isPrivate` and `calendarExternalId`. Private events, and calendars that do not return titles, show as "Busy".
- **Rationale**: keeping it out of the main poll response lowers the risk of a leak and keeps page loads fast. No cache means the data is always within the 10-second limit.
- **Follow-on**: the comments saying `overlay` is only for the calendar's owner must be updated, since co-organizers will see these results (a stated spec assumption).
- **If a calendar fails**: the panel says conflicts could not be checked. It must not show "no conflicts".

### R13. Hidden guest lists

- **Decision**: add `Booking.guestListHidden` and `CalendarEvent.guestListHidden`. A shared helper replaces the scattered seat-based checks. It covers emails and their ICS files, calendar invitations and descriptions, the booking page, the bookings list for attendees, and API v2 reads.
- **Calendars that cannot hide guests**: `CalendarManager` leaves attendees off the event for every app except Google and Office 365. Attendees still receive their own emailed ICS file. If a manager chooses to show attendees, the flag is false and invitations work as usual.
- **Rationale**: the flag must be stored, because rescheduling, cancelling and adding guests rebuild the event from the booking.
- **Finalize questions**: a manager's answers are stored on the poll, not on the booking, because attendees can see booking responses (FR-007).
- **Alternatives considered**: marking the booking as seated would change cancellation, links and slot counting.

### R14. Booking history

- **Decision**: poll code queues audit entries with the real actor: `makeUserActor`, `makeGuestActor` or `makeSystemActor`. The audit context gains an optional `pollUid`. When it is present, the producer and consumer record the entry even without an organization. The history tab also appears for the owner when a booking has a poll reference.
- **Rationale**: this delivers FR-069 without switching on auditing for unrelated bookings.
- **Alternatives considered**: removing the organization rule for all bookings is a wider product change.

### R15. Webhooks

- **Decision**: booking `metadata.pollUid` is set when the booking is created, and added explicitly to created, rescheduled, cancelled, reschedule-requested and meeting started/ended payloads.
- **Security**: `metadata` can be supplied by the public booking API, so it is never used to find or authorise a poll. Database relations are used instead.

### R16. Booking page link

- **Decision**: a query returns the newest eligible poll per visible event type. If any exists, the profile page does not auto-redirect to its only event type.
- **Eligibility**: status open, opening time reached, deadline not passed, "Anyone with the link", listed, feature on.
- **Route conflict**: `/poll/<uid>` takes precedence over `/[user]/[type]` for a user named `poll`. Release notes tell administrators to check for that username, and new sign-ups with it are refused.

### R17. Feature switch and settings

- **Decision**: the first migration inserts the `meeting-polls` flag switched off, so unfinished work stays hidden. A migration in the final PR switches it on for new and upgraded instances. Polls read it through `PrismaFeatureRepository` without a cache. Other settings live in a single-row `PollInstanceSettings` table, edited at `/settings/admin/polls`.
- **Rationale**: switching off takes effect on the next request (FR-067). The flags table stores only booleans.

### R18. Embed

- **Decision**: register `<cal-poll>` in `embed-core`. It calls the existing `inline` instruction with `poll/<uid>`, which loads `/poll/<uid>/embed`. The embed always receives the participant view, even for the owner.
- **Alternatives considered**: a separate script would duplicate resizing and theming.

### R19. Untrusted text and exports

- **Decision**: poll text is rendered as React text, never through `markdownToSafeHTML` or `Info` with `formatted`. When a poll description becomes a booking description, Markdown characters are escaped because booking emails render Markdown. Exports prefix cells starting with `=`, `+`, `-`, `@`, tab or carriage return with an apostrophe, then apply the existing quoting.

### R20. Emails

- **Decision**: add six templates that follow the existing class plus React pattern. One-time codes are sent inline, since only a hash is stored. All other poll emails go through a `pollEmail` task that carries ids, and links are derived when sending.
- **Verify**: `_base-email.ts` error logging must not print message bodies.

### R21. Product measures

- **Decision**: calculate most measures from poll tables. Add `PollDailyMetric` counters for events that leave no row, such as answers started and calendar check results. Show them on the admin polls page. Nothing is sent outside the instance.

### R22. Testing and load

- **Decision**: Vitest unit tests for pure logic, integration tests against PostgreSQL for locking, Playwright for the user stories, and a Node script for the load test. No new load-testing tool is added.
- **Rationale**: mocked Prisma cannot show that locks work, so SC-003 needs a real database.

## Dependencies

No package new to the repository is needed. `ical.js` 1.5.0, `ipaddr.js` 2.3.0, `qrcode` 1.5.1, `p-limit` 6.2.0 and `windows-iana` are already used. `packages/features/package.json` must declare the ones it starts importing, at the same versions.

## Open points

No "NEEDS CLARIFICATION" items remain. These need a person's agreement:

1. The ten deviations from the PRD listed in the spec (Marisol Ventura and Kwame Asante).
2. Schema changes and changes across several packages, which `AGENTS.md` lists as "ask first".
3. Seated source event types: poll bookings will not trigger webhooks set on that event type, only the owner's user-level ones (R4).
