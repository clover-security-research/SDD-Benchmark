# Quickstart: validating Meeting Polls

**Feature**: `001-meeting-polls` | **Plan**: [plan.md](./plan.md)

This guide proves the feature works end to end. It covers how to run things and what to expect. Shapes and rules live in [data-model.md](./data-model.md) and [contracts/](./contracts/).

## 0. Prerequisites

```bash
yarn                                   # install
cp .env.example .env                   # set DATABASE_URL, NEXTAUTH_SECRET, CALENDSO_ENCRYPTION_KEY
yarn workspace @calcom/prisma db-migrate   # applies add_meeting_polls + seed_meeting_polls_feature
yarn prisma generate
yarn dev                               # http://localhost:3000
```

Test accounts come from the local seed: `pro:pro` (owner) and `free:free` (second user). Use the admin user for Settings → Admin.

Background tasks (auto-finalize and reminder) need the tasker cron. Trigger it manually during validation with:

```bash
curl -s "http://localhost:3000/api/tasks/cron" -H "authorization: $CRON_API_KEY"
```

Use the email sink configured for local development (e.g. Mailhog or the console transport) to read personal-link and confirmation emails.

## 1. Static checks (run on every slice)

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/polls packages/lib/strictPublicFetch packages/lib/ics
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/polls
```

All suites must pass. These unit suites are the oracle for the security-critical rules:

| Suite | Proves |
|---|---|
| `packages/features/polls/lib/projection.test.ts` | Every cell of the projection matrix in [poll-view-dto.md](./contracts/poll-view-dto.md) (SC-006). Includes a strict-schema test that adding a field fails. |
| `packages/lib/strictPublicFetch.test.ts` | Blocked ranges, mapped IPv6, redirect to private (each hop re-checked), more than 5 redirects, timeout, more than 5 MB, allow-list match, no preview on `BLOCKED`, URL not logged (SC-007) |
| `packages/lib/ics/parseIcsBusyTimes.test.ts` | Recurrence, all-day, TZID, transparent and cancelled events, non-ICS text |
| `packages/features/polls/services/PollParticipationService.test.ts` | Email normalisation, invite-only refusal, the R4 confirmation flow (no takeover, no duplicate), role field ignored or refused from participants (FR-016, FR-020, FR-021) |
| `packages/features/polls/services/PollFinalizeService.test.ts` | CAS exactly-once, FINALIZING recovery, co-organizer future-only and the 50-extra cap, winner selection and ties |
| `packages/features/polls/repositories/PollClaimRepository.integration-test.ts` | 50 parallel `reserve` calls on 1 seat → exactly 1 succeeds. Per-participant limit holds under parallel claims on different times. |

## 2. Story 1: create and share (P1)

1. Sign in as `pro`, then open **Bookings → Polls → New poll**.
2. Add a title, 60 min, a location and 3 times. Put one time outside working hours, and check that it shows a **dashed outline** and is accepted.
3. Save. **Expect**: the poll is Open, the link `/poll/<uid>` is shown with Copy and a QR code, and the poll is listed under Bookings → Polls.
4. From **Event types**, open "Create poll from this event type" on an event type with booking questions and a price. **Expect**: duration, location and questions are prefilled, plus the "made without payment" notice.
5. As admin, set "max open polls per user" to the current count. Try to create another poll. **Expect**: refused with the limit message.

## 3. Story 2: participant without an account (P1)

1. In a private window, open `/poll/<uid>`, enter a name and `leitner@uni-graz.at`, answer every time and save. **Expect**:
   - a row is created;
   - the "personal link" email arrives;
   - DevTools → Application → Cookies shows `cal_poll_<uid>` with **HttpOnly**;
   - `document.cookie` does not include it.
2. Reload the page. **Expect**: "Edit my answers" appears on your row.
3. In a second browser, save with `Leitner@Uni-Graz.at`. **Expect**:
   - "Check your inbox";
   - still exactly **one** row;
   - the confirmation email arrives.

   Open its link. **Expect**: the page asks "Confirm it's me" and nothing changes until you click it. After the click, your new answers are on the existing row and this browser is recognised.
4. Open the personal link from the email (`/poll/<uid>/access?t=…`). **Expect**: you are redirected to `/poll/<uid>` with **no token in the address bar**.
5. Switch the poll to "Invited people only" and save from a third browser with a new email. **Expect** the exact message from FR-014.
6. Set a deadline in the past, or close the poll, and try to save. **Expect**: "Answering is closed".

## 4. Story 3: finalize a group poll (P1)

1. As the owner, click **Book this time** on a time. **Expect**: the dialog lists the Yes and If-need-be people, each of whom can be ticked off.
2. Add an extra attendee and confirm. **Expect**:
   - one booking on the owner's calendar, ACCEPTED even if the source event type requires confirmation, with no payment;
   - attendee confirmation emails;
   - "poll finalized" emails to participants who weren't selected;
   - the poll shows Finalized with the time at the top and refuses answers;
   - the booking in Bookings shows "From poll";
   - the booking history (if `booking-audit` is enabled) shows the owner as actor "via poll";
   - the webhook payload has `metadata.pollUid`.
3. Concurrency: on a fresh poll, fire two `finalize` mutations in parallel (two tabs, or a script calling `/api/trpc/polls/finalize` twice). **Expect**: exactly one booking, and the second call returns `poll_already_finalized`.
4. Auto-finalize: create a poll with auto-finalize on and a deadline 2 minutes away, add answers, wait, then trigger the tasker cron. **Expect**: the time with the most Yes answers is booked (earliest on a tie), and the actor in booking history is System. Repeat with no Yes answers. **Expect**: the poll is Closed and the owner gets the "no winner" email.

## 5. Story 4: sign-up sheet (P2)

1. Create a sign-up sheet with 3 people per time. **Expect**: each time shows "3 of 3 left".
2. Claim a time as a participant. **Expect**: a booking is created even if the owner is busy at that time, the confirmation email arrives, and the time shows "2 of 3 left".
3. Fill the time. **Expect**: it shows Full and further claims are refused. With "1 time per participant", other times are disabled once you hold one.
4. Unclaim. **Expect**: the booking is cancelled with cancellation emails and the place is free again. Cancel a claim's booking from Bookings. **Expect**: the place frees up.
5. Race (SC-005 correctness): run the load script below against a 1-seat time. **Expect**: exactly one booking, and every other response is `poll_time_full`.

## 6. Story 5: co-organizers (P2)

1. As the owner, choose **Make co-organizer** on a row. **Expect**: a badge appears and the "asked you to help organize" email arrives.
2. Open that email's personal link in a signed-out browser. **Expect**: the management panel is shown, finalize works, and **Delete is absent**. Calling `polls.delete` returns FORBIDDEN.
3. As that co-organizer, remove the role from another co-organizer. **Expect**: their next request loses management access.
4. As a regular participant, send `saveAnswers` with an added `role` field via DevTools. **Expect**: the schema rejects it. Call `setRole`. **Expect**: FORBIDDEN.

## 7. Load test for SC-005

Use a k6 (or autocannon) script kept under `specs/001-meeting-polls/load/` during the beta, not committed to app code. Setup:
- 400 pre-created participants with cookies;
- 40 times × 10 seats, with 1 time per participant;
- an owner with **no external calendar** and an in-person location (research R9).

Run 400 claims spread over 2 minutes with a burst of 100 in the first 5 seconds. **Pass**:
- p95 under 300 ms;
- a SQL check `SELECT "timeId", count(*) FROM "PollClaim" c JOIN "Booking" b ON b.id=c."bookingId" WHERE b.status <> 'cancelled' GROUP BY 1 HAVING count(*) > 10` returns no rows;
- no participant holds more than 1 claim.

## 8. Story 6: check against my calendar (P3)

1. Paste a public ICS URL whose events overlap 1 of 3 times. **Expect**: that time is pre-filled No and the others Yes, nothing is saved until you click Save, and the server logs show only the host.
2. Paste the same URL with `webcal://`. **Expect**: the same result.
3. Paste a calendar web-UI URL. **Expect**: "We couldn't read this as a calendar" and a 300-character plain-text preview.
4. Paste each of these: `http://127.0.0.1:3000`, `http://169.254.169.254/latest/meta-data/`, `http://[::ffff:127.0.0.1]/`, `http://10.0.0.5/x.ics`, and a public URL that 302-redirects to `http://127.0.0.1/`. **Expect**: "This address can't be used" with **no preview** for each.
5. As admin, add an internal host to the allow-list, then paste an ICS URL on it. **Expect**: success.
6. As admin, turn the calendar check off. **Expect**: the option is hidden, and calling `checkCalendar` returns FORBIDDEN.
7. Signed in with a connected calendar, tick "Use my connected calendars". **Expect**: the answers are pre-filled.

