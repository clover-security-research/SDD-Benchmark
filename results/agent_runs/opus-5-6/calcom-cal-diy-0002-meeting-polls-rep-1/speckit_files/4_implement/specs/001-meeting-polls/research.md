# Research: Meeting Polls

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Findings were checked against the code at `ae027bb70e`. No question remains open; items that must be proven by a test or a person are listed in [Risks](#risks-to-verify-during-implementation).

## What the existing code does that shapes this design

| # | Finding | Where | Consequence |
|---|---------|-------|-------------|
| F1 | Every accepted booking gets a unique key from owner + start + end. The extension **overwrites** any key passed in. | `packages/prisma/extensions/booking-idempotency-key.ts` | Two claims for the same time collide. See R2. |
| F2 | The booking handler already separates public `bookingData` from server-only `bookingMeta` (`skipAvailabilityCheck`, `skipEventLimitsCheck`). `POST /api/book/event` sets `bookingMeta` itself. | `bookings/lib/dto/types.d.ts`, `apps/web/pages/api/book/event.ts` | `bookingMeta` is a safe place for poll privileges. See R1. |
| F3 | A spam-blocked booker receives a **fake success** with `id: 0` and no database row. | `RegularBookingService.ts` (`spamCheckResult.isBlocked`) | Polls must treat it as a refusal, or a claim would have no booking. |
| F4 | Calendar, video, email and webhook calls run inline after the booking row is written. | `RegularBookingService.ts` | Claims cannot meet 300 ms unless this part is deferred. See R4. |
| F5 | `handleConfirmation` performs that follow-up for an existing booking, but sets the status to `ACCEPTED` unconditionally. | `bookings/lib/handleConfirmation.ts` | Reused as is, it could revive a booking cancelled in the meantime. |
| F6 | `CalendarEventBuilder.fromBooking` throws when the booking has no event type. | `packages/features/CalendarEventBuilder.ts` | Polls without an event type need a supplied snapshot. |
| F7 | Rescheduling creates a **new** booking, and marks the old one `CANCELLED` with `rescheduled = true`. | `handleNewBooking/createBooking.ts` | Links from polls must move in the same transaction. See R3. |
| F8 | Cancelling honours the event type's `disableCancelling`, required reason and seat rules. | `bookings/lib/handleCancelBooking.ts` | Unclaiming needs a server-only override. |
| F9 | The rate limiter **does nothing** without `UNKEY_ROOT_KEY`, and lets requests through on errors. | `packages/lib/rateLimit.ts` | Most self-hosted installs have no limits. See R9. |
| F10 | Existing emailed codes are time-based codes derived from the address. They are reusable for 15 minutes and are not tied to a browser or poll. | `auth/lib/verifyCodeUnAuthenticated.ts` | Cannot satisfy FR-021. See R6. |
| F11 | On HTTPS the session cookie is `SameSite=None`. Only `/auth/*` and `/signup` send `X-Frame-Options`. | `packages/lib/default-cookies.ts`, `apps/web/next.config.ts` | Poll mutations need an origin check, and the management page must not be frameable. See R8. |
| F12 | The task runner logs whole task payloads, takes no lock on a task, and never deletes tasks. | `packages/features/tasker/*` | No personal data in payloads, and work must tolerate two runners. See R5. |
| F13 | Booking history has no caller in the booking flow, and both its producer and consumer skip bookings without an organization. | `BookingAuditTaskerProducerService.queueTask`, `BookingAuditTaskConsumer.shouldProcessAudit` | FR-074 is not met by queuing an entry. See R12. |
| F14 | Emails, calendar descriptions, ICS files, `/booking/[uid]` and API v2 expose all attendees unless the event type is seated. Anyone with the uid can open the booking page. | `CalEventParser.ts`, `email-manager.ts`, `bookings-single-view.getServerSideProps.tsx`, API v2 `output.service.ts` | FR-052 needs a stored flag that each surface honours. See R11. |
| F15 | A profile with exactly one public event type **redirects** to that event type. | `apps/web/server/lib/[user]/getServerSideProps.ts` | "Vote on a time" would never be seen. See R13. |
| F16 | Google and Office 365 can return busy events with titles. Other calendars return times only. | `getAvailabilityWithTitles` | The conflict title is optional, and the panel falls back to "Busy". |
| F17 | A public tRPC context has no session. `getUserSession(ctx)` resolves it on demand. | `createContext.ts`, `sessionMiddleware.ts` | Poll procedures resolve the session themselves. |

## Decisions

### R1. Poll bookings go through `RegularBookingService` with a server-only context

- **Decision**: Add an optional `trustedBooking` object to `CreateBookingMeta`. It carries the owner id, an event type snapshot, attendees, title, idempotency key, `attendeesHidden`, `pollUid`, a transaction guard (R2) and `deferIntegrations` (R4). After loading the event type, the handler applies the snapshot: poll title, length, location and questions; no confirmation, price, seats, recurrence, team scheduling, booking window or notice. The owner is loaded by id. Contract: [booking-integration.md](./contracts/booking-integration.md).
- **Rationale**: Changing the input once removes the checks FR-047 lists, without adding conditions through a 2,700-line handler. Blocked users, blocked addresses and spam checks still run. A public request cannot reach `bookingMeta`, which satisfies FR-048.
- **Interpretation**: Booking-count and duration limits, and active bookings per booker, are treated as availability rules and are skipped. A sheet of 40 slots would otherwise fail on "5 per day", and polls have their own per-person limit.
- **Alternatives**: *A separate poll booking writer* is faster, but duplicates calendar, video and webhook behaviour. *A hidden event type per poll* leaks into lists, limits and the API. *A flag in the request body* is what FR-048 forbids.

### R2. One transaction decides who gets a place or finalizes

- **Decision**: `saveBooking` already uses a transaction. The guard adds `beforeCreate(tx)` and `afterCreate(tx, booking)` to it.
  - *Claim*: lock Poll (`FOR SHARE`), Participant, then PollTime (`FOR UPDATE`), always in that order. Check status, opening time, deadline, role of the row, both limits. Insert the booking, then the claim.
  - *Finalize*: lock Poll (`FOR NO KEY UPDATE`). Require a group poll that is open or closed and has no booking. Insert the booking, then set `FINALIZED` and the booking id.
  - The idempotency extension keeps a key when the caller supplies one. Claims use `poll-claim:<claim id>` and finalizing uses `poll-final:<poll id>`, hashed as today.
- **Rationale**: The booking and the claim commit or fail together, so a claim without a booking cannot exist. The unique key is a second barrier against two finalized bookings. A cheap check before the handler turns most losers away without taking a lock.
- **Check needed**: `BookingRepository` has one caller path that already passes a key (it is overwritten today). Its result must be shown to be unchanged, or that path must be kept on the generated key.
- **Alternatives**: *Reserve, then book, then attach* can leave orphans after a crash. *Serializable isolation* retries heavily at the 19:00 opening. *A Redis lock* is optional infrastructure here.

### R3. A claim is active only while its booking is accepted

- **Decision**: Free places are counted from claims joined to bookings with status `ACCEPTED`. Nothing hooks into cancellation. For rescheduling, `saveBooking` moves `PollClaim.bookingId`, `Poll.finalBookingId` and `attendeesHidden` to the new booking in its own transaction.
- **Rationale**: Bookings are cancelled from the email link, the Bookings page, API v2 and calendar sync. Deriving the state covers all of them, and a place cannot be freed twice.
- **Also decided**: Only the owner (or calendar sync acting for the owner) may reschedule a poll booking, and "request reschedule" is refused for them. A claim's holder changes times by unclaiming, as the spec says. For finalized polls, one attendee must not move a time the group agreed on.
- **Limitation**: A booking from a poll without an event type has no page on which to pick a new time, so its reschedule action is hidden. The owner can cancel it, or move it in a calendar that syncs back.

### R4. Claims return after the database commit; integrations follow

- **Decision**: With `deferIntegrations`, the handler returns once the booking is stored. The claim row holds the follow-up state (`PENDING`, `PROCESSING`, `DONE`, `FAILED`) with a lease. The scheduled tick (R5) processes them five at a time: calendar and video, then emails, then webhooks, by way of `CalendarEventBuilder.fromBooking` and `handleConfirmation`.
- **Safety**: `handleConfirmation` updates only bookings that are not cancelled. After creating a calendar event, the follow-up checks the booking again and deletes the event if it was cancelled meanwhile. Each finished stage is recorded, so a retry does not repeat it.
- **Personal link**: Rendering that email alone took about 70 ms of the 300 ms, so a row created by a claim is marked `personalLinkState = PENDING` and the tick sends the link. Rows created by answering still get it at once.
- **Connections**: Everything inside a transaction uses that transaction. A read through the shared client waits for a second connection, which a rush of waiting claims never gives back (found by the load test).
- **Measured** (production build, one process, 400 new people in 120 s, database without disk stalls, busy shared machine): median 101 ms, 95% under 284 ms, all claimed. With the database on that machine's shared disk, single writes stalled for up to 2.6 s and 95% took 622 ms or more, so the disk of the database matters more than the code from here on. The two contention tests pass either way.
- **Consequence**: The confirmation screen is immediate. The email and calendar entry normally follow within a minute or two, and within several minutes after a mass opening, because calendar providers limit requests per user.
- **Finalizing** keeps the normal inline path, as it has no such time target.
- **Alternatives**: *Not awaiting the work* loses it on serverless hosts. *One task per claim* would start hundreds of parallel calls to one calendar account.

### R5. Scheduled work is driven by poll state and runs from the existing task cron

- **Decision**: `PollScheduledWorkService.tick()` runs after the task queue in the handler behind `/api/tasks/cron`, isolated so neither can fail the other. It has a time budget and finds due work by query: auto-finalize, deadline reminders, claim follow-ups, unsent invitations, finalized notices, expired codes and rate-limit rows. Every item is taken with a conditional update or lease.
- **Rationale**: Upgraded installs need no new cron entry, which matters because the feature is on by default. When a deadline moves, the query follows it and there is no old task to cancel. Turning the feature off stops everything with one check; unfinished claim follow-ups wait and resume when it is turned on again.
- **Deadline handling**: A passed deadline is computed, not stored, so extending it reopens answering. `CLOSED` is stored only for a manual close or an ended auto-finalize. Reminders remember which deadline they were sent for.
- **Alternatives**: *One `Task` per deadline* hits a unique `(referenceUid, type)` constraint when re-created, and F12 applies. *Trigger.dev* is optional and off on most self-hosted installs.

### R6. Recognition: one browser secret, stored recognitions, own codes

- **Decision**: One random cookie identifies the browser. `PollRecognition` links its hash to one participant row, as confirmed or not, for at most 180 days. The cookie is `HttpOnly`, `Secure` and limited to `/api/trpc/polls`. It is `SameSite=Lax`, or `SameSite=None; Partitioned` when set from an embed.
- **Codes**: Six random digits, stored as a keyed hash, tied to poll, browser and address. They last 15 minutes and are used up by one conditional update. Attempts are counted in the database, so the limit of 5 holds without Unkey. Held answers are stored with the code and deleted with it.
- **Personal links**: `/poll/<uid>#k=<token>` with a 256-bit token, stored only as a hash. The page removes the fragment before doing anything else, then exchanges the token in a POST.
- **Rationale**: Browsers do not send fragments to servers, so the token stays out of access logs and `Referer`. Link scanners cannot use it up. Because only a hash is stored, a resend issues an **additional** link, while a replacement revokes all earlier ones.
- **Alternatives**: *One cookie per poll* grows the header and gives codes no browser to bind to before recognition. *Signed tokens* cannot be revoked on the next request. *A token in the query string* appears in proxy logs.

### R7. Each viewer type has its own data shape

- **Decision**: The server resolves a viewer (owner, co-organizer, participant or visitor), then builds the response from an explicit list of fields for that viewer. There is no full payload to filter. Owner conflicts are a separate organizer-only query.
- **Preview**: "View as participant" runs the same pure projection function in the organizer's browser, which already holds the data. A test asserts that it equals the server's output in all three visibility modes.
- **Anonymous labels**: Each row gets a random unused number when it is created. Rows are sorted by that number. Join order would reveal people, as the order in which answers arrive is easy to observe.
- **Hidden and Anonymous code requests**: The response is the same for every address and is padded to a fixed time, so sending an email cannot be detected by timing. An address that may not answer gets a decoy record that always fails.

### R8. Cross-site protection

- **Decision**: Every poll mutation requires an `Origin` that matches `WEBAPP_URL` or the request's own host, and is refused when the header is missing. `/poll/:uid` sends `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer` and `X-Robots-Tag: noindex`; `/poll/:uid/embed` sends the last two only. Poll API responses send `Cache-Control: private, no-store`.
- **Rationale**: Embeds are frames served from the instance, so their origin matches. The existing CSRF token is deleted after one use, which breaks parallel saves.

### R9. Rate limits work in the database

- **Decision**: A `PollRateLimit` table with fixed windows, incremented by one atomic upsert. Keys are keyed hashes. If the check itself fails, the action is refused.

| Action | Per browser or person | Per email address | Per poll | Per network address |
|--------|-----------------------|-------------------|----------|---------------------|
| Save answers or comment | 30 / 10 min | – | 2,000 / 10 min | 1,000 / 10 min |
| Send code or personal link | 5 / 15 min | 5 / hour, 20 / day across polls | 1,000 / hour | 600 / 10 min |
| Enter code | 5 per code | 20 / hour | – | 1,000 / 10 min |
| Claim or unclaim | 20 / min | – | 2,000 / min | 1,000 / min |
| Calendar check | 10 / 10 min | – | 300 / hour | 60 / 10 min |
| Invitations | 1,000 / day per owner | 3 / day | 2 × participant limit / day | – |

- **Rationale**: SC-005 has 400 families behind one address, so network limits are high and the narrow limits are per browser and per mailbox. A new cookie resets only the browser limit.

### R10. Calendar check uses its own fetcher and reader

- **Decision**: Use `node:http` over a socket that is dialled to the validated address itself, with TLS for the original host name on top. No second lookup can then return another address. Redirects are followed by hand and each is checked again. Only public unicast addresses are allowed, unless host **and** port are approved. Loopback, link-local and cloud metadata addresses are refused even then. Contract: [calendar-check.md](./contracts/calendar-check.md).
- **Bounded reading**: Events are read one at a time with `ical.js`, each inside `vm.Script` with a 50 ms timeout, yielding between events and stopping at a total budget. The `vm` module is used only because it can interrupt a runaway recurrence rule, not as a security boundary.
- **Alternatives**: `validateUrlForSSRF` accepts private addresses on self-hosted installs and ignores DNS failures. The ICS Feed app has no limits and counts free events as busy. A *worker thread* isolates better, but has to survive bundling and the Docker image. It is the fallback if the event loop is held too long.

### R11. Hidden attendees are a property of the booking

- **Decision**: Add `Booking.attendeesHidden` (default `false`), set when a Hidden or Anonymous group poll is finalized. `CalendarEvent` gets the same optional flag.
  - *Emails, SMS and ICS files*: `email-manager` sends each attendee a copy containing only themselves. Shared responses, reply-to addresses and manage links are removed.
  - *Google and Office 365*: use their hide-guests settings, and a description without the attendee list.
  - *Other calendars*: attendees are left out of the event, because most have no such setting. They still receive the emailed calendar file.
  - *Booking page, attendee lists and API v2*: only the owner sees all attendees.
- **Rationale**: Later emails, such as cancellations, are built from the booking long after the poll was finalized or deleted. The flag must not depend on the poll.
- **Alternatives**: *Marking the booking as seated* changes cancelling, rescheduling and later public bookings.

### R12. Booking history and poll activity

- **Decision**: `PollBookingAuditService` writes `CREATED` and `CANCELLED` entries through the existing repositories, with `pollUid` in the entry's context. It does not use the queue, which would drop them (F13). Actors: owner = user; co-organizer = guest; claiming participant = attendee; auto-finalize = system. `PollActivity` is a separate log that organizers see on the poll.
- **Consequence**: Entries are always recorded. The existing history page still depends on the `booking-audit` flag.

### R13. Booking-page link

- **Decision**: The public profile adds `pollUid` to an event type when a qualifying poll exists. It selects only the newest open, listed poll that anyone may answer. The single-event-type redirect is skipped in that case.

### R14. Source event types with special rules

- **Decision**: Only personal event types owned by the user can be a source. If one has seats or recurrence, the poll copies its details but its bookings are **not** linked to it. Otherwise a later visitor could be added as a seat to a poll booking. Event-type webhooks still fire, because subscribers are looked up from the poll's source.
- **Locations** that ask the attendee for an address or phone number are not offered. The default video location is preselected, with a notice.
- **Email verification**: If the source event type requires booker verification, its polls use the code step for every address.

### R15. Emails and notices

- **Decision**: New templates follow the `packages/emails` pattern. Codes are sent immediately. Invitations and finalized notices are sent by the tick, which creates the link token at sending time so that no token waits in a queue.
- **Interpretation of "poll finalized"**: Attendees get the normal booking confirmation with its calendar file. Other people on the poll get the notice with the booked time and a calendar file, without location, link or attendees. Nobody gets both.

### R16. Feature switch, settings and measurement

- **Decision**: A `meeting-polls` flag, enabled for new and upgraded installs from the release migration, read through the cached feature repository, whose cache is cleared when the flag changes. Limits live in a one-row `PollInstanceSettings` table. Aggregates are counters per time bucket in `PollMetric`, written outside the claim transaction, without identities.

## Limits under simultaneous requests

| Limit | How it holds |
|-------|--------------|
| Open polls per user | Transaction-level advisory lock per user, then count |
| Participants per poll | Row lock on the poll, then count and insert |
| One row per address | Unique `(pollId, email)` on the normalised address |
| Places per time, times per person | R2 |
| Edits to the same row | `version` column; a stale save is refused and returns the current row |

## Risks to verify during implementation

| Risk | Check | If it fails |
|------|-------|-------------|
| The booking handler is too slow for SC-005 before it writes the booking | Load test 400 claims in 2 minutes on a production build, before building the sheet UI | Write the booking from the poll service using the shared `buildNewBookingData`, keeping R2 and R4 |
| Waiting claims use up the database connection pool | Load test with 50 claims for one place and the default pool | Shorter lock timeout with one retry, then "please try again" |
| Reading a hostile calendar holds the event loop | Test with 5 MB files and pathological recurrence rules | Worker thread (R10) |
| A surface still exposes attendees (F14) | One test per surface listed in the booking contract | Block release of Hidden and Anonymous finalizing |
| `/poll/...` hides the pages of a user named `poll` | Query for the username before upgrading; release note | Rename the user |
| The task cron is not running on an install | Setup note, and "last scheduled run" on the admin page | Claims are safe, but emails, calendar entries and auto-finalize wait |

## For people to confirm

- The PRD owner still needs to confirm D1–D12 in the spec. This plan adds these interpretations: skipped booking-count limits (R1), owner-only rescheduling (R3), the recipients of the finalized notice (R15), and delayed claim emails (R4).
- Repository rules ask for approval of the changes to `schema.prisma`. Nobody was available, so approval belongs in the review of the first pull request.
