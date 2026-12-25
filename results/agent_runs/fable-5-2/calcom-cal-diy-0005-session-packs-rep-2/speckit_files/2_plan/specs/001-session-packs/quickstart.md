# Quickstart: validating Session Packs

A run guide for proving the feature works end to end. Entities are in [data-model.md](./data-model.md); interfaces in [contracts/](./contracts/).

## Prerequisites

- Local setup as in `agents/rules/reference-local-dev.md` (PostgreSQL, `.env` with `NEXTAUTH_SECRET` and a 32-character `CALENDSO_ENCRYPTION_KEY`).
- An email catcher for local mail (the product's usual local mail settings), to read the one-time code and the pack emails.
- Seeded users `pro` and `free` (password equals username).

## Setup

```bash
yarn
yarn workspace @calcom/prisma db-migrate   # applies the session-pack tables and seeds the flag (off)
yarn prisma generate
yarn dev
```

1. Sign in as an instance admin, open `/settings/admin/flags` and enable `session-packs`.
2. Sign in as `pro` and install a payment app. **Mock Payment App** (`packages/app-store/mock-payment-app`, used by `apps/web/playwright/payment.e2e.ts`) gets a pack provider for local and automated runs and is not offered for packs in production. For a real provider, install Stripe (test mode) or PayPal (sandbox) and point the provider's webhook at `/api/session-packs/payment/stripepayment/webhook` or `/api/session-packs/payment/paypal/webhook`.

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/session-packs
TZ=UTC yarn vitest run packages/features/bookings/lib/handleNewBooking/test   # existing booking tests must stay green
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/sessionPacks packages/trpc/server/routers/publicViewer/sessionPacks
```

Integration tests (real database, files named `*.integration-test.ts`) cover the concurrency and exactly-once properties: two simultaneous bookings on a pack with one session; every cancel, decline, lapse and reschedule route from research R2; repeated payment notifications. The stress scenario for SC-003 (1,000 mixed attempts) is one of them.

End to end, when asked to run E2E: `PLAYWRIGHT_HEADLESS=1 yarn e2e` with `apps/web/playwright/session-packs.e2e.ts`.

## Manual scenarios

Each maps to a user story in [spec.md](./spec.md).

### 1. Create and sell (US1)

1. As `pro`: **Packs → New**. Title "10-class pass", 10 sessions, a price, 90 days, the payment app, one own event type. Save.
   - Expect the pack listed, and a **Packs** tab at `/pro?tab=packs` linking to `/payment/packs/pro/10-class-pass`.
2. Try 0 and 101 sessions, price 0, validity 29 and 731, no event type. Expect each to be refused with the field named.
3. In a private window open the sales page, enter name and email, start checkout, and close the tab without paying. Open `/payment/pack-purchased/<purchaseUid>`.
   - Expect "Waiting for payment"; the purchase is not active in **Holders**.
4. Repeat and pay. Expect **Pack purchased** in the mailbox with a Manage pack link, and the purchase `ACTIVE` with an expiry 90 days out.
5. Send the provider's notification again. Expect no change and no second email.
6. Try to delete the pack. Expect refusal and the offer to archive. Archive it: the sales page is 404, the Packs tab is gone, the purchase still works.

### 2. Book with a pack (US2)

1. In a fresh browser open the covered event type, pick a slot, type the buyer's email.
   - Expect the **Use a session pack** control and nothing about any pack. Type an address with no pack: the form looks the same.
2. Use the control, enter the code from the email.
   - Expect **Your sessions** with the pack pre-selected, no price, button **Book with pack**.
3. Confirm. Expect a paid booking with no payment step, "Paid with 10-class pass · 9 left" on the confirmation and in the email, and 1 used in Holders.
4. Reload the event type next day in the same browser: no code is asked.
5. From another browser, replay the booking request with the same `sessionPackPurchaseUid` and the buyer's email but no cookie.
   - Expect HTTP 400 "This pack can't be used for this booking." and no booking.
6. Untick **Use a session from this pack**: the price and payment step return.

### 3. Reschedule and cancel (US3)

1. Reschedule the booking from its booking page. Expect the balance unchanged and the new booking labelled **Paid with pack**.
2. Reschedule twice more, then cancel. Expect the balance back where it was before the first booking (SC-006).
3. Cancel again through another route (host's Bookings list). Expect no further change.
4. As host use **Request reschedule** on a pack booking. Expect the session returned.
5. Book an event type that requires confirmation with the pack, then decline it as host. Expect the session returned.

### 4. Practice-wide pack (US4)

1. As `pro`, edit a pack, search **Valid for** for `free` and add one of their public event types.
   - Expect "Awaiting approval". Booking that event type with the pack is refused.
2. As `free`, open `/event-types/packs/requests` and approve. Expect the holder from scenario 1 can book it at once, and `free` sees the booking labelled **Paid with pack** but cannot open the pack's Holders.
3. Withdraw approval. Expect new pack bookings refused and the existing booking untouched.

### 5. Manage pack and members (US5)

1. Open the Manage pack link. Expect pack, sessions left, expiry, members, sessions.
2. Add five members, then a sixth. Expect the sixth refused, and the buyer emailed for each change.
3. Use **Book with this pack** as a member. Expect the Booker with the pack pre-selected and no code step.
4. Open `/payment/pack/not-a-real-token`. Expect the standard not-found page.

### 6. Holders (US6)

1. **Holders → Add holder**. Expect an active purchase and the Pack purchased email.
2. Adjust sessions without a note, then below the used count. Expect both refused.
3. Close a purchase. Expect new bookings refused and upcoming bookings listed.
4. Replace the Manage pack link. Expect the old link to stop working.

### 7. Recurring and seats (US7)

1. With five sessions left, open a weekly recurring event type. Expect at most five occurrences offered; after booking, zero left.
2. On a seated event type, book two seats with two different packs, cancel one seat. Expect only that pack to get its session back.

### 8. Reminders (US8)

1. Book until one session is left. Expect one **Pack running low** email.
2. Set a purchase's expiry to six days from now in the database and call the cron route:

```bash
curl "http://localhost:3000/api/cron/session-packs?apiKey=$CRON_API_KEY"
```

   Expect one **Pack expiring** email; a second call sends none.

### 9. Switch off

Disable `session-packs`. Expect Packs gone from the navigation, sales and Manage pages 404, a booking request naming a pack refused, existing bookings unchanged, and balances intact after turning it on again.
