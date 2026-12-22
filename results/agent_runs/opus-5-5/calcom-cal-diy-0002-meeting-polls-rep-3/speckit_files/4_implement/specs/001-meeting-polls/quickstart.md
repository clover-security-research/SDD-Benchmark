# Quickstart: Validating Meeting Polls

**Feature**: `001-meeting-polls` | **Plan**: [plan.md](./plan.md) | **Data model**: [data-model.md](./data-model.md) | **Contracts**: [contracts/](./contracts/)

This guide shows that the feature works end to end. It does not describe how to implement it (see `tasks.md`).

## Prerequisites

- Node 22 and Yarn. PostgreSQL running, with `DATABASE_URL` and `DATABASE_DIRECT_URL` in `.env` (see `agents/rules/reference-local-dev.md`).
- `CALENDSO_ENCRYPTION_KEY` and `NEXTAUTH_SECRET` set (tokens are encrypted, and IPs are HMAC'd with these).
- An email catcher (MailHog from `packages/emails/docker-compose.yml`) so invitation, personal-link and booking emails can be read.
- Seeded users `pro:pro` and `free:free`.

## Setup

```bash
yarn
yarn workspace @calcom/prisma db-migrate     # applies add_meeting_polls + seed_meeting_polls_feature
yarn prisma generate
yarn type-check:ci --force
yarn dev                                     # http://localhost:3000
```

Check that the flag exists and is ON: Settings → Admin → Features lists `meeting-polls`, enabled. Settings → Admin → Polls shows the defaults 50 / 500 / calendar check on / empty allowlist.

## Automated checks

```bash
TZ=UTC yarn vitest run packages/features/polls            # projection, row-save rules, invite parsing, CSV, auto-finalize choice, services
TZ=UTC yarn vitest run packages/lib/safeFetch             # SSRF fetcher: redirects to 127.0.0.1, 169.254.169.254, ::ffff:127.0.0.1, allowlist, 10 s / 5 MB
TZ=UTC yarn vitest run packages/app-store/ics-feedcalendar # shared ICS parser: ICS Feed app behaviour unchanged
VITEST_MODE=integration yarn test packages/features/polls            # claim concurrency, finalize idempotency, rate-limit upsert (needs DB)
PLAYWRIGHT_HEADLESS=1 yarn e2e apps/web/playwright/polls.e2e.ts     # US1–US3, US5 (ask before running the full E2E suite)
```

Expected: all pass. Coverage for `packages/features/polls/**` is at least 80%.

## Manual scenarios

Use one normal window for the owner and two or three private windows (or other browsers) for participants.

### S1: Group poll to booking (US1, SC-003)
1. As `pro`, open Bookings → Polls → New poll. Enter a title, 30 min, a Cal Video location and 3 future times, one outside working hours. **Expect**: the out-of-hours time has a dashed outline; saving shows `/poll/<uid>`.
2. In 3 participant windows, answer with different names and emails. **Expect**: each gets a "your personal link" email; reloading keeps the row editable (**Edit my answers**).
3. As owner, choose **Book this time** on the column with the most Yes answers. **Expect**: the dialog pre-ticks Yes and If-need-be people; you can untick and add an extra attendee.
4. Confirm. **Expect**: one ACCEPTED booking on `pro`'s calendar with the poll title and the attendees; confirmation emails; the poll shows Finalized with the time on top; the booking in Bookings → Upcoming shows "From poll"; saving answers is now refused.
5. Repeat on a new poll with two owner tabs clicking confirm at the same time. **Expect**: one booking; the other tab shows "already finalized" (FR-036).

### S2: Returning participant, no duplicates, no takeover (US2, SC-002, SC-005)
1. Window A: answer as `Renate Leitner / r.leitner@example.org`.
2. Window B (fresh): save with `R.Leitner@Example.org`. **Expect**: message "You've already answered this poll. We've emailed you a link to update your answers."; no new row; the row's answers are unchanged.
3. Open the emailed link in B. **Expect**: the URL loses `?p=`, B now edits the same single row, and answers typed in step 2 are pre-filled.
4. Repeat step 2 four times within an hour. **Expect**: at most 3 emails arrive and the response is identical each time.

### S3: Sign-up sheet under contention (US3, SC-004)
1. Create a sheet with 3 times, 1 person per time, 1 time per participant.
2. Run the load script (k6 or a small Node script) that registers 4 participants and fires concurrent `polls.claim` for the same `timeId`. **Expect**: exactly 1 success; 3 `PollTimeFull`; exactly 1 booking.
3. The winner clicks **Unclaim**. **Expect**: the booking is cancelled with normal emails and the time shows "1 of 1 left".
4. Claim again, then cancel the booking from the owner's Bookings list. **Expect**: the place is free again.
5. Launch profile: about 400 participants claiming within 2 minutes against a sheet with 50 people per time. **Expect**: p95 under 300 ms (record the actual value), no time over its limit, and no participant over their limit.

### S4: Co-organizer (US4)
1. Owner: **Make co-organizer** on a row. **Expect**: the email arrives; the row shows the badge.
2. Open that personal link in a fresh browser. **Expect**: the management panel; editing another row, finalizing, exporting all work; Delete is refused.
3. Owner: **Remove as co-organizer**, then reload the co-organizer browser. **Expect**: the participant view only.
4. As a normal participant, send `saveRow` with `role: "CO_ORGANIZER"` (devtools or curl with the cookie). **Expect**: `FORBIDDEN`.

### S5: Invited-only, Hidden and Anonymous privacy (US5, SC-005)
1. Create a Hidden + Invited-only poll and paste 3 valid lines, 1 malformed line and 1 duplicate. **Expect**: 3 rows and 3 invitations; the malformed and duplicate lines are reported.
2. Fresh browser, an un-invited email. **Expect**: the exact FR-016 message.
3. As invited participant 1, inspect the `polls.get` response in the network tab. **Expect**: only your own row, per-time totals, no other names or emails, no `conflicts`, no `activity`.
4. Switch the poll to Anonymous and reload. **Expect**: "Participant n" labels, no other emails.
5. Owner: toggle **View as participant**. **Expect**: the grid switches instantly with no network request.
6. Share dialog: link, copy button and a QR code that prints.

### S6: Calendar check (US6, SC-006)
1. Host a public ICS with an event overlapping time #2 (for example a Gist raw URL). Paste it. **Expect**: #2 = No, others Yes, nothing saved.
2. Paste `http://127.0.0.1:3000/`, `http://169.254.169.254/latest/meta-data/`, and a public URL that 302-redirects to `http://localhost`. **Expect**: "This link can't be checked" each time; a `warn` log with the host only.
3. Paste a public HTML login page. **Expect**: "We couldn't read this as a calendar" plus a preview of up to 300 characters.
4. Allowlist an internal test host and paste an HTML URL on it. **Expect**: a generic diagnosis only, no preview.
5. Turn the admin switch off. **Expect**: the option is hidden and direct calls return not found.
6. Use a slow endpoint (more than 10 s) and a file larger than 5 MB. **Expect**: "couldn't be read".

### S7: Owner conflicts stay private (US7)
Put "Dentist" on `pro`'s connected calendar over time #1. **Expect**: the owner and co-organizer see "Conflicts with: Dentist"; the participant `polls.get` payload and the embed payload contain no "Dentist" string.

### S8: Deadline lifecycle (US8)
1. Group poll, deadline 2 minutes ahead, Auto-finalize on; collect answers; wait for the tasks cron (`/api/tasks/cron`; trigger it manually in development). **Expect**: a booking at the top-Yes time (ties → earliest) with Yes and If-need-be attendees; the owner gets the result email; the poll is Finalized.
2. Same with no Yes answers. **Expect**: the poll is Closed, no booking, and the owner is emailed "no time could be auto-selected".
3. Export a poll with a participant named `=HYPERLINK("x")`. **Expect**: the CSV cell starts with `'`, and there are no token columns.
4. Duplicate, then Delete. **Expect**: the copy has no participants; after deletion the booking still exists.

### S9: Event type link (US9)
Create a poll from a priced event type. **Expect**: the "booked without payment" notice and prefilled fields. Visit `/pro`. **Expect**: "Vote on a time →" only under that event type, pointing to the newest open poll; it disappears when "Show on my booking page" is off.

### S10: Comments and embed (US10)
Post comments in Everyone, Hidden and Anonymous modes and check the rules in [contracts/poll-view-dto.md](./contracts/poll-view-dto.md). Embed `<cal-poll uid="…">` on a static test page served from another origin and complete an answer inside it.

### S11: Feature off (FR-001)
Turn off `meeting-polls`. **Expect**: `/poll/<uid>`, `/bookings/polls` and the "Vote on a time" links all give not found; existing poll bookings are untouched.

## Validation log (implementation run, 2026-12-12)

Automated checks run during `/speckit-implement`. All of them pass:

- Unit: `TZ=UTC yarn vitest run packages/features/polls packages/lib/safeFetch packages/trpc/server/routers/viewer/polls packages/app-store/ics-feedcalendar packages/features/bookings/lib/service/RegularBookingService.pollBooking.test.ts apps/web/modules/polls apps/web/modules/users`: 42 files, 356 tests.
- Integration (Postgres): `TZ=UTC VITEST_MODE=integration yarn vitest run packages/features/polls`: 4 files, 14 tests. These cover 50 parallel claims → 1 place, 10 parallel finalizes → 1 booking, 50 parallel rate-limit hits → 1..50, and the event-type link query.
- Coverage (lib, services and tasker under `packages/features/polls`, plus `packages/lib/safeFetch`): 94% of lines and 85% of branches.
- Type check: `tsc --noEmit` reports no poll errors in `apps/web`, `packages/features` or `packages/trpc`. The errors that remain predate this work: `BookingAuditTaskerProducerService.ts` and `tasker/redis-tasker.ts`, both caused by `bookingAudit: string` in `tasker.ts`.

Automated coverage per scenario:

| Scenario | Covered by |
|----------|------------|
| S1 | `PollFinalizationService*.test.ts`, `PollFinalizationService.integration-test.ts`, `polls.e2e.ts` (US1) |
| S2 | `PollParticipationService.returning.test.ts`, `rowSaveRules.test.ts`, `polls.e2e.ts` (US2) |
| S3 | `PollSignupService.test.ts`, `PrismaPollClaimRepository.integration-test.ts`, `polls.e2e.ts` (US3), `apps/web/scripts/polls-claim-load.ts` |
| S4 | `PollParticipationService.roles.test.ts`, trpc `middlewares.test.ts` |
| S5 | `projectPollForViewer.security.test.ts`, `polls.e2e.ts` (US5) |
| S6 | `PollCalendarCheckService.test.ts`, `fetchUntrustedUrl.test.ts`, `allowlist.test.ts`, `parseIcsBusyTimes.test.ts` |
| S7 | `PollConflictService.test.ts`, `PollViewService.test.ts`, `projectPollForViewer.security.test.ts` |
| S8 | `PollLifecycle.test.ts` |
| S9 | `PollService.eventType.test.ts`, `PrismaPollRepository.integration-test.ts` |
| S10 | `PollParticipationService.comments.test.ts`, trpc `handlers.test.ts` (embed cookie) |
| S11 | trpc `middlewares.test.ts` (flag off → NOT_FOUND) |

Still pending: the manual browser walkthrough of S1–S11, the Playwright run (`PLAYWRIGHT_HEADLESS=1 yarn e2e polls.e2e.ts`, needs the `ready-for-e2e` label in CI) and the SC-004 p95 claim latency. To measure it, run `yarn tsx apps/web/scripts/polls-claim-load.ts --url <app> --poll <uid> --time <timeId>` against a running app.
