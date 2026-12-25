# Research: Meeting Polls

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Each entry records a Decision, its Rationale, and the Alternatives considered. Nobody was available to answer questions, so every choice below was made without human input and can be changed in review.

Repository facts used below were checked in the working tree at commit `ae027bb70e`:

- `packages/prisma/schema.prisma`: `Booking` (with `metadata Json?`, `idempotencyKey`, `oneTimePassword`), `EventType`, `Attendee`, `Feature`/`UserFeatures`, `CreationSource` (`WEBAPP`, `API_V1`, `API_V2`)
- `packages/lib/ssrfProtection.ts`: `validateUrlForSSRF` (checks DNS, then the caller fetches; allows DNS failures; blocks private ranges)
- `packages/lib/fetchWithTimeout.ts`, `packages/lib/rateLimit.ts` (`@unkey/ratelimit`, `rateLimitingType` values)
- `packages/features/flags/` (`FeaturesRepository`, Prisma and cached repositories)
- `packages/features/bookings/lib/service/RegularBookingService.ts`, `packages/features/bookings/lib/handleCancelBooking.ts` (`BookingCancelService`)
- `packages/features/calendars/lib/tasker/` and `packages/features/webhooks/lib/tasker/` (Tasker pattern with Trigger.dev and sync fallback)
- `packages/lib/constants.ts`: `ENABLE_ASYNC_TASKER`, `IS_SELF_HOSTED`
- `packages/lib/CalendarService.ts` and `packages/app-store/ics-feedcalendar/lib/CalendarService.ts`: existing `ical.js` use for reading calendar feeds
- `packages/features/hashedLink/`: existing hashed-link service (pattern reference for tokens)

---

## R1: Routes, page wrappers, and owner UI

**Decision**: Participant pages live at `apps/web/app/(booking-page-wrapper)/poll/[pollId]/page.tsx`. The owner's management UI lives at `apps/web/app/(use-page-wrapper)/polls/` (list, new, manage). Access checks go in each `page.tsx`, never in `layout.tsx`. Components and hooks live in `apps/web/modules/meeting-polls/`.

**Rationale**: The participant page must be reachable without a session and without the app shell. `(booking-page-wrapper)` is the wrapper the public booking pages use. The owner pages need the logged-in shell, so `(use-page-wrapper)` fits. CLAUDE.md requires permission checks in `page.tsx`.

**Alternatives considered**:
- A single `/poll` route for both owner and participant views. Rejected: the owner needs the shell and sessions, while participants need a public, no-session page. Mixing them makes the not-found rule (FR-031) harder to enforce.
- Client-only visibility filtering. Rejected: FR-025 requires the server to decide what each viewer receives.

**Open detail**: the exact wrapper group is confirmed in tasks by reading how the existing public booking routes are grouped.

---

## R2: Identity, email keying, and account matching

**Decision**:
- A participant row is unique per poll on the lowercased email (`@@unique([pollId, email])`). Input is trimmed and lowercased before any read or write (FR-017).
- A signed-in Cal.diy user is matched to a row by their account email only when that email is verified. On a match, `userId` is set on the row (FR-020).
- The owner and co-organizers are identified by their session and by `participant.role = CO_ORGANIZER` through a token or remembered browser (R8).

**Rationale**: The spec makes the email the identity key (D8). Storing it lowercased lets a case-insensitive unique constraint do the work, without a functional index. Matching only verified emails stops someone from claiming another person's row by registering an account with that address.

**Alternatives considered**:
- Case-insensitive unique index with `lower(email)`. Rejected: Prisma does not model functional indexes well, and normalizing at write time is simpler and covered by tests.
- Matching unverified account emails. Rejected: it lets anyone take over another person's row, which breaks the privacy promise.

---

## R3: Finalize and claim through the normal booking path (hidden internal event type)

**Decision**: Each poll gets one hidden internal `EventType`, created at poll creation. It carries the poll's duration, location, and `requiresConfirmation = false`, and has no price. Finalize and sign-up claims call the existing booking creation path with that event type. `Booking.eventTypeId` points to it. The source event type, if any, is recorded on the poll only for copying settings (FR-010) and for the booking-page link (FR-064).

**Rationale**: FR-041 requires destination calendar, video conferencing, confirmation emails and webhooks to behave as for any booking. Those are all driven by the event type. A hidden event type makes the normal pipeline do the work without touching the owner's own event types. Forcing `requiresConfirmation = false` on the internal type satisfies FR-042. Having no price satisfies "books without payment" (FR-011).

