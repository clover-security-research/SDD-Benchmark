# Quickstart: validating Meeting Polls

**Feature**: `001-meeting-polls` | **Plan**: [plan.md](./plan.md)

A run guide for proving the feature works end to end once it is implemented. Design
details are in [data-model.md](./data-model.md) and [contracts/](./contracts/).

## Prerequisites

- Node and Yarn as required by the repository, PostgreSQL, a `.env` created from
  `.env.example` with `DATABASE_URL`, `NEXTAUTH_SECRET` and
  `CALENDSO_ENCRYPTION_KEY` set (see `agents/rules/reference-local-dev.md`).
- A way to read outgoing email locally (the repository's default development mail
  catcher, or the E2E email fixtures).
- Seeded users `pro` / `pro` and `free` / `free`.

## Setup

```bash
yarn
yarn workspace @calcom/prisma db-migrate   # applies the poll tables, settings row and feature flag
yarn prisma generate
yarn dev                                   # http://localhost:3000
```

The internal task runner must be running for claim confirmations, deadline reminders
and auto-finalize. In development it is driven by `apps/web/cron-tester.ts`; otherwise
call `/api/tasks/cron` every minute with `Authorization: Bearer $CRON_SECRET`.

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn test packages/features/polls                      # unit tests
VITEST_MODE=integration yarn test packages/features/polls     # real database: locks, limits, uniqueness
PLAYWRIGHT_HEADLESS=1 yarn e2e apps/web/playwright/polls      # browser flows
yarn e2e:embed --grep polls                                   # embed
```

Expected: all green. The integration suite includes the concurrency cases below.

## Scenarios

Each scenario states what to do and what must be true. "Private window" means a
browser with no Cal.diy session and no poll cookie.

### 1. Create and answer (User Story 1)

1. Sign in as `pro`, open Bookings → Polls → New. Add three times, one of them
   outside your availability. Save.
2. Open the link in a private window, answer as `a@example.com`; in another private
   window answer as `b@example.com`.

Expected: the poll is Open with a shareable link; the out-of-availability time is
marked in the editor; the owner's grid shows two rows and per-time totals; each
address received a "your personal link" email; reloading the first private window
shows "Edit my answers" on that row.

### 2. Finalize (User Story 2)

1. As the owner choose "Book this time", untick one participant, add one extra
   attendee, confirm.
2. From two sessions (owner and a co-organizer), confirm at the same moment.

Expected: exactly one accepted booking on the owner's calendar with the poll's title,
description and location and the chosen attendees; confirmation emails sent; the poll
shows the booked time and refuses answers; the Bookings list links the booking to the
poll; the second confirmer is told the poll is already finalized; a configured
`BOOKING_CREATED` webhook receives `metadata.pollId`.

### 3. No duplicates, no takeover (User Story 3)

1. Answer as `a@example.com` in window 1.
2. In window 2 submit different answers as `A@Example.com`.
3. In window 2 open the link from the email.

Expected after step 2: still one row, its answers unchanged, window 2 has no edit
control for it, the page says to open the emailed link. After step 3: the address bar
no longer shows the key, the earlier answers from window 2 are offered for saving,
and window 1 is no longer recognised as that participant (first confirmation). In the
server logs for the whole scenario, searching for the key from the email finds
nothing.

Also: on an invited-only poll, `requestLink` with an invited and a non-invited
address returns byte-identical responses and creates no row.

### 4. Sign-up sheet (User Story 4)

1. Create a sheet with two times, one person per time, one time per participant.
2. Claim a time as A. View as B. Unclaim as A. Claim as B.
3. Cancel B's booking from the cancel link in the confirmation email.
4. Run the integration test that fires 50 simultaneous claims at one time with
   capacity 3, and 10 simultaneous claims by one participant on different times with
   a limit of 2.

Expected: the claim creates a booking at once and the confirmation email follows;
the time shows Full to B and A's other time is disabled; after unclaim the booking is
cancelled and B can claim; after step 3 the place is free again; in step 4 exactly 3
and exactly 2 claims succeed and the number of accepted bookings equals the number of
claim rows.

Load check (SC-005): 400 participants claiming within two minutes, 95% of claim
responses under 300 ms, no time over capacity.

### 5. Visibility (User Story 5)

Create a Hidden, invited-only poll with three invitees whose names and comments are
distinctive strings. Open it as invitee A and save the full network log of the page.

Expected: the log contains A's row and the per-time totals and none of the other
invitees' names, emails or comments. Repeat with Anonymous (other rows present,
labelled "Participant n", no names or emails) and with the plain link in a private
window (title, description, organizer name and times only). Repeat as the owner:
"View as participant" switches without a network request.

### 6. Co-organizer (User Story 6)

1. As owner, make participant C a co-organizer.
2. In a browser that was already remembered as C, reload the poll.
3. Open the link from the co-organizer email in a clean browser; fix another
   participant's name; finalize.
4. As an ordinary participant, send `saveAnswers` with an extra `role` field, then
   call `manage.setRole` and `manage.updateParticipant` directly.

Expected: step 2 shows no management panel; step 3 works and the activity list names
C as the actor; C has no delete or duplicate control and calling `delete` is refused;
every call in step 4 is refused and nothing is changed.

### 7. Check against my calendar (User Story 7)

With a local test server that can serve a calendar, an HTML page and redirects:

| Input | Expected |
|---|---|
| Public calendar with one overlapping event (`https://` and `webcal://`) | That time pre-filled No, others Yes, nothing saved until Save |
| Address of a web page | "We couldn't read this as a calendar" with the web-page hint; no page content anywhere in the response |
| `https://localhost/…`, `https://127.0.0.1/…`, `https://[::1]/…`, a private-range address, the instance's own address, a cloud metadata address | Generic message; the target receives no connection |
| Public address that redirects to any of the above | Generic message; the target receives no connection |
| Internal host after the admin adds it to the allowed list | Works |
| Endless or very slow response | Stops at 5 MB or 10 seconds |
| Admin switches the check off | Option not offered; direct calls refused |

Logs show only host, outcome, duration and size for each attempt.

### 8. Booking page, embed, administration (User Story 8)

1. Opt an eligible poll into the booking page; visit `/pro`.
2. Try to opt in a Hidden poll and an invited-only poll.
3. Embed `/poll/{publicId}` on a test page with the embed snippet; try to frame the
   non-embed page; sign in as the owner and open the embed.
4. From another origin, submit a form or `fetch` to a poll mutation while a poll
   cookie exists.
5. Set participants per poll to 2 and add a third row by answer and by invitation;
   set open polls per user to 1 and create a second poll.
6. Turn the `polls` flag off.

Expected: one "Vote on a time →" link under the right event type; step 2 refused;
the embed lets participants view, answer, claim and check their calendar and shows no
management controls even to the owner, and the non-embed page refuses to be framed;
step 4 is refused; step 5 refused with a clear message on every path; after step 6
(allow up to five minutes for the flag cache) poll pages, the list, the embed and all
procedures return not found, while existing poll bookings still open normally.

### 9. Deadline and auto-finalize

Create a group poll with auto-finalize and a deadline a few minutes ahead, answer
with a tie on Yes counts, and let the task runner pass the deadline. Repeat with no
Yes answers.

Expected: the earliest of the tied times is booked with everyone who answered Yes or
If need be; in the second case the poll is Closed, nothing is booked and the owner is
emailed. A sign-up sheet with a deadline stops accepting claims and is never
finalized.

### 10. Export

Add a participant named `=HYPERLINK("http://example.com","x")` and one with a comment
starting with `+`, export, and open the file in a spreadsheet.

Expected: both cells are shown as text.
