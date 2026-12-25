# Quickstart: Validating Session Packs

**Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

## Set up

Requires Node, Yarn 4, PostgreSQL, a local mail catcher and a `.env` based on `.env.example`, including `CALENDSO_ENCRYPTION_KEY`.

```bash
yarn
yarn workspace @calcom/prisma db-migrate
yarn prisma generate
export MOCK_PAYMENT_APP_ENABLED=1
yarn dev
```

Then:

1. Turn on `session-packs` in the admin feature flags, or set `enabled = true` for that row in `Feature`.
2. Install the mock payment app for one user (the **owner**). Create a second user (the **practitioner**) without it.
3. Give both a visible event type. Give the owner's a price.
4. Keep `/api/tasks/cron` and `/api/cron/session-packs` running, as `apps/web/cron-tester.ts` does for other jobs, or call them manually with the cron key.

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check .
TZ=UTC yarn test packages/features/session-packs
TZ=UTC yarn test packages/features/bookings
VITEST_MODE=integration TZ=UTC yarn test packages/features/session-packs
PLAYWRIGHT_HEADLESS=1 yarn e2e session-packs
```

Integration tests need a real PostgreSQL database, because locks, the `CHECK` constraint and partial indexes cannot be tested with mocks.

| Integration test | Expected | Proves |
|---|---|---|
| 50 simultaneous bookings, 1 session left | 1 succeeds, 49 refused, `sessionsUsed = sessionsTotal` | SC-003 |
| Random sequences of book, reschedule, cancel, reject | Invariant holds after every step | SC-004 |
| Two simultaneous reschedules of one booking | One takes the session, the other is refused | FR-034 |
| Two simultaneous settlements of one payment | One activation, one email | FR-011 |
| Series of 8 with 5 sessions left | Whole request refused, balance unchanged | FR-028 |
| Series of 5 that fails at the third | Two sessions used | FR-028 |
| Booking cancelled directly in the database | Reconciler returns one session | FR-031 |

## Manual scenarios

### 1. Sell a pack (Story 1)

1. As the owner, create a 10-session pack with 90 days' validity for your event type.
2. Open `/<owner>/packs/<slug>` in a private window and buy it.
3. **Expect**: one "Pack purchased" email with a Manage pack link; 10 sessions; expiry 90 days from activation. Reloading the return page changes nothing.
4. Try to delete the pack. **Expect**: refused, with archiving offered.

### 2. Book with it (Story 2)

1. In a new private window, open the event type, pick a slot and enter the buyer's email. **Expect**: only the neutral invitation. An unknown email looks the same.
2. Confirm with the emailed code. **Expect**: the pack is selected, the price is hidden and the button reads "Book with pack".
3. Book. **Expect**: no payment; "Paid with … · 9 left" on screen and in the client's email. The practitioner's email has no balance or link.
4. Book again in the same window. **Expect**: no code.

### 3. Attempts that must fail (Story 2, SC-005)

Send each of these to `/api/book/event` from a client without proof. **Expect** the same refusal and an unchanged balance for the first two, and an ordinary unpaid booking for the third:

- `sessionPackPurchaseUid` with the holder's email
- `sessionPackPurchaseUid` with a proof for a different email
- `metadata.packPurchaseId` or `paid: true`, without selecting a pack

### 4. Reschedule and cancel (Story 3)

1. Reschedule the booking three times, then cancel. **Expect**: 9, 9, 9, then 10 left.
2. Book again, then have the practitioner request a reschedule. **Expect**: 10 left. Open the reschedule link and continue without the pack. **Expect**: normal payment, not a free booking.
3. Move a booking's start time into the past in the database (`Booking.startTime` and `sessionStartsAt`), then cancel it. **Expect**: the session stays used.

### 5. Practice-wide pack (Story 4)

1. Add the practitioner's event type. **Expect**: pending, not on the sales page, not bookable with the pack.
2. Approve it as the practitioner at `/packs/requests`. **Expect**: existing holders can use it immediately, and the booking is labelled "Paid with pack".
3. Withdraw. **Expect**: new pack bookings are refused; the existing booking remains.

### 6. Members (Story 5)

1. Open the Manage pack link in a new window and try to add someone. **Expect**: a request to confirm the buyer's email.
2. Add a member, book as them, then remove them. **Expect**: their link and their bookings with the pack stop at once; the booking made earlier remains.

### 7. Owner tools (Story 6)

Add a cash buyer, adjust the balance with a note, try to go below sessions used (refused), then close the purchase (new bookings refused).

### 8. Seats, embed, emails (Stories 7 and 8)

1. Book two seats in one class with different packs. Cancel one. **Expect**: only that pack changes. Cancel the class. **Expect**: the other is returned.
2. Repeat scenario 2 in an embed on a different site, with third-party cookies blocked.
3. Bring a balance to 1. **Expect**: one "running low" email. Set an expiry 7 days ahead and run the cron job twice. **Expect**: one "expiring" email.

### 9. Turn the flag off

**Expect**: pack pages return 404 and pack bookings are refused, while cancelling an existing pack booking still returns its session.

## Payment providers

Before beta, buy a pack in the sandbox of each supported app. Check success, an abandoned checkout, and closing the tab straight after paying. In the last case the purchase should become active and the email arrive within 2 minutes (SC-008).

## Rollout check

Pages for hosts live under `/packs`, which hides the public profile of a user whose username is `packs` (research R10). Run this before the first deployment, even while the flag is off, because the route exists as soon as the code is deployed:

```sql
SELECT id, username, "organizationId" FROM users WHERE lower(username) = 'packs';
SELECT id, "userId", "organizationId" FROM "Profile" WHERE lower(username) = 'packs';
SELECT id, slug FROM "Team" WHERE lower(slug) = 'packs' AND "parentId" IS NULL;
```

**Expect**: no rows. If there is one, agree a new username with that person and add a redirect for their old booking links before deploying.

## Results of the implementation run (2026-12-25)

- **Not run**: the payment provider checks above. There were no sandbox credentials, so Stripe, PayPal, HitPay, BTCPay Server and Alby were only tested with mocked responses. This must happen before beta.
- **Manual scenarios**: run as Playwright tests against a production build with the mock payment app, except these steps, which only integration tests cover: the host's reschedule request in 4.2, the past booking in 4.3, the class cancelled by the host in 8.1, and the reminder emails in 8.3.
- **SC-007**: with 1,000 purchases for one pack, `forBooker` took 9.8 ms (median), 13.7 ms (p95) and 45.5 ms (maximum) on a local database. Its queries used the access, purchase, event type and redemption indexes.
- **Line coverage** by unit and integration tests: 95% of `packages/features/session-packs`, 90% of the tRPC routers, 87% of the web hooks and helpers, and 6% of the React components, which the Playwright tests exercise instead.
