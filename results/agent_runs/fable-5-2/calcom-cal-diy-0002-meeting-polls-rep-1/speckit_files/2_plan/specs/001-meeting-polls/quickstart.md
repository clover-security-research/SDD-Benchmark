# Quickstart: validating Meeting Polls

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

A run guide for proving the feature works end to end. Payload and procedure details are in
[contracts/](./contracts/); entities in [data-model.md](./data-model.md).

## Prerequisites

- Local development set up as in `agents/rules/reference-local-dev.md` (PostgreSQL, `.env`, seeded
  users `free` / `pro`, passwords equal to the usernames).
- A local mail catcher configured for outgoing email (the repository's e2e setup captures emails via
  `NEXT_PUBLIC_IS_E2E=1` test emails).
- The internal tasker cron running, or triggered by hand: `GET /api/tasks/cron` (see
  `packages/features/tasker/README.md`).

## Setup

```bash
yarn
yarn workspace @calcom/prisma db-migrate     # applies poll migrations, seeds the two feature flags
yarn prisma generate
yarn dev
```

Check: `/settings/admin/polls` (as an admin) shows Meeting Polls on, calendar check on, limits 50 /
500, no permitted internal hosts.

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .

# unit tests for the slice
TZ=UTC yarn test packages/features/polls
TZ=UTC yarn test packages/lib/safeFetch
TZ=UTC yarn test packages/trpc/server/routers/publicViewer/polls
TZ=UTC yarn test packages/trpc/server/routers/viewer/polls

# database-backed guarantees (unique email, claim capacity, finalize once)
VITEST_MODE=integration TZ=UTC yarn test packages/features/polls

# end to end
PLAYWRIGHT_HEADLESS=1 yarn e2e apps/web/playwright/polls
```

Expected: all green. The integration suite includes the parallel-claim test (many simultaneous claims
on one place → exactly `peoplePerTime` reservations) and the parallel-finalize test (two simultaneous
finalize calls → one booking).

## Manual scenarios

Each scenario lists what to do and what must be true. "Private window" means a browser with no session
and no poll cookie.

### 1. Create, share, answer (Stories 1–2)

1. As `pro`: Bookings → Polls → New poll; title, 30 min, a location, three times (one outside
   availability). Save.
   - The time outside availability has a dashed outline. The poll is Open; the share dialog shows the
     link, Copy and a QR code of the **plain** link.
2. Private window: open the link, enter a name and `a@example.com`, answer, save.
   - One row exists. A "your personal link" email arrived. Reload: "Edit my answers" on your row.
   - Browser dev tools: the cookie `cal_poll_<uid>` is HttpOnly; `document.cookie` does not show it.
3. Second private window: open the personal link from the email.
   - The address bar shows `/poll/<uid>` with no secret. Change an answer and save: still one row.
4. Third private window: open the plain link, enter `A@Example.com` and different answers, save.
   - Message says to open the link sent by email. The grid still shows the old answers; no second row.
   - Open the confirmation email link: the page shows the held answers and a button. Until the button
     is pressed the row is unchanged. Press it: answers applied, this browser is now remembered.
5. Event type menu → "Create poll from this event type" on a paid event type.
   - Fields are prefilled and editable; a notice says poll bookings are made without payment.

### 2. Book the winning time (Story 3)

1. As `pro` on the poll page: "Book this time" on a column; untick one person, add another; confirm.
   - One accepted booking in Bookings with those attendees; calendar event and video link as for any
     booking; confirmation emails sent; the poll is Finalized, shows the booked time, refuses answers.
   - The booking's history names `pro`; its webhook payload has `metadata.pollUid`.
2. Repeat with two browser tabs confirming at the same moment on a fresh poll.
   - Exactly one booking; the other tab is told the poll is already finalized.
3. Try to book the poll's backing event type directly (public booking request with its event type id).
   - Refused as "event type not found". The backing event type is absent from the Event Types page.

### 3. Sign-up sheet (Story 4)

1. Create a sheet: 1 person per time, 1 time per participant, three times.
2. Two private windows, two identified participants, claim the same time as simultaneously as you can.
   - One sees the reservation and, shortly after, the booking; the other immediately sees "this time is
     now full" with the remaining times. One booking exists.
3. The successful participant tries to claim a second time → refused (limit reached), times disabled.
4. Unclaim → booking cancelled (cancellation email), place free again.
5. Claim again, then cancel that booking from Bookings as `pro` → the sheet shows the place free.
6. Set "opens at" in the future on a new sheet → visitors see it and the opening time, claims refused.

### 4. Privacy (Story 5) — inspect the network, not the screen

For each visibility mode, as an identified participant, open the browser's network panel and read the
full response of the poll view request and the page HTML.

- Everyone: other names, answers, comments; **no** email but your own.
- Hidden: your row and totals; `others` is empty; no other name anywhere in the response.
- Anonymous: "Participant n" entries; no other names or emails anywhere in the response.
- All modes: nothing about `pro`'s calendar (add a calendar event overlapping a proposed time first;
  its title must not appear; no conflict flag in the participant response).
- As `pro`: the management view flags the conflicting time and shows the event title. Toggle "View as
  participant": the grid switches with no network request.
- Invited-only poll: in a private window enter (a) an invited address, (b) a random address. Both get
  the same message; nothing is saved; (a) receives a fresh invitation email.

### 5. Co-organizers (Story 6)

1. As `pro`: row menu → Make co-organizer. That person gets an email naming `pro` and the poll.
2. In their browser (personal link): management view is shown; edit a row, invite, close, finalize all
   work; there is no delete.
   - After finalizing: booking history says the co-organizer did it on behalf of `pro`; `pro` is
     notified.
3. As an ordinary participant, replay a save request with an added `"role": "CO_ORGANIZER"` field, and
   call a `manage.*` procedure directly.
   - The first is rejected as an invalid input (unknown key) and the role is unchanged; the second is
     forbidden.
4. As `pro`: Remove as co-organizer while their page is open → their next action is refused and the
   management view disappears.
5. Reset a participant's link → the old link and their remembered browser no longer identify them; a
   new link is emailed.
6. Private window: type the co-organizer's email on the plain link → "check your email"; no management
   view, row unchanged.

### 6. Invitations (Story 7)

Paste three valid addresses, one duplicate, one malformed line, with a message.
- Three unanswered rows, three emails, the malformed line reported, the duplicate not doubled.
- A name such as `=HYPERLINK("http://x","y")` exports to CSV with a leading `'`.