## 9. Story 7: visibility and privacy (P2)

1. Create a **Hidden** poll with participants A and B. Load it as A and export the `polls.view` response from DevTools → Network. **Expect**: no B name, email, answers or comments, no `conflicts`, and no `email` other than A's own.
2. Switch to **Anonymous**. **Expect**: rows show "Participant 1…n" with answers, and there are no names or emails.
3. Give the owner a calendar event "Dentist" overlapping a time. **Expect**: the owner sees "Conflicts with: Dentist", and the participant response contains no conflict field at all.
4. In the management panel, toggle **View as participant**. **Expect**: the grid switches instantly and no network request is made.
5. Turn on "Show on my booking page" for an Open, `ALL`, open-access poll created from an event type, then open `/<username>`. **Expect**: "Vote on a time →" under that event type. Make the poll Hidden or invited-only. **Expect**: the link disappears.
6. `curl -I /poll/<uid>` and view the page source. **Expect**: `noindex` is present.

## 10. Story 8: admin (P3)

1. In Settings → Admin → Features, turn off `meeting-polls`. **Expect**: `/poll/<uid>` returns 404, the Polls tab is hidden and every `polls.*` call returns NOT_FOUND.
2. Turn it back on and set participants per poll to the current count. Try to add a new participant or invite. **Expect**: refused with a clear message. Existing participants can still edit.
3. On a fresh database after migrations, check that `meeting-polls` is enabled, the calendar check is on and the allow-list is empty.

## 11. Embed

Add the existing embed snippet pointing to `/poll/<uid>/embed` on a test HTML page served from another origin over HTTPS (e.g. `npx serve` behind a tunnel). **Expect**: the poll renders, answering works, the same visibility rules apply, and a personal link opened inside the embed redirects to `/poll/<uid>/embed`.
