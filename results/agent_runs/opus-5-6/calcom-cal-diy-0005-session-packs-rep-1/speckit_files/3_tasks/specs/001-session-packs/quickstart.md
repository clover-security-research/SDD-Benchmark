# Quickstart: Validating Session Packs

How to prove the feature works end to end once it is built. Details: [data model](data-model.md), [contracts](contracts/).

## Setup

```bash
yarn
cp .env.example .env            # set the values below
yarn workspace @calcom/prisma db-migrate
yarn prisma generate
yarn workspace @calcom/prisma db-seed
yarn dev
```

| Variable | Needed for |
|---|---|
| `DATABASE_URL`, `DATABASE_DIRECT_URL`, `NEXTAUTH_SECRET` | Everything |
| `CALENDSO_ENCRYPTION_KEY` | Personal links and codes; changing it invalidates both |
| `CRON_API_KEY` | Scheduled job |
| `STRIPE_PRIVATE_KEY`, `STRIPE_WEBHOOK_SECRET` | Stripe checkout |

Enable `session-packs` under admin feature flags. For Stripe, subscribe the Connect webhook at `/api/integrations/stripepayment/webhook` to `checkout.session.completed` and `checkout.session.async_payment_succeeded`.

## Automated checks

```bash
yarn type-check:ci --force
TZ=UTC yarn test packages/features/session-packs
VITEST_MODE=integration yarn test packages/features/session-packs
TZ=UTC yarn test packages/features/bookings        # existing assertions unmodified
PLAYWRIGHT_HEADLESS=1 yarn e2e session-packs
yarn biome check .
```

These must exist and pass:

| Test | Proves |
|---|---|
| 50 simultaneous bookings for the last session: 1 succeeds, 49 refused, balance 0 | SC-004 |
| Random sequences of book, reschedule, reject, cancel: balance always matches live sessions | SC-005 |
| Every row of the "returned or moved" table in [booking-lifecycle.md](contracts/booking-lifecycle.md) | FR-026 to FR-030 |
| `lookup` for an unproven email with and without a pack: identical response, no purchase query | SC-006 |
| Same confirmation twice; wrong amount, currency and account | FR-009 |
| Deleting a pack with a purchase fails; deleting the owner's account succeeds | FR-001 |
| Six simultaneous member additions: five succeed | FR-035 |
| No link or balance in host, guest and other seat emails, webhooks or calendar events | FR-033 |
| Another host calls every owner procedure: `NOT_FOUND` | FR-037 |

## Manual scenarios

Use two browsers: **A** for the host `pro:pro`, **B** private, for the client.

1. **Sell.** A: create a 10-session pack for a paid event type. B: open the sales page and pay. *Expect*: purchase active, one email, holder visible to A. Resend the provider event: nothing changes.
2. **Abandon.** B: start checkout with another email and leave. *Expect*: no pack usable for that email.
3. **Book.** B: open the emailed link, choose "Book with this pack", book. *Expect*: no payment, no code, 9 left, booking accepted rather than pending.
4. **New browser.** Enter the same email in a third browser. *Expect*: only "Have a pack? Confirm your email". Enter the code: the panel appears. Separately, five wrong codes stop a code working.
5. **Forged use.** Send `POST /api/book/event` with the purchase uid and email but no cookie. *Expect*: 400 `pack_cannot_be_used`, balance unchanged.
6. **Move and cancel.** Reschedule twice, then cancel. *Expect*: 9 left after each move, 10 after cancelling.
7. **Request reschedule.** Book again; A requests a reschedule and the session returns. B follows the link without selecting a pack. *Expect*: payment is required.
8. **Old link.** Reuse the reschedule link of an already moved booking. *Expect*: no second booking on that session.
9. **Colleague.** A adds another host's event type. *Expect*: "Awaiting approval", not advertised, not bookable. Approve: covered at once. Withdraw: new bookings stop, existing ones stay.
10. **Series.** With 5 left, choose more than 5. *Expect*: capped at 5. Submitting 6 directly books nothing.
11. **Seats.** Two clients, one with a pack and one paying, book one slot. *Expect*: one session used, the other client still has to pay. Cancel the pack seat: only its session returns.
12. **Leaked link.** Open the buyer's link in another browser, then A replaces it. *Expect*: the old link fails **and** the other browser loses access.
13. **Embed.** Repeat 3 and 4 in an embedded Booker, including Safari.
14. **Switch off.** Disable the flag. *Expect*: every pack page is 404 and booking with a pack is refused, but cancelling a pack booking still returns its session.

Scenarios 7 and 11 need a payment app that works for ordinary bookings, so not Stripe (see [plan.md](plan.md#needs-attention)).

## Before beta

- No user is named `session-packs`.
- The scheduled job runs at least every 5 minutes.
- Each design partner's payment provider has been confirmed in its sandbox.
- Reconciliation logs show no corrections during testing.