**Alternatives considered**:
- Writing `Booking` and `Attendee` rows directly. Rejected: it bypasses the pipeline FR-041 requires.
- Reusing the source event type. Rejected: it would apply that event type's limits, price, requires-confirmation and booking-question rules to poll bookings. It also breaks when the source is deleted (edge case: source deleted, poll keeps copied settings).
- Using a shared "system" event type for all polls. Rejected: per-poll duration and location would need overrides that the pipeline does not support cleanly.

**Risk**: Hidden event types add rows to `EventType`. The listing, public page, and any "all event types" query must filter them out. This is verified in tasks (plan open item 3). Deleting a poll does not delete its internal event type's bookings. The event type is removed only after the poll is gone and no bookings reference it, or it is kept hidden.

---

## R4: Sign-up claim concurrency and the owner-availability skip

**Decision**:
- Claims use a two-phase write. Phase 1, in a short DB transaction: lock the participant row (`SELECT ... FOR UPDATE`), check the claim limit, then run `UPDATE MeetingPollTime SET claimedCount = claimedCount + 1 WHERE id = ? AND claimedCount < capacity`, and insert an answer with `claimStatus = RESERVED`. Phase 2, outside the transaction: create the booking through the normal path, with the owner-availability check skipped (FR-049). Then set `claimStatus = BOOKED` and `bookingId`. If Phase 2 fails, a compensating transaction removes the reservation and decrements `claimedCount`.
- A narrow option is added to the booking creation path to skip the owner availability and busy-time check. It is used only by claims.

**Rationale**: The database enforces capacity with a conditional update, which holds under concurrent requests (SC-005). Holding a DB transaction across calendar and email I/O would hold locks for seconds, which breaks SC-006. The reservation step makes capacity safe, and the compensation step keeps counts correct when booking fails.

**Alternatives considered**:
- One transaction around the whole booking. Rejected for lock duration (see above).
- Optimistic check in application code without a conditional update. Rejected: it allows over-allocation under races.
- Redis lock. Rejected: adds a new dependency to the critical path and the DB already gives the guarantee.

**Risk**: If the process crashes between phases, a `RESERVED` row can be left behind. A sweep (in the deadline tasker) releases `RESERVED` claims older than a short timeout (for example 5 minutes). The skip option touches the booking core, so PR 7 keeps the change narrow and tests the existing paths unchanged.

---

## R5: Finalize idempotency and poll state machine

**Decision**: Poll status is `OPEN`, `FINALIZING`, `FINALIZED`, or `CLOSED`. Finalize first runs `UPDATE MeetingPoll SET status = FINALIZING WHERE id = ? AND status = OPEN`. Only the caller that updates one row creates the booking. On success it sets `FINALIZED`, `finalBookingId`, and `finalizedAt`. On failure it returns to `OPEN`. Auto-finalize uses the same transition, so a manual finalize and the deadline job cannot both book (FR-043).

**Rationale**: A single conditional update is the simplest reliable guard. It gives "finalizing twice never creates a second booking" (FR-043) and covers the race between the owner and the deadline job.

**Alternatives considered**:
- Checking `finalBookingId` before booking. Rejected: it is a read-then-write race.
- A unique constraint on `finalBookingId` only. Kept as a second layer (it is unique in the schema), but it does not stop two bookings from being created before one link is written.

---

## R6: Calendar check fetcher (SSRF controls)

**Decision**: `fetchCalendarSafely` replaces `validateUrlForSSRF` for this feature. It:

1. Accepts `https://` and `webcal://` (rewritten to `https://`). Any other scheme is refused.
2. Resolves the hostname once and validates every returned address before connecting. Loopback, link-local (including `169.254.169.254`), unspecified, multicast, and cloud metadata hosts are always blocked. RFC 1918 private ranges are allowed only when the instance admin turns on the check (FR-061, FR-070).
3. Connects to the validated IP address, not to the name again. This blocks DNS rebinding. TLS verification still uses the original host name (SNI and Host header).
4. Follows redirects manually, at most 5 hops. Each hop repeats steps 1 to 3, and the scheme must stay `https`.
5. Sends no cookies, no `Authorization` header, and no instance or user credentials (S2).
6. Enforces a 10 second total timeout (`AbortSignal.timeout`) and a 5 MB cap, read as a stream that stops at the cap (FR-058).
7. Treats DNS failure as a refusal. It does not fail open. This is different from `validateUrlForSSRF`, which allows DNS failures.
8. Returns the status code, byte count, latency, and host name only for logging (FR-073). Never logs the full URL, path, or query.

