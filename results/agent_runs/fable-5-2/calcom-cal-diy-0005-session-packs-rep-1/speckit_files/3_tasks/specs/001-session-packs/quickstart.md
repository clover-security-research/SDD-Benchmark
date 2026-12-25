# Quickstart: validating Session Packs

A run guide for proving the feature works end to end once implemented. Behavioural details are in [contracts/](./contracts/) and [data-model.md](./data-model.md); this file only says how to exercise them and what to expect.

## Prerequisites

- Local setup per `agents/rules/reference-local-dev.md` (`yarn`, `.env`, PostgreSQL, `yarn workspace @calcom/prisma db-migrate`).
- `CALENDSO_ENCRYPTION_KEY` set (pack links and email proofs are derived from it; pack endpoints fail closed without it).
- `MOCK_PAYMENT_APP_ENABLED=true` to pay without a real provider, or Stripe test keys with a connected test account.
- `CRON_API_KEY` set to call the maintenance route by hand.
- A mail catcher (the E2E `emails` fixture, or the local SMTP inbox configured in `.env`).

## Setup

```bash
yarn prisma generate
yarn workspace @calcom/prisma db-migrate        # applies the pack tables and the flag seed
yarn dev
```

1. Sign in as an admin → **Settings → Admin → Flags** → enable `session-packs`.
2. Sign in as `pro` (password `pro`), install the mock payment app (or Stripe).
3. Have a second user (`free`) with one public event type for the practice-wide scenarios.

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/session-packs
TZ=UTC yarn vitest run packages/features/bookings/lib/handleNewBooking/test/session-pack
TZ=UTC yarn vitest run packages/features/bookings/lib/handleCancelBooking
VITEST_MODE=integration TZ=UTC yarn vitest run packages/features/session-packs   # needs a database
PLAYWRIGHT_HEADLESS=1 yarn e2e session-packs                                     # run on request only
```

Expected: all green. The integration suite is the one that proves SC-004 and SC-005 against a real database (concurrent use of the last session; reschedule/cancel sequences).

## Manual scenarios

Each maps to a user story in [spec.md](./spec.md). "Balance" means *used / total* in **Packs → Holders**.

### 1. Create and buy (US1)

1. As `pro`: **Packs → New**: 3 sessions, price 30.00, 90 days, mock payment app, one own event type (a paid one). Save.
   - Expect: pack listed; `/pro?tab=packs` shows it; `/pro/packs/<slug>` is the sales page.
   - Try sessions 0 or 101, price 0, validity 10, no event type → each refused with a field message.
2. In a private window open the sales page, enter name + `ana@example.com`, pay.
   - Expect: return screen says purchased; Holders shows an active purchase 0 / 3 with an expiry 90 days out; "Pack purchased" email with a Manage link arrives.
3. Start another checkout and abandon it; open `/pro/packs/<slug>/purchased?ref=<that uid>`.
   - Expect: "not paid yet"; Holders shows it as awaiting payment; it cannot be used to book.
4. Try to delete the pack → refused, archive offered. Archive → gone from `/pro?tab=packs` at once; the purchase still works. Unarchive for the next steps.

### 2. Book with the pack (US2)

1. Private window, open the covered event type, pick a slot, type `ana@example.com`.
   - Expect: **no** pack shown; only "Have a pack? Confirm your email". Typing an address without a pack looks identical.
2. Confirm the email with the code from the inbox.
   - Expect: **Your sessions** panel, pack pre-selected, price hidden, button "Book with pack". After booking: "Paid with <title> · 2 left"; no payment page; balance 1 / 3; host's booking list shows "Paid with pack".
3. Reload the event type in the same browser → no code asked again.
4. Refusals (each must answer "This pack can't be used for this booking." and leave the balance unchanged) — replay the booking request with:
   - the proof cookie removed;
   - another email in the form;
   - `sessionPack.purchaseUid` of the abandoned purchase;
   - a `metadata` field pretending the booking is pack-paid and no `sessionPack` (expect: treated as a normal paid booking, payment required).
5. Wrong code 5 times → the code stops working; a 6th request for codes within the hour is refused.

### 3. Reschedule and cancel (US3)

1. Reschedule the booking from step 2 three times (twice as client, once as host) → balance stays 1 / 3.
2. Cancel it → balance 0 / 3. Call the cancel endpoint again → still 0 / 3.
3. Book again, then as host use **Request reschedule** → balance returns to 0 / 3; rebook through the reschedule link with the pack → 1 / 3; rebook without the pack instead → payment is requested.
4. On an event type that requires confirmation: book with the pack (balance +1 while pending), decline as host → balance back.

### 4. Practice-wide pack (US4)

1. As `pro`, edit the pack → Valid for → search `free` → add their event type. Expect "awaiting approval"; the sales page does not list it; booking it with the pack is refused.
2. As `free`: **Packs → Covering my event types** → approve. Expect: Ana books `free`'s event with the existing purchase; `free` sees the booking with "Paid with pack" but no Holders access (open `/packs/<id>` as `free` → not found).
3. `free` withdraws → new bookings with the pack on that event are refused; the existing booking is unchanged.
4. Try to add a hidden event type id by editing the request → save refused.

### 5. Manage pack and members (US5)

1. Open the Manage link from the email → balance, expiry, sessions. Add `kid@example.com`; add 5 more → the sixth is refused.
2. In a fresh browser confirm `kid@example.com`, book → balance +1; the session appears on the holder's Manage page. The member's booking email has a member link, not the Manage link; the member page shows only the member's own sessions and no people list.
3. "Get a new link" → old link shows not found; new link arrives at the buyer's address only.
4. Random `/packs/manage/<anything>` → always the same not-found; rapid repeats get 429.
5. "Book with this pack" → Booker opens with the pack selected and no code asked.

### 6. Holder administration (US6)

Add a holder manually → active at once, email sent. Adjust +1 with a note → total +1; adjust without a note or below sessions in use → refused. Close → that holder's next pack booking is refused; their upcoming bookings remain and can be cancelled.

### 7. Recurring and seats (US7)

1. With 2 sessions left on a weekly recurring covered event: the occurrence input stops at 2; replay the request with 4 occurrences → refused, balance unchanged.
2. Seated event: two holders each book a seat with their own pack → each purchase +1; one cancels their seat → only that purchase returns one.

### 8. Emails and jobs (US8)

1. Book down to exactly 1 left → "Pack running low" to the buyer.
2. Set a purchase's `expiresAt` to 6 days ahead, then:

   ```bash
   curl -H "authorization: $CRON_API_KEY" http://localhost:3000/api/cron/sessionPacks
   ```

   Expect one "Pack expiring"; a second call sends nothing. The same call lapses awaiting-payment purchases older than 24 h.
3. Guest and host copies of a pack booking email show the pack title only.

### 9. Switch off

Disable `session-packs` → `/packs`, sales, Manage pages are 404, the Booker shows no pack UI, a booking request carrying `sessionPack` is refused, existing bookings still open/cancel/reschedule. Re-enable → everything is back with balances intact.

## Invariant check (any time)

For every purchase, `sessionsUsed` equals the number of its `IN_USE` usages and never exceeds `sessionsTotal`. The integration suite asserts this after every scenario; by hand, compare Holders with the purchase's session list.
