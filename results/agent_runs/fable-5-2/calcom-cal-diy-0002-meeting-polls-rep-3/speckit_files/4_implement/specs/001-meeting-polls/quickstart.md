# Quickstart: validating Meeting Polls

A run/validation guide for the finished feature. Interfaces are in [contracts/](./contracts/), entities in
[data-model.md](./data-model.md), reasoning in [research.md](./research.md).

## Prerequisites

- Local setup per `agents/rules/reference-local-dev.md` (Postgres, `.env`, `yarn`), seeded users
  `pro:pro` (owner) and `free:free`.
- A mail catcher for outgoing email (the repo's `packages/emails` dev setup / MailHog) so links can be read.
- `CRON_API_KEY` set in `.env`.

## Setup

```bash
yarn workspace @calcom/prisma db-migrate   # applies add_meeting_polls + seed_meeting_polls_feature (flag on)
yarn prisma generate
yarn dev                                   # web app on http://localhost:3000
```

Trigger background work by hand while testing:

```bash
curl -s -H "authorization: $CRON_API_KEY" http://localhost:3000/api/cron/polls
```

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/polls            # services, policy, projections, fetcher
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/polls
TZ=UTC VITEST_MODE=integration yarn test packages/features/polls   # DB-backed: uniqueness, claim concurrency, finalize CAS
PLAYWRIGHT_HEADLESS=1 yarn e2e apps/web/playwright/polls           # poll specs only; ask before running the full E2E suite
```

Expected: all pass. The suites that matter most and what they prove:

| Suite | Proves |
|-------|--------|
| Policy matrix (viewer × poll state × action) | FR-019–FR-022, SC-007 |
| Projection contract (viewer × visibility × access; marker strings absent from serialized output) | FR-024, FR-025, SC-006 |
| Recognition (redeem, reset, pending confirm, proof levels, embed sessions) | FR-011–FR-018 |
| Claim concurrency (N parallel claims on one place; parallel claims by one participant) | FR-038, SC-005 (correctness half) |
| Finalize race (two finalizes; finalize vs. cron) | FR-034 |
| Safe calendar fetcher (table of destinations, redirects, rebinding, size/time) | FR-043–FR-045, SC-008 |
| Backing event type guard (public booking endpoint refused) | FR-038, FR-047 |
| CSV neutralisation | FR-009 |

## Manual scenarios

Each maps to a user story's Independent Test in [spec.md](./spec.md).

1. **Create and share (US1)** — sign in as `pro`, Bookings → Polls → New poll, three times (one outside
   availability → dashed), save. Expect: share dialog with link + QR code; poll listed as Open. Create a
   second one from an event type with a price → no-payment notice.
2. **Answer and return (US2)** — open the link in a private window, answer as `a@example.com`. Expect one
   row, a "personal link" email. Open the emailed link in another browser: the address bar loses `#k=…`,
   "Edit my answers" is offered, still one row. In a third browser type `A@Example.com` and save: message
   that a confirmation was sent, the row is unchanged; open the mail, press Confirm → answers applied.
3. **Book the winner (US3)** — as owner choose "Book this time", untick one person, confirm. Expect one
   accepted booking in Bookings and the connected calendar, normal confirmation mails, poll Finalized and
   linked to the booking; saving answers is refused. Repeat with two tabs confirming at once → one booking.
4. **Sign-up sheet (US4)** — sheet with 1 place / 1 time per person. Claim as A → "place held", then the
   booking appears; time shows Full. B cannot claim it; A cannot claim a second. Release as A → booking
   cancelled, place free. Then run the load check below.
5. **Invitations (US5)** — invite two addresses (one malformed line reported). Open one invitation link:
   no name/email entry. Switch to invited-only: a non-invited email is refused with the US5-3 message; a
   visitor on the plain link sees no rows.
6. **Co-organizer (US6)** — make B co-organizer; B's new emailed link in a clean browser shows the
   management panel without Delete; B corrects a name and finalizes; booking history shows "through poll,
   by B, on behalf of owner". Remove the role while B's tab is open → B's next action is refused.
   Check: B's *older* browser session (created before the appointment, without an emailed link) has no
   management panel.
7. **Visibility (US7)** — Hidden poll with A and B. As A, save the full network responses of the poll page
   and search them for B's name and email → not found; only totals. Anonymous → "Participant n", no names.
   As owner, "View as participant" switches without a network round-trip. As co-organizer, a conflicting
   time shows "owner is busy" only.
8. **Calendar check (US8)** — paste a public ICS link with an event overlapping one time → that time No,
   others Yes, nothing saved until Save. Then, each expecting the stated outcome and **no** request reaching
   the target (watch a listener on the target):
   `https://localhost:3000/…`, `https://127.0.0.1/…`, `https://10.0.0.5/…`, `https://169.254.169.254/…`,
   a public URL that redirects to `https://127.0.0.1/…`, a hostname resolving to a private address →
   "can't be checked". A public HTML page → "couldn't read" with a 300-character plain-text preview.
   Add an internal host on `/settings/admin/polls` → its calendar is read; a non-calendar page on it →
   "couldn't read" without preview. Switch the check off → option gone and the call refused.
9. **Booking-page link and embed (US9)** — poll from an event type: owner's public page shows nothing;
   switch on "Show on my booking page" → "Vote on a time →"; close the poll → gone. Embed the poll with the
   embed snippet: answering works, no management actions, link to open the poll page. Try to book the
   backing event type directly (`POST /api/book/event` with its id) → refused.
10. **Admin (US10)** — `/settings/admin/polls`: switch off → list, poll pages and procedures behave as
    not found; switch on → polls back unchanged. Lower "max open polls" below the owner's count → next
    create refused with the limit named.

## Load check for SC-005

Seed a sheet with 40 times × 10 places and 400 participants with sessions, then fire 400 concurrent
`polls.claim` calls spread over two minutes plus a burst of 200 on a single time (script under
`apps/web/playwright/polls/` or a k6/autocannon script kept out of CI). Expect: p95 time-to-acknowledge
(reserved/refused) < 300 ms; for every time `claims ≤ places`; for every participant
`claims ≤ times per participant`; every `RESERVED` claim becomes `CONFIRMED` with a booking or is released;
no booking exists without a claim after the cron has run once.

## Done when

All automated suites pass, the ten scenarios behave as described, and the load check holds its invariants.
