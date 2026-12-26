# Research: Meeting Polls

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

All findings come from reading this checkout (`apps/web` 6.2.0). Nothing was executed: dependencies are not installed in the worktree. R1–R4 resolve the four points the spec left to planning.

## R1. Booking through the normal path, with or without an event type

**Finding**: `RegularBookingService` (`packages/features/bookings/lib/service/RegularBookingService.ts`) always loads an event type, either by id or as the dynamic default event. Confirmation, payment, seats, limits, minimum notice, booker email verification, questions and location are all read from that object. `skipAvailabilityCheck` and `skipEventLimitsCheck` already exist in `CreateBookingMeta`, but nothing skips confirmation. `/api/book/event` passes `req.body` as `bookingData` and builds `bookingMeta` field by field.

**Decision**: Add `RegularBookingService.createTrustedBooking({ bookingData, bookingMeta, trusted })`. `trusted` is a **separate handler argument**, never part of `bookingData` or `bookingMeta`, so no public request can carry it. It holds:

| Field | Purpose |
|---|---|
| `eventType` | In-memory event type built from the poll; replaces the `getEventType` lookup |
| `attendees` | Name, email, time zone, locale and `emailVerified` per attendee |
| `idempotencyKey`, `uidSeed` | See R2 |
| `beforePersist(tx)` | Locks and re-checks inside the booking insert transaction |
| `afterPersist(tx, booking)` | Links the poll or claim, writes activity and history in that transaction |
| `onCommitted(booking)` | Lets the caller answer before calendar, video, email and webhook work |

`buildPollEventType` starts from the source event type if it still exists, otherwise from the default event. It then applies the poll snapshot and neutralises: `requiresConfirmation*`, price and payment apps, seats, recurrence, booking and duration limits, `maxActiveBookingsPerBooker`, period and notice restrictions, `requiresBookerEmailVerification`, `schedulingType`, `disableGuests`. The owner is the only user and host.

**Consequences to handle**

- **Dynamic-booking checks**: with id 0, `loadAndValidateUsers` rejects owners who disallow dynamic booking, and `loadUsers` looks users up by username. A trusted booking uses `eventType.users` and skips both.
- **`dynamicEventSlugRef` / `dynamicGroupSlugRef`** must be null for polls without an event type. `/reschedule/[uid]` then returns not found, so the built event type sets `disableRescheduling` and the Bookings list hides reschedule for these bookings. Cancelling still works.
- **Decoy bookings**: when the spam check blocks the booker, the service returns a fake success (`isShortCircuitedBooking`, id 0). Polls must treat it as a failure. `afterPersist` never ran, so state is already correct.
- **Guest filtering**: guests are reduced to bare emails, and some are silently dropped (`BLACKLISTED_GUEST_EMAILS`, users requiring email verification). Trusted attendees keep their names. Blacklisted addresses are still dropped. Addresses needing verification are kept only if the participant proved the mailbox. Dropped people are returned to the organizer, never silently lost.
- **First attendee is the "booker"**: `checkIfBookerEmailIsBlocked` throws for it. Put a mailbox-proven attendee first where possible. A claim by such a person requires the code step first.
- **Owner as participant**: left out of attendees because they are the host, unless they are the only person selected.

**Event type link**: set `eventTypeId` so per-event-type webhooks, lists and calendars behave normally, **except when the source has seats**. A later public booking at the same start would find the poll booking and add a stranger to it (`eventTypeId` + `startTime` lookup in the service).

**Alternatives considered**: a hidden event type per poll (pollutes lists, limits and API); inserting the booking directly and reusing `handleConfirmation` (a second path that would drift, against FR-048); adding flags to `bookingMeta` (one spread mistake makes them public).

## R2. Duplicate-booking protection against several bookings at one time

**Finding**: two separate collisions, not one.

1. `bookingIdempotencyKeyExtension` (`packages/prisma/extensions/booking-idempotency-key.ts`) overwrites `idempotencyKey` on every accepted create with a hash of start, end and host. The column is unique, so a second claim at the same time fails. So would finalizing over an existing booking with identical times.
2. The booking `uid` is derived from `username:start:Date.now()`. Two claims for one time in the same millisecond get the same unique `uid`.