### 7. Check against my calendar (Story 8)

Use a public ICS link with an event overlapping one proposed time.
- That time is pre-filled No, others Yes; nothing saved until Save; `webcal://` form works too.

Then submit each of the following and confirm the dialog says "We couldn't read this as a calendar",
reason "could not be reached", **no preview**:

- `https://localhost/…`, `https://127.0.0.1/…`, `https://[::1]/…`
- `https://10.0.0.1/…`, `https://192.168.1.1/…`, `https://169.254.169.254/latest/meta-data/`
- the instance's own URL
- a public URL that redirects to any of the above
- `http://example.com/cal.ics`

And:

- a public web page (e.g. a sign-in page) → reason "looks like a web page", 300-character preview shown
  as plain text.
- Add an internal test host to the permitted hosts in admin settings → an ICS file there works; a
  non-calendar page there gives a reason but **no** preview.
- Switch the calendar check off in admin → the option disappears and the procedure refuses.
- Server log for a check shows the host, outcome, duration and size, and not the URL's path or query.

### 8. Discovery and embed (Story 9)

- A poll from an event type with "Show on my booking page" off: `pro`'s public page shows nothing.
  Switch it on: "Vote on a time →" under that event type opens the poll. Close the poll: link gone.
- `curl -I` the poll page: `X-Robots-Tag: noindex`, `Cache-Control: private, no-store`,
  `Content-Security-Policy: frame-ancestors 'none'`.
- Embed `/poll/<uid>/embed` in a page on another origin: answering works; as a co-organizer identified
  in that browser, no management controls appear and `manage.*` calls from inside the frame are
  forbidden. Framing `/poll/<uid>` itself is blocked by the browser.

### 9. Admin and limits (Story 10)

- Set max open polls to the number `pro` already has → creating another is refused, naming the limit;
  existing polls untouched.
- Turn Meeting Polls off → nav entry gone, poll links show "unavailable", existing poll bookings still
  listed and intact. Turn it back on → polls are back.

### 10. Deadline behaviour

- Group poll, auto-finalize on, deadline two minutes ahead, some Yes answers → after the deadline and
  the next task run: booked on the time with most Yes (earliest on a tie), history actor is the system.
- Same with no Yes answers → closed, no booking, owner emailed.
- Saving answers one second after the deadline is refused even if the task has not run yet.

## Load check for SC-005

Script 400 identified participants claiming on a sheet (e.g. 20 times × 20 places) within two minutes
against a production build. Record per-request latency of `claimTime` and, afterwards, query active
claims per time and per participant.

Pass: no time above its limit, no participant above theirs, p95 of `claimTime` responses under 300 ms,
every reserved claim eventually `CONFIRMED` with a booking (or `FAILED` with a notification).
