# Quickstart: Validating Meeting Polls

**Feature**: `001-meeting-polls` | Plan: [plan.md](./plan.md) | Contracts: [contracts/](./contracts/) | Data model: [data-model.md](./data-model.md)

This guide proves the feature works end to end. It does not contain implementation code.

## Prerequisites

- Node 22, Yarn 4, PostgreSQL running, `.env` configured (see `agents/rules/reference-local-dev.md`).
- `CALENDSO_ENCRYPTION_KEY` set (personal tokens are encrypted at rest).
- `CRON_SECRET` set if you want to trigger tasker processing manually.

```bash
yarn
yarn prisma generate
yarn workspace @calcom/prisma db-migrate     # applies add_meeting_polls + seed_meeting_polls_feature
yarn dev
```

Seeded users `pro:pro` (owner) and `free:free` (second organizer for race tests) are used below.

## Static checks

```bash
yarn type-check:ci --force
yarn biome check --write .
```

Expected: no new errors.

## Automated tests

```bash
# Unit: projections, auto-finalize choice, email normalisation, CSV sanitising, ICS overlap, URL policy
TZ=UTC yarn vitest run packages/features/polls packages/lib/safeFetch packages/lib/webcal packages/app-store/ics-feedcalendar

# Integration (real DB): repositories, finalize-once race, 400-claim race, FR-015 identity flow, pollOverrides booking path
VITEST_MODE=integration TZ=UTC yarn test packages/features/polls

# E2E (ask before running the full suite)
PLAYWRIGHT_HEADLESS=1 yarn e2e apps/web/playwright/polls.e2e.ts
```

Expected: all pass; coverage for `packages/features/polls` ≥ 80%.

## Manual scenarios

Each maps to a spec user story. "Private window" = a fresh browser profile with no cookies.

### S1 — Create and answer (US1)
1. As `pro`, open `/bookings/polls` → New poll. Title "Spring social", 30 min, Cal Video, three times (one outside working hours).
   - Expect: the outside time has a dashed outline and is accepted.
2. Save. Expect status Open and link `/poll/<uid>` with a 22-char random uid; copy works.
3. Private window A: open link, enter "Ana", `ana@example.com`, answer, Save.
   - Expect: row created; an email with `/poll/<uid>?p=…` (check the dev mail catcher); reopening shows "Edit my answers".
4. Private window B: answer as "Ben".
5. As `pro`: grid shows two rows and per-time Yes / If need be counts.

### S2 — No duplicates (US3)
1. Window C (new): save with `ANA@Example.com `.
   - Expect message "You've already answered this poll. We've emailed you a link to edit your answers."; still one Ana row; her answers unchanged.
2. Open the emailed link in C. Expect: URL loses `?p=`; banner offers the answers typed in step 1; saving updates Ana's row.
3. DevTools → Application → Cookies: `cal_poll_<uid>` is HttpOnly; `document.cookie` does not show it.

### S3 — Visibility (US6, SC-006)
1. Create a Hidden poll with three participants. As one participant, inspect the `polls.get` network response.
   - Expect: only own row (with own email) + totals; no other names/emails; no conflict data.
2. Switch the poll to Anonymous: others appear as "Participant 1…n", no names/emails.
3. Switch to Everyone sees everything: names and answers visible, no other emails anywhere in the payload.
4. As owner, toggle "View as participant": grid switches with no network request.
5. Owner with a connected calendar event overlapping a time: owner sees "Conflicts with: <title>"; co-organizer sees a conflict marker without title; participant payload contains neither.

### S4 — Finalize (US2)
1. On S1's poll, "Book this time" on the top column. Expect Ana/Ben pre-selected per their answers; add "Cleo, cleo@example.com"; confirm.
2. Expect: exactly one ACCEPTED booking in `/bookings/upcoming` with title "Spring social", Cal Video link, three attendees, a "From poll" badge; confirmation emails; "poll finalized" emails with ICS; poll page shows the booked time on top and refuses saves.
3. Race: open the panel in two sessions (owner + co-organizer), click confirm in both within the same second. Expect one booking; the second sees "already finalized".
4. Source event type with requires-confirmation and a price: finalize → booking ACCEPTED, no payment; the editor showed the no-payment notice at creation.

