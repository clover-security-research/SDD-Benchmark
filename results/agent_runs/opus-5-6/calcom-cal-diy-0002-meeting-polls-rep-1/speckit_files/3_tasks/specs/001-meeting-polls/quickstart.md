# Quickstart: Validate Meeting Polls

Checks that prove the feature works end to end. Details are in the [API](./contracts/trpc-api.md), [booking](./contracts/booking-integration.md), [calendar check](./contracts/calendar-check.md) and [pages](./contracts/pages-and-emails.md) contracts.

## Setup

Needs Node and Yarn as set in the repository, PostgreSQL, and a mail catcher (`packages/emails/docker-compose.yml`).

```bash
yarn install
cp .env.example .env        # DATABASE_URL, NEXTAUTH_SECRET, CALENDSO_ENCRYPTION_KEY, CRON_API_KEY, CRON_SECRET, mail settings
yarn workspace @calcom/prisma db-migrate
yarn prisma generate
yarn workspace @calcom/prisma db-seed
yarn dev
```

Scheduled work, in a second terminal (repeat it to simulate the minute cron):

```bash
curl -X POST -H "Authorization: Bearer $CRON_SECRET" http://localhost:3000/api/tasks/cron
```

Sign in as `pro` / `pro`. Leave `UNKEY_ROOT_KEY` unset, so that the poll's own rate limits are tested.

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check .
TZ=UTC yarn vitest run packages/features/polls apps/web/modules/polls packages/emails
TZ=UTC yarn vitest run packages/features/bookings        # existing booking tests, unmodified
VITEST_MODE=integration TZ=UTC yarn test packages/features/polls
PLAYWRIGHT_HEADLESS=1 yarn e2e poll-
```

Expected: everything passes. The integration tests need a real PostgreSQL, because locks and simultaneous requests cannot be shown with mocks.

## Scenarios

### 1. Create and answer (US1)

1. Bookings → Polls → New. Choose five times, one outside availability. **Expect** that time to be marked, and a link after saving.
2. Open the link in a private window, and save answers with a new address. **Expect** one row and one personal-link email.
3. Reload and edit. **Expect** the same row to change.
4. Inspect the `polls.get` response. **Expect** no other email addresses, conflicts or availability marks.

### 2. Return without a duplicate (US2)

1. In another private window, save with the same address in capitals. **Expect** a code prompt and an unchanged row.
2. Enter five wrong codes, then the right one. **Expect** refusal.
3. Ask for a new code and enter it. **Expect** the new answers on the one existing row.
4. Open the personal link. **Expect** `#k=…` to vanish from the address bar and not to appear in server logs.

### 3. Finalize once (US3)

1. Confirm "Book this time" in two organizer windows together. **Expect** one booking; the other window says it is already finalized.
2. Repeat with a source event type that has a price and needs confirmation. **Expect** an accepted booking.
3. Set auto-finalize and a deadline one minute ahead, and run the cron twice at once afterwards. **Expect** one booking.

### 4. Sign-up sheet (US4)

1. Set an opening time one minute ahead and call `claim` directly. **Expect** refusal until then.
2. Claim a time that overlaps an event on the owner's calendar. **Expect** success and a booking on screen at once; the email and calendar entry after the next cron run.
3. Cancel from the email link. **Expect** the place to be free.
4. Claim, unclaim before the cron runs, then run it. **Expect** no calendar entry left behind.

### 5. Co-organizer (US5)

1. Promote a row whose browser was never confirmed. **Expect** no management panel there.
2. Open the emailed link elsewhere. **Expect** every action except delete.
3. Demote while that panel is open, then try an action. **Expect** refusal.
4. Send `role: "CO_ORGANIZER"` in `saveAnswers`. **Expect** no effect.

### 6. Privacy (US6)

1. Compare `polls.get` as participant, visitor and embed for each visibility with the [view table](./contracts/trpc-api.md#views).
2. On a Hidden poll, type an invited, an uninvited and an unknown address. **Expect** the same response and similar timing.
3. Finalize it with three attendees. **Expect** no attendee to see another in the email, `.ics` file, calendar entry or `/booking/<uid>`.

### 7. Calendar check (US7)

Test a valid feed, a `webcal://` link that redirects, a login page, `http://127.0.0.1:3000`, `https://169.254.169.254`, and a public address that redirects to a private one. **Expect** the contract's results, and no connection to the internal addresses. Approve a private host and port as administrator. **Expect** it to work, without a preview when it returns a web page.

### 8. Discovery and administration (US8, US9)

1. Use an account with **one** public event type and turn on "Show on my booking page". **Expect** the profile to show the link instead of redirecting.
2. Change the poll to invited only. **Expect** the link to disappear.
3. Turn the feature off. **Expect** pages, embed, API and cron work to stop, and bookings to remain.

## Load test (SC-005, SC-006)

Run against a **production build** and a local PostgreSQL, using `packages/features/polls/scripts/claim-load.ts`.

| Run | Pass |
|-----|------|
| 400 people claim within two minutes, all from one network address | 95% under 300 ms on the server; none rate limited |
| 50 simultaneous claims for one place, repeated 20 times | Exactly one success each time |
| 10 simultaneous claims by one person with a limit of one | At most one success |

Afterwards, check in the database that no time has more accepted claims than places and no person exceeds the limit. Run it before building the sheet interface, because a failure changes the design (see [risks](./research.md#risks-to-verify-during-implementation)).

## Before beta

- Graz: add `cloud.ling.uni-graz.intern:443` to the approved hosts.
- Harbourside: turn on "Show on my booking page" for its polls.
- Every install: confirm that `/api/tasks/cron` runs each minute, and that no user is named `poll`.
- Test real calendar links from the six providers in SC-010.
