# Quickstart: Validating Session Packs

How to show that the feature works. Details are in the [data model](./data-model.md) and [contracts](./contracts/).

## Setup

```bash
yarn
cp .env.example .env          # set DATABASE_URL, NEXTAUTH_SECRET, CALENDSO_ENCRYPTION_KEY, CRON_API_KEY
yarn workspace @calcom/prisma db-up
yarn workspace @calcom/prisma db-migrate
yarn workspace @calcom/prisma db-seed
yarn prisma generate
yarn dev
```

1. Turn on the `session-packs` feature as an instance admin.
2. Run a local mail catcher to read the emails.
3. Install a payment app in test mode for the host. The mock payment app works only in E2E runs.
4. Call the cron route while testing:

```bash
curl -X POST http://localhost:3000/api/cron/session-packs -H "authorization: $CRON_API_KEY"
```

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check .
TZ=UTC yarn vitest run packages/features/session-packs
VITEST_MODE=integration TZ=UTC yarn vitest run packages/features/session-packs   # needs Postgres
PLAYWRIGHT_HEADLESS=1 yarn e2e session-packs
```

Concurrency tests must use real Postgres. A mocked database cannot prove them.

## Scenarios

| # | Steps | Expected |
|---|---|---|
| 1 | Create a pack of 10, buy it, return from the payment page | Purchase active, 10 left, one email, listed under Holders |
| 2 | Buy again but close the tab after paying, then run the cron route | Purchase becomes active |
| 3 | Run settlement 10 times at once for one payment | One activation, one email, unchanged expiry |
| 4 | Provider returns a different amount or currency | Not active; problem shown to the owner |
| 5 | Confirm the email in the form and book | No payment, 9 left, email shows "Paid with ..." |
| 6 | In a clean browser, enter the holder's email, then an unknown email | Identical prompt and responses |
| 7 | Post a booking with a known `packPurchaseUid` and no proof | "This pack can't be used for this booking.", balance unchanged |
| 8 | 50 simultaneous bookings, 1 session left | Exactly one succeeds with the pack |
| 9 | Reschedule twice, then cancel | Balance: 9, 9, 9, 10 |
| 10 | Cancel the same booking twice at once; cancel and reschedule at once | One return at most; never both returned and carried over |
| 11 | Request reschedule, then use the old link without a pack | Session returned, and **payment is requested** |
| 12 | Reschedule again from the uid of a booking that was already rescheduled | No free booking |
| 13 | Cancel after the start time | Session stays used |
| 14 | Series of 5 with 4 left | Refused, no bookings created |
| 15 | Series that fails at occurrence 3 | 2 sessions used, the rest available |
| 16 | Two packs in one seated booking: cancel one seat, then the whole booking | Each pack gets back only its own session |
| 17 | Add a colleague's event type, try to use it, approve, use it, withdraw | Refused, works, refused; existing booking kept |
| 18 | Transfer an approved event type to another user | Pack no longer covers it |
| 19 | Add a member, book as the member, remove them, open their old link | Link and booking refused; upcoming booking kept |
| 20 | Book with a guest and inspect the guest's email, calendar entry, webhook and logs | No pack link or balance |
| 21 | Turn the feature off | Sales, lookups and new pack bookings refused; cancellation returns the session; an open payment settles |
| 22 | Open `/<user>/packs` and `/<user>/packs/embed` for an event type named `packs`, and the profile of a user named `packs` | Existing pages still work |

Repeat scenarios 9 and 13 for each path in [research R6](./research.md#r6-returning-sessions-exactly-once).

## Balance reconciliation (SC-004, SC-005)

Must return no rows after any test run:

```sql
SELECT p.id, p."sessionsUsed", p."sessionsTotal", count(r.id) AS counted
FROM "PackPurchase" p
LEFT JOIN "PackRedemption" r ON r."purchaseId" = p.id AND r.status IN ('HELD', 'IN_USE')
GROUP BY p.id
HAVING p."sessionsUsed" <> count(r.id) OR p."sessionsUsed" > p."sessionsTotal";
```

## Regression

Run the existing suites for `handleNewBooking`, `handleSeats`, `RecurringBookingService`, `handleCancelBooking`, `handlePaymentSuccess`, embed and Platform atoms. Bookings without a pack must behave as before.