### S5 — Sign-up sheet (US4, SC-005)
1. Create a sign-up sheet: 1 person per time, 1 time per participant, 5 times.
2. Participant claims a time → booking created on owner's calendar, confirmation email, confirmation screen shows booking. Time shows Full for others.
3. Unclaim → booking cancelled with cancellation emails; place freed.
4. Race test is automated (integration suite): 400 participants, 50 fire on the same time concurrently. Expect: one claim per time, zero participants over limit, p95 claim latency ≤ 300 ms with stubbed calendar providers.

### S6 — Co-organizer (US5)
1. Owner → "Make co-organizer" on Ben. Expect badge + email "… asked you to help organize 'Spring social'".
2. In Ben's browser: management panel opens; finalize/invite/close/export work; Delete is not offered; calling `polls.delete` directly is refused.
3. As Ana (participant), send a crafted `saveAnswers` with `role: "CO_ORGANIZER"` → field ignored/rejected; `polls.setRole` → Forbidden.
4. Remove co-organizer role → Ben's next request shows the participant view.

### S7 — Invites and access (US7, US6-5)
1. Invite five lines incl. one duplicate and one invalid. Expect: 4 rows, 4 distinct emails, duplicate and invalid reported.
2. Set access to "Invited people only"; save with an uninvited email → "This poll is for invited people…".
3. Share dialog: QR code renders; PNG download and print work.

### S8 — Calendar check (US8, SC-007)
Serve test fixtures locally (e.g. a static server) and use a tunnel or allowlist as needed.
1. Public ICS with an event overlapping one time → that time pre-filled No, others Yes, nothing saved until Save.
2. `webcal://` variant → works (fetched over HTTPS).
3. URL returning an HTML login page → "We couldn't read this as a calendar" + ≤ 300 chars shown as text (HTML not rendered).
4. `http://127.0.0.1/…`, `http://169.254.169.254/latest/meta-data/`, `http://[::1]/`, a hostname resolving to `10.x`, and a public URL that 302-redirects to `http://127.0.0.1` → all give "This calendar address can't be reached from this server"; no content shown; server logs only host/status/duration/size.
5. Admin adds an internal hostname to the allowlist at `/settings/admin/polls` → its feed is read. Metadata IP is still refused even if allowlisted via DNS.
6. Admin disables Check against my calendar → option hidden; direct call returns not found.

### S9 — Booking page, deadlines, auto-finalize (US9)
1. Poll from event type with "Show on my booking page" on → `/<username>` shows "Vote on a time →" under that event type; with it off → no link.
2. Set a deadline 2 minutes ahead with auto-finalize; trigger tasker: `curl -H "Authorization: Bearer $CRON_SECRET" http://localhost:3000/api/tasks/cron` after the deadline. Expect booking on most-Yes time (tie → earliest) with Yes + If need be attendees.
3. Same with no Yes answers → poll Closed, owner emailed, no booking.
4. Past the deadline, saves/claims/calendar checks are refused even before the task runs.

### S10 — Manage (US10)
1. Duplicate with "copy invite list" → new Open poll, rows with names/emails only, no emails sent.
2. Export CSV → columns name, email, role, one per time, comment; a name like `=HYPERLINK(...)` is exported prefixed with `'`.
3. Delete a finalized poll → poll gone; booking still in `/bookings/upcoming`.
4. Remove a time with answers → answers removed; on a sign-up sheet with claims → refused.
5. Embed `/poll/<uid>/embed` via the embed snippet on a test page → renders and works under the same visibility rules.

### S11 — Feature flag (FR-048)
1. `/settings/admin/flags` → disable `meeting-polls`.
2. Expect `/poll/<uid>`, `/poll/<uid>/embed`, `/bookings/polls` → 404; `polls.*` → NOT_FOUND; existing bookings unaffected.