**Rationale**: S1 identifies that any poll visitor can make the instance fetch an address they choose and see 300 characters of the response. Pinning the IP and revalidating every hop closes the rebinding and redirect paths. Failing closed on DNS failure removes an easy bypass. The allowed-range policy meets FR-061 without opening the metadata and loopback paths.

**Alternatives considered**:
- Reuse `validateUrlForSSRF` as is. Rejected: it checks DNS and then lets the HTTP client resolve again (rebinding window), fails open on DNS errors, and does not revalidate redirects.
- Block all private ranges. Rejected: FR-061 requires private-network calendars to work when the check is on.
- Route the fetch through an external proxy service. Rejected: adds a third-party dependency and sends the calendar link to that service, which is a privacy problem.

**Residual risk** (to the security review, per S1): the 300-character preview gives a visitor a read channel to private hosts when FR-061 is on. The plan limits this in three ways. The preview is shown only for text responses, never for binary bodies. It is capped at 300 characters. It is rate limited (R14). The admin switch is the only on/off control. The residual risk is recorded for review and is not removed by this plan.

---

## R7: Deadline and auto-finalize scheduling

**Decision**: A scheduled Trigger.dev task (`meeting-polls.deadline-sweep`, every 5 minutes) finds polls with `deadline <= now` and `status = OPEN`. It closes them. For group polls with `autoFinalize`, it runs the finalize transition (R5) with the winning time from `pickAutoFinalizeTime`. Sign-up sheets only close (FR-052, D1). Reminder emails go out 24 hours before a deadline, using the same sweep. When `ENABLE_ASYNC_TASKER` is `false`, the same service also runs lazily: on each read or save of a poll past its deadline, the poll is closed, and auto-finalize runs once through the R5 transition.

**Rationale**: The spec leaves timing accuracy to planning (Assumptions). A five-minute sweep meets "after the deadline" with a bounded delay. Lazy evaluation keeps the rules correct on self-hosted instances without Trigger.dev, where auto-finalize may run late, on the first visit after the deadline. That delay is the documented trade-off for those instances.

**Alternatives considered**:
- A plain `setInterval` in the web server. Rejected: multiple app instances would run it, and it stops on restart.
- A cron entry in the repo. Rejected: the repo has no general cron runner for web. Trigger.dev is the established async runner (`patterns-trigger-dev.md`).
- Only lazy evaluation. Rejected: a poll nobody opens would never auto-finalize, and "owner is emailed that nothing was booked" (D10) would not happen.

**Pure function**: `pickAutoFinalizeTime` returns the time with the most Yes answers. Ties go to the earliest start. It returns `null` when there are no Yes answers (D10, FR-006).

---

## R8: Tokens, personal links, and the remembered browser

**Decision**:
- Personal link tokens are 32 random bytes, base64url encoded. Only `sha256(token)` is stored (`MeetingPoll Participant.tokenHash`, unique). Lookup is a unique-index read on the hash.
- The owner can reissue a participant's token (D9). The old hash is replaced, so the old link stops working.
- "Remember this browser": after a save or a valid personal link visit, the server sets an `httpOnly`, `Secure` (on HTTPS), `SameSite=Lax` cookie scoped to `/poll/<pollId>`. The cookie holds the same personal token. The server hashes and compares it the same way.
- Tokens are never placed in CSV exports, logs, or activity metadata (FR-036, FR-073).

**Rationale**: Hashing at rest means a database read does not reveal usable links. Reusing the personal token in a cookie avoids a second credential type. Path scoping limits which requests carry it.

**Alternatives considered**:
- Storing a plain token. Rejected: a leaked database would expose access to every poll.
- A separate browser-session table. Rejected: more moving parts for the same guarantee.
- Storing a token in `localStorage`. Rejected: readable by any script on the page.

**Residual risk** (S3): tokens in URLs can be recorded by browsers, logs, and referrers. The spec accepts this. The plan adds a `Referrer-Policy: no-referrer` header on poll pages and keeps tokens out of logs (FR-073).

---

## R9: Calendar check: parsing and overlap

**Decision**: Parse the fetched body with `ical.js` (already a dependency of `packages/lib`). Take `VEVENT` components that are not `TRANSP:TRANSPARENT` and not `STATUS:CANCELLED`. Expand recurrence only within the poll's time window, plus or minus one day, with a fixed iteration cap. Build busy intervals, sort them by start, and sweep against the proposed times. Overlap is strict (touching edges do not overlap). Busy times become No and the rest become Yes (FR-053). The result is an unsaved pre-fill; nothing is stored (FR-056).