**Decision**: the extension keeps a supplied key only if it starts with `poll:`; every other caller is unchanged. (`createBookingForManagedEventReassignment` passes a key that is overwritten today, so "keep any supplied key" would alter it.) Keys are `poll:final:<pollId>` and `poll:claim:<claimId>`. The trusted path appends `uidSeed` to the uid seed. Cancelling already clears the key, so a reopened poll can be finalized again.

## R3. Exactly one booking, never overbooked

**Decision**: check and insert in **one database transaction**, the one `saveBooking` already opens. No reservations, no expiry, no clean-up job.

- **Finalize**: `beforePersist` locks the poll row `FOR UPDATE` and refuses if it is finalized. `afterPersist` sets the status and booking id. A failed insert rolls both back.
- **Claim**: `beforePersist` locks poll `FOR SHARE`, then participant, then proposed time `FOR UPDATE`. It re-checks status, opening time, deadline, the participant's existence, both limits and an existing claim. `afterPersist` inserts the claim.
- **Lock order everywhere**: poll → participant → proposed time. Edits lock the poll `FOR UPDATE`, so limits cannot be lowered or a poll closed underneath a claim.
- An unlocked pre-check refuses full times early, so most of a rush never reaches the transaction.

**Active claim**: `releasedAt IS NULL`, and its booking is `ACCEPTED` and still starts at the proposed time. Deriving this from the booking means cancelling from an email, the Bookings list or a reschedule frees the place without hooks in every path. Stale claims are marked released under the lock before inserting. A partial unique index on (time, participant) where `releasedAt IS NULL` is the backstop.

`ErrorWithCode` thrown in the hook survives `getServerErrorFromUnknown` as `HttpError.cause`, so the poll service can tell "full" from "failed". New error codes need entries in `getHttpStatusCode`, which otherwise returns 500.

**Precedent**: `createNewSeat.ts` already uses `SELECT … FOR UPDATE`.

**Alternatives considered**: time-limited reservations (a slow booking could outlive its reservation and overbook); `SERIALIZABLE` (retries under exactly the load we care about); Redis locks (not guaranteed on self-hosted instances).

## R4. Answering a claim in under 300 ms

**Finding**: after the insert, the service calls calendar, video, SMTP and webhooks inline.

**Decision**: the claim resolves on `onCommitted`; the rest of the same call continues under `waitUntil` from `@vercel/functions`, already a dependency of `packages/features` and used in `next-auth-options.ts`. Outside Vercel the promise simply continues in the Node process. Manual finalize does the same; auto-finalize awaits everything.

- If the claim is unclaimed while that work is running, the calendar event would be created after the cancellation. When the tail finishes it re-reads the booking and, if cancelled, removes the created references through `EventManager.cancelEvent`.
- **Accepted risk**: a process crash in the tail leaves a booking without a calendar event. The existing booking flow has the same exposure.
- The time before the insert was measured at 93 ms (median) and 209 ms (95%); see the results in [quickstart.md](./quickstart.md).

