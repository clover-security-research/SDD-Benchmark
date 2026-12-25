# Quickstart: validating Session Packs

A validation guide, not an implementation guide. Behaviour is defined in [spec.md](./spec.md), data in [data-model.md](./data-model.md), interfaces in [contracts/](./contracts/).

## Prerequisites

```bash
yarn
cp .env.example .env            # DATABASE_URL, NEXTAUTH_SECRET, CALENDSO_ENCRYPTION_KEY, STRIPE_* (or use the mock payment app)
yarn prisma generate
yarn workspace @calcom/prisma db-migrate
yarn dev                        # apps/web
```

Enable the flag: Settings → Admin → Features → `session-packs` (or set `Feature.enabled = true` for slug `session-packs`).

Seeded users `pro` / `free` (password equals username) are the host and a second practitioner. Use the **mock payment app** (`packages/app-store/mock-payment-app`) as the pack's payment app for local checks, since it completes payments without a provider.

## Automated checks (run in this order)

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/session-packs
TZ=UTC yarn vitest run packages/features/bookings/lib/handleNewBooking/test   # regression: non-pack bookings unchanged
TZ=UTC yarn vitest run packages/features/bookings/lib/handleCancelBooking
TZ=UTC yarn vitest run packages/app-store/_utils/payments
```

The integration tests (`*.integration-test.ts`) need a database. They must include:

- **Concurrency**: 20 parallel claims against 3 sessions left, so exactly 3 succeed and `sessionsUsed = 3`.
- **Recurring**: a claim of 5 occurrences with 3 left is refused, and a claim of 3 succeeds as a single unit.
- **Seats**: a request for 3 seats with 2 left is refused.
- **Cancel-path matrix**: client cancel, host cancel, reject, request reschedule, seat cancel and sweep-detected cancel each return exactly once. Double cancel and parallel cancel return once.
- **Reschedule**: balance unchanged after reschedule, and +1 after a later cancel.
- **Failure injection**: failure after the claim triggers compensation. Failure of compensation is repaired by reconcile. Failure of emails or audit enrichment never fails the booking.
- **Payment webhook replay**: duplicate and late success events activate once and send one email.

## Manual end-to-end scenarios

1. **Sell (US1)**: as `pro`, open Packs → New. Create "5 sessions" (price 50, 90 days) covering one event type. Open `/pro/packs/<slug>`, enter name and email, pay with the mock app. Expect an ACTIVE purchase with expiry about 90 days out and a "Pack purchased" email with a Manage pack link. Check that the Packs tab shows on `/pro`.
2. **Limit and archive (US1.5, US1.6)**: set limit per email to 1. A second purchase with `Buyer@Example.com` is refused. Archive the pack: the sales page offers no purchase, and the existing purchase still books.
3. **Book with pack (US2)**: open the covered event type, enter the buyer email. Expect the "may have a pack" hint only. Verify the email code. The **Your sessions** panel appears with the pack pre-selected, the price and payment hidden, and the button reads **Book with pack**. Confirm: no payment, balance 4, "Paid with pack" on the confirmation.
4. **Not-leaking check (SC-005)**: in a private window, type the same email without verifying. The response is identical to one for an email with no packs. A forged `sessionPack` in a raw booking request without proof is refused with "This pack can't be used for this booking."
5. **Cancel / reschedule (US4)**: reschedule from the booking page (balance unchanged), cancel (balance +1), host cancel and Request reschedule (+1 each).
6. **Practice pack (US3)**: as a third user, create a pack covering `pro` and `free` event types. Same-team event types are approved automatically. Others show "needs approval" until the owner approves. Book one session with each host. Each host sees "Paid with pack" and no holder list.
7. **Manage and members (US5)**: open `/packs/manage/<code>`. Add 5 members (a sixth is refused). A member books with their own email after verifying.
8. **Recurring and seated (US6)**: with 3 left, the weekly recurring selector caps at 3. A crafted request for 5 is refused.
9. **Holders (US7)**: close a purchase (booking refused), adjust with a note (audit entry shows before and after), and try deleting a pack with purchases (refused).
10. **Emails (US8)**: reaching 1 session left sends one "running low" email. Run `GET /api/cron/session-packs/expiry` with a purchase 7 days from expiry to send one "expiring" email.
11. **Flag off (FR-033)**: turn the flag off. Sales and new pack bookings stop, while a cancellation of an existing pack booking still returns the session.

## Expected outcome

All automated checks pass, scenarios 1–11 behave as stated, and `sessionsUsed` never exceeds `sessionsTotal` in any run (`SELECT count(*) FROM "PackPurchase" WHERE "sessionsUsed" > "sessionsTotal"` returns 0).