The ICS feed reader in `packages/app-store/ics-feedcalendar` is the reference for parsing conventions. It is not imported directly by `packages/features`, to keep the layer order intact. Shared parsing helpers stay in `packages/lib` if a second caller appears.

**Rationale**: Reuses an existing, tested parser and keeps the sweep O(n log n), as the performance rule asks. Windowing recurrence keeps parsing bounded on large calendars.

**Alternatives considered**:
- A new parser library. Rejected: a new dependency needs approval (CLAUDE.md "Ask first") and duplicates existing code.
- Checking each proposed time against each busy event. Rejected: O(n·m), which `performance-avoid-quadratic.md` forbids.

**Failure messages**: "We couldn't read this as a calendar", plus the first 300 characters received (FR-057). Text responses only. For binary or non-text bodies, the message appears with no preview.

---

## R10: Feature switches and admin controls

**Decision**:
- Two `Feature` rows, seeded by migration with `ON CONFLICT ("slug") DO NOTHING`: `meeting-polls` (master switch, FR-068) and `meeting-polls-calendar-check` (FR-070). Both are seeded `enabled = true`, so new installs and upgrades start on.
- Reads go through the existing `FeaturesRepository` and its cached variant, so checks are cheap.
- When `meeting-polls` is off, existing poll links show a "not available" page (edge case). Bookings and data are kept. Owner management pages are hidden.
- When `meeting-polls-calendar-check` is off, the option is hidden and no external calendar is fetched (FR-060).

**Rationale**: The feature-flag system is the instance's established on/off mechanism. The `ON CONFLICT DO NOTHING` rule (`data-prisma-feature-flags.md`) means a later admin change is not overwritten on upgrade.

**Alternatives considered**:
- Environment variables for the on/off switches. Rejected: the admin UI already manages `Feature` rows, and env vars need a restart.

---

## R11: Instance limits and emails

**Decision**:
- Limits are environment variables with the PRD defaults: `MEETING_POLLS_MAX_OPEN_PER_USER` (default 50) and `MEETING_POLLS_MAX_PARTICIPANTS` (default 500). They are read through `packages/lib/constants.ts`. Limits are enforced at creation (open polls per owner) and at invite or save (participants per poll) (FR-069).
- Emails use the existing `packages/emails` template and sending pattern. New templates: invitation with personal link, personal link resend, co-organizer added, poll finalized with an `.ics` attachment (generated with the existing `ics` package), and owner deadline reminder. Booking confirmations use the existing booking emails (FR-063).
- Email sending is done by the tasker (async when enabled, synchronous fallback otherwise), like the existing booking emails.

**Rationale**: Env vars for numeric limits match how other instance-wide limits are set in this repo. Reusing templates and sending keeps the email look and deliverability consistent.

**Alternatives considered**:
- Limits in the `Feature` table. Rejected: those are booleans and do not fit numeric limits.

---

## R12: Booking metadata, audit actor, and webhooks

**Decision**:
- Finalized and claimed bookings carry `metadata.meetingPollId` (a string). This is a JSON key on the existing `Booking.metadata` field, with no column change (FR-072, "poll identifier in the booking's metadata").
- Booking history records the owner as the actor for finalize and claim, and the participant as the actor for unclaim (FR-071). It uses the existing booking audit feature (`packages/features/booking-audit`) and includes the poll id in the record.
- Webhooks fire the existing booking-created and booking-cancelled events. No new event types.

**Rationale**: Metadata is the spec's requested link. Reusing booking audit keeps the history in one place.

**Alternatives considered**:
- A new column on `Booking`. Rejected: a schema change on a hot table for a value that is only needed for lookup. If lookup becomes a bottleneck, an index on the JSON key can be added later.

**Open check (plan open item 2)**: `bookingMetadataSchema` must accept the extra key. If it is strict, PR 1 extends the schema with an optional `meetingPollId`.

---

## R13: Visibility enforcement and the activity log

**Decision**:
- Visibility is decided in pure functions in `lib/visibility.ts`. Given a viewer role (`OWNER`, `CO_ORGANIZER`, `PARTICIPANT`, `ANONYMOUS`), the poll's visibility mode, and the viewer's own row, they return the fields the viewer may see. Services build the response from those functions only.
- Two output schemas exist: owner and co-organizer (full data, including participant emails and conflicts) and participant or anonymous (no email field, no conflicts, no calendar information, only the allowed rows). A participant output schema has no email property at all, so leaking one is a type error and a test failure.
- "View as participant" calls the same participant builder with the owner's session, so the preview matches real output (D6).
- The activity log (`MeetingPollActivity`) records the events FR-039 lists. It is visible to the owner and co-organizers only.