**Alternatives considered**: a Tasker job (up to a minute's delay, and it would need a second implementation that rebuilds the calendar event).

## R5. Location

**Finding**: `Booking.location` is a string. Event types hold `LocationObject[]`, and `getLocationValueForDB(type, locations)` converts. `privacyFilteredLocations` removes address, link and host phone unless `displayLocationPublicly` is set.

**Decision**: store one `LocationObject` as JSON on the poll and give it to the built event type as its only location; conversion stays where it is. Every non-organizer view uses `privacyFilteredLocations`. Types that need attendee input (`attendeeInputType` set) are not offered, since a group has no single attendee to ask. When copying an event type, take its first usable location, else the owner's default conferencing app.

## R6. Calendar links and internal addresses

**Finding**: `validateUrlForSSRF` returns valid for any http(s) address when `IS_SELF_HOSTED`, ignores DNS failures, and validates separately from the later `fetch`, so DNS can change in between. The ICS Feed app calls plain `fetch`. Neither meets FR-039/FR-040.

**Decision**: a dedicated `CalendarLinkFetcher` on `node:https`/`node:http`, with no new dependency.

- **Pinned resolution**: a custom `lookup` resolves all addresses, validates them and returns only those, so the checked address is the connected one. Literal IPs skip `lookup` and are checked first. `socket.remoteAddress` is checked again before the request is sent. No agent reuse.
- **Allow-list, not block-list**: public means `ipaddr.js` range `unicast`, after unwrapping IPv4-mapped addresses. NAT64, 6to4 and Teredo are therefore refused. If any resolved address is not allowed, refuse.
- **Always refused, even if approved**: loopback, link-local, unspecified, multicast, broadcast, reserved, and metadata addresses outside those ranges: `fd00:ec2::254`, `100.100.100.200`, `192.0.0.192`, `168.63.129.16`.
- **Approved internal hosts** are exact `host` + `port` with an `allowHttp` flag; no wildcards. Approval permits private, unique-local and carrier-grade NAT ranges only.
- **Redirects** followed manually, at most 5, each hop fully re-checked. `webcal:` becomes `https:`, or `http:` only for a host approved for it. URLs with credentials are refused, as `fetch` does today.
- **Limits**: one 10 s deadline covers DNS, connection, redirects and body. 5 MB is counted after decompression, streaming.
- **Response**: a typed result, not an exception, so no link reaches error logging. A preview is included only if **every** hop was public.
- The link travels in a mutation body: tRPC queries put input in the URL, which would be logged.

`ssrfProtection.ts` is not changed, because webhooks rely on its self-hosted behaviour.

**Alternatives considered**: `undici` with a custom dispatcher (not a direct dependency); fixing `validateUrlForSSRF` (breaks internal webhooks).

## R7. Reading calendar content

**Finding**: parsing lives inside `ICSFeedCalendarService.getAvailability`. It deliberately counts free (`TRANSP:TRANSPARENT`) events as busy, does not look at cancelled ones, and skips occurrences that began before the range.

**Decision**: write characterisation tests for the service, then extract its time zone and recurrence handling into `ics-feedcalendar/lib/parseIcsBusyTimes.ts`. The app calls it with options that reproduce today's output. Polls call it with free and cancelled events ignored, overlap testing, moved occurrences respected, and the participant's zone for all-day and floating times.

**Work limits**: a cap on events, on iterations per event and in total, and a time budget checked between events. `ICAL.parse` itself is synchronous, so the 5 MB cap bounds it and at most 4 checks run at once per process.

## R8. Recognising participants

**Decision**

- **Personal link**: `/poll/<uid>#k=<participantId>.<secret>`, where the secret is `HMAC(key, participantId | accessNonce)`. The part after `#` never reaches servers, logs or `Referer`. The page posts it once and removes it with `history.replaceState`. Rotating `accessNonce` revokes every link. Only the nonce is stored, so a database leak alone does not reveal links, and tasks can carry ids instead of secrets.
- **Remembered browser**: a random token in an `httpOnly` cookie per poll, stored hashed in `PollBrowserSession` with `mailboxProven`. Rows, rather than signed cookies, allow revoking a single browser. A completed code deletes that row's unproven sessions, as the spec's first edge case requires.
- **Code**: 6 digits, stored as HMAC on `PollVerification` with the pending answers, a hashed browser token and an attempt count raised atomically. The browser token is returned in the response and kept in memory, so the step works where cookies are blocked.
- `verifyCodeUnAuthenticated` is **not** reused: its codes last 15 minutes, are not tied to a poll or browser, can be used repeatedly, and rely on a rate limiter that may be off (R10).
- **Signed-in match** requires `emailVerified`. If a browser also has a poll cookie for another row, the cookie wins, because it reflects the link opened last.

Key: derived with HKDF from `NEXTAUTH_SECRET`, separate labels for links and codes. Rotating that secret invalidates links and codes.

**Uniform responses (FR-023)**: in Hidden and Anonymous polls every unrecognised submission writes a verification record and returns the same body. Mail goes out after the response, so timing does not differ. Uninvited addresses get no mail. Being over the per-address mail limit, or the poll being at its participant limit, is not revealed.

## R9. Other sites acting through a visitor's browser

**Finding**: the session cookie is `SameSite=None` on https, and tRPC routes have no origin check.

**Decision**

- `pollOriginMiddleware` on every poll mutation requires `Origin` to match `WEBAPP_URL`, or `Sec-Fetch-Site: same-origin` when `Origin` is absent.
- `/poll/:uid` is sent with `frame-ancestors 'none'` and `X-Frame-Options: DENY`; only `/poll/:uid/embed` can be framed. Without this, an organizer could be tricked into clicking a hidden Finalize button.
- Embeds use their own cookie (`SameSite=None; Secure; Partitioned`) and **ignore the signed-in session**. The organizer therefore gets the participant view, and a hostile page cannot frame an embed that recognises its visitor. The normal cookie is `SameSite=Lax`.

## R10. Rate limits

**Finding**: `rateLimiter()` allows everything when `UNKEY_ROOT_KEY` is unset, which is typical for self-hosting. `getIP` trusts forwarded headers, so a source can be forged if no proxy sets them.

**Decision**: a small Postgres counter (`PollRateLimit`, atomic upsert per window) used by polls only. Every action has a per-source and a per-poll limit, so forging the source does not remove the ceiling. Code attempts are limited on the verification row itself.

| Action | Per source and poll | Per poll | Per recipient |
|---|---|---|---|
| View poll | 300 / min | – | – |
| Save, claim, unclaim, comment | 300 / min | 1200 / min | – |
| Request code | 60 / 10 min | 600 / 10 min | 5 / 15 min per poll, 10 / h overall |
| Enter code | 100 / 10 min | – | – |
| Open personal link | 60 / 10 min | – | – |
| Invite, resend | 20 / 10 min | 1000 addresses / day | 3 / day per poll |
| Calendar check | 20 / 10 min | 200 / h | – |

Per-source figures are high because a whole school may share one address. SC-005 needs 200 claims a minute.

## R11. Visibility and reuse of data

**Decision**: one pure function, `projectPoll(full, viewer)`, in a module without server imports. The server applies it before sending to anyone who is not an organizer. The organizer's browser applies the same function for "View as participant", so the preview is instant and cannot drift.

- **No shared server cache.** Each response is computed per request with `Cache-Control: private, no-store`. React Query uses `staleTime` 10 s and invalidates after each change. FR-032 is met by not reusing data, and access checks are always current.
- **Anonymous order**: rows are sorted by `HMAC(poll key, participantId)`, computed on the server and included in organizer data only. Creation order would show the newest row last and link it to a person. Rows carry no ids or times.
- **Conflicts** come from a separate query, `getConflicts`, never from the poll payload. The owner's version uses the existing `overlay` calendar mode, which includes titles; the co-organizer's returns booleans.
- **Week view for co-organizers** shows working hours only, not busy blocks.

## R12. Booking history

**Finding**: `BookingAuditProducerService` has **no callers** in this repository, and both producer and consumer skip bookings without an organization. Nothing would be recorded by calling it.

**Decision**: `PollBookingAuditService` resolves the actor before the transaction (guest creation can collide on unique email) and inserts the `BookingAudit` row inside `afterPersist`. Cancellation is recorded after the cancel succeeds. Add an optional `pollUid` to the version 1 fields of the created and cancelled actions; old records still parse. Actors: `makeUserActor`, `makeGuestActor`, `makeSystemActor`. Source is `WEBAPP`, including auto-finalize, as FR-065 states.

The history tab stays behind the existing `booking-audit` flag. Turning history on for all bookings is out of scope.

## R13. Cancelling

**Finding**: `handleCancelBooking` refuses when the event type has `disableCancelling`, may demand a reason, and applies seat rules from the event type's *current* settings. Its webhook payload has no metadata.

**Decision**: `BookingCancelService.cancelTrustedBooking`, again with a separate argument, bypasses those three rules for unclaiming. The cancel webhook gains `metadata.pollUid` only when the booking has one, so other payloads are unchanged. The created webhook already forwards request metadata.

## R14. Deadlines, reminders and mail

**Finding**: Tasker runs each minute through `/api/tasks/cron`. `(referenceUid, type)` is unique and completed tasks are never deleted, so re-creating a task with the same reference fails. `TaskRepository.create` logs its whole payload.

**Decision**

- Task types `pollDeadline`, `pollDeadlineReminder`, `pollInvitations`. Payloads hold ids and the expected deadline only.
- Created in the same transaction as the poll change (`new TaskRepository({ prismaClient: tx })`), after deleting any task with that reference.
- The handler does nothing if the deadline has moved, the poll is not open, or the feature is off. A deadline passing while the feature is off is **not** finalized later; the organizer can still do it by hand.
- Answers are refused by comparing times, so a late task never leaves a poll open.
- A booking failure in auto-finalize closes the poll and notifies the owner, without retry. Only infrastructure errors are retried.
- Invitations are sent a few at a time and marked per row, so a retry resumes. Codes and personal links are sent straight after the response, since a minute's wait is too long.

**Finalized email**: sent to everyone who answered, with a file holding title and time only. Location and joining details stay in the attendees' normal booking email.

## R15. Feature switch and settings

**Finding**: `FeaturesRepository` is deprecated and caches for 5 minutes per process.

**Decision**: flag `meeting-polls`, seeded disabled by the first migration and enabled by the last PR's migration (so upgrades to the release get it on), read through `PrismaFeatureRepository` without cache so switching off is immediate. The check sits in one tRPC middleware, the pages, the task handlers and the public-page lookup. Limits live in a single-row `PollInstanceSettings`, following `Deployment`, edited at `/settings/admin/polls` through `authedAdminProcedure`.

## R16. API shape and pages

**Decision**: one tRPC router `viewer.polls` with public and signed-in procedures, as `viewer.slots` does, because co-organizers have no account. It needs a new `polls` entry in `ENDPOINTS` and `apps/web/pages/api/trpc/polls/[trpc].ts`.

Pages: `/poll/[uid]`, `/poll/[uid]/embed`, `/bookings/polls`, `/bookings/polls/new`, `/settings/admin/polls`. The embed script appends `/embed` to any `calLink`, so `calLink: "poll/<uid>"` works without changes to it.

**Note**: a user whose username is exactly `poll` loses `/poll/<event>` links. `/bookings/polls` takes precedence over `/bookings/[status]`, which has no such status. Put the first point in the release notes.

## R17. Storage of answers

**Decision**: one row per answer with key (participant, proposed time). At the maximum this is 50,000 small rows. Participants in Hidden polls and visitors need only totals, which the database aggregates. Rejected: JSON per participant, which makes totals, auto-finalize and removing a time harder and invites lost updates.

## Decisions made without stakeholder input

Confirm alongside D1–D9 in the spec.

| # | Decision | Section |
|---|---|---|
| P1 | Poll bookings without an event type can be cancelled but not self-rescheduled | R1 |
| P2 | Polls made from a seated event type create bookings not linked to it | R1 |
| P3 | Location types needing attendee input are not offered | R5 |
| P4 | Finalized email goes to everyone who answered, without location | R14 |
| P5 | Deadlines missed while the feature is off are not finalized later | R14 |
| P6 | Rate-limit figures | R10 |
| P7 | Embeds ignore the signed-in session, so signed-in people use the code step there | R9 |

## Implementation records

### Metrics from `PollActivity` (T002)

| Criterion | Measured from |
|---|---|
| SC-003, same person twice | `PARTICIPANT_ADDED` entries per poll, compared by `subjectName`, together with `PollParticipant.email` |
| SC-004, limits kept | `CLAIMED` minus `UNCLAIMED` per `metadata.optionId` and per `subjectParticipantId`, against `seatsPerOption` and `claimsPerParticipant` |
| SC-006, one booking each | `FINALIZED` and `CLAIMED` carry `metadata.bookingUid`; each must match exactly one booking |
| SC-011, beta usage | `POLL_CREATED`, `FINALIZED` and `CLAIMED` per owner |

Gaps: the PRD was not available, so its own metric definitions could not be compared. That nobody had to retype details (SC-006) and that no parallel tool was used (SC-011) cannot be seen in the data and need asking.

### Regressions (T001, T058, T152)

The existing tests in `packages/features/bookings`, `packages/features/booking-audit` and `packages/app-store/ics-feedcalendar` gave the same results before and after, without editing an existing test case.

### Switching on (T153)

`20261226000000_enable_meeting_polls_feature` was written without confirmation of D1–D9 and P1–P7, because nobody was available. **Get that confirmation before merging it.** Leaving the migration out keeps the feature off. The affected username `poll` is named in the release notes in `README.md`.