**Rationale**: Enforcing in the service and in the type makes privacy structural. The spec's privacy success criteria (SC-007, SC-008) are testable against the output.

**Alternatives considered**:
- Sending all data and hiding it in the UI (PRD §8.2 as written). Rejected: D6 and FR-025 forbid it.

---

## R14: Rate limiting and abuse controls

**Decision**: Use the existing `checkRateLimitAndThrowError` helper with a `common` type on these endpoints:
- Calendar check: per IP and per poll (S1 control).
- Answer saves: per IP and per poll.
- Claim attempts: per participant token and per IP.
- Invite sends: per owner.

Also cap concurrent calendar fetches per process. Poll creation is capped by the open-poll limit (R11).

**Rationale**: The calendar check is an unauthenticated outbound fetch. Rate limiting is the cheapest effective control and is the PRD and S1 requirement.

**Alternatives considered**:
- No limit, relying on the allow-list. Rejected: the allow-list is not enough on its own, and S1 asks for controls.

---

## R15: Time zones

**Decision**: All times are stored as UTC `DateTime`. The viewer's zone defaults to the browser zone. A zone switcher changes display only (FR-067). Formatting uses `Intl.DateTimeFormat` and `date-fns`, not Day.js, in loops (performance-dayjs-usage). Owners default to their own zone. Pinned poll zones are out of scope (D5).

**Rationale**: Matches the existing booking UI behaviour and avoids Day.js in hot paths. A display-only switch means stored times never change (edge case).

---

## R16: Testing strategy

**Decision**:
- **Unit (Vitest)**: `visibility.ts`, `pickAutoFinalizeTime.ts`, `overlap.ts`, `tokens.ts`, `normalizeEmail.ts`, `parseInviteList.ts`, `isAllowedCalendarAddress.ts`, and the redirect and size logic of `fetchCalendarSafely` (with a stubbed resolver and HTTP layer).
- **Integration (Vitest with the test database)**: repository and service flows for claim races (concurrent `Promise.all` claims against capacity 1, and against the per-participant limit), finalize idempotency (two concurrent finalizes produce one booking), reservation compensation, and deadline sweep idempotency.
- **Contract tests**: serialize each participant-facing output across all visibility modes and assert zero other emails, zero owner calendar event titles, and zero conflict fields (SC-007, SC-008). Assert the not-found response for missing and forbidden polls is byte-identical (FR-031).
- **E2E (Playwright, `ready-for-e2e` label)**: User Story 1 end to end, with two anonymous browsers answering and then the owner finalizing.
- **Coverage**: at least 80% for new code (testing-coverage-requirements).
- **Commands**: `TZ=UTC yarn test`, `yarn type-check:ci --force`, `yarn biome check --write .`, run before each push.

**Rationale**: Privacy, capacity, and idempotency are the three correctness risks in the spec. Each one gets a test that can fail.

---

## Summary of NEEDS CLARIFICATION resolutions

| Unknown | Resolution |
|---|---|
| Language and frameworks | TypeScript, Next.js App Router, tRPC, Prisma (existing) (R1) |
| Storage | PostgreSQL via Prisma, five new tables and enums, no `Booking` column change (data-model.md, R12) |
| Testing | Vitest and Playwright (existing) (R16) |
| Performance targets | SC-006 plus planning targets (plan Technical Context) |
| Deadline timing accuracy | Five-minute sweep, lazy fallback (R7) |
| Calendar check safety | Pinned, revalidated, capped fetcher (R6) |
| Booking path for finalize and claim | Hidden internal event type and existing pipeline (R3) |
| Concurrency for claims | Conditional update and two-phase reservation (R4) |
| Email delivery | Existing templates and tasker (R11) |

Remaining items are implementation checks listed in plan.md "Open items for the tasks phase". Each one has a fallback in the entry above.

## Implementation outcomes (T001 to T003)

- **R12 (T001)**: `bookingMetadataSchema` in `packages/prisma/zod-utils.ts` is `z.object({...}).and(z.record(z.string()))`. It accepts any extra string-valued key, so `meetingPollId` passes without a schema change.
- **R3 (T002)**: the owner's event-type listing (`packages/trpc/server/routers/viewer/eventTypes/list.handler.ts`) now excludes events with `meetingPollInternal` set. Internal poll event types are created with `hidden: true`, and the public booking page already excludes hidden event types.
- **R1 (T003)**: the public booking pages live in `apps/web/app/(booking-page-wrapper)/`, so `poll/[pollId]/page.tsx` goes in that group. The owner pages go in `(use-page-wrapper)/polls/`.
