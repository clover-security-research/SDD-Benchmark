# Quickstart: validating Session Packs

A run guide for proving the feature works end to end. Data shapes are in [data-model.md](./data-model.md); interfaces in [contracts/](./contracts/). Implementation steps belong in `tasks.md`.

## Prerequisites

- Local setup per `agents/rules/reference-local-dev.md` (`yarn`, `.env`, PostgreSQL).
- Migrations applied and types generated:

  ```bash
  yarn workspace @calcom/prisma db-migrate
  yarn prisma generate
  ```

- Seeded users (`pro:pro`, `free:free`). `pro` is the pack owner; `free` plays the second practitioner.
- The **Mock Payment App** installed for `pro` (Apps → Payment). It is the pack-capable provider used for local runs and E2E.
- Emails visible locally (MailHog as in `packages/emails/docker-compose.yml`, or `E2E_TEST_MAILHOG_ENABLED`).
- Feature switch on: sign in as an instance admin → Settings → Admin → Features → enable `session-packs` (or `UPDATE "Feature" SET enabled = true WHERE slug = 'session-packs'`).
- For the reconciler and reminders, call the cron by hand:

  ```bash
  curl "http://localhost:3000/api/cron/session-packs?apiKey=$CRON_API_KEY"
  ```

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .

# unit
TZ=UTC yarn vitest run packages/features/session-packs
TZ=UTC yarn vitest run packages/features/bookings/lib/handleNewBooking packages/features/bookings/lib/handleCancelBooking

# integration (real PostgreSQL): concurrency and accounting invariants
VITEST_MODE=integration TZ=UTC yarn vitest run packages/features/session-packs

# end to end
PLAYWRIGHT_HEADLESS=1 yarn e2e apps/web/playwright/session-packs.e2e.ts
```

Expected: all green. The integration suite is the evidence for SC-003, SC-004 and SC-006 and must include the cases marked ⚙ below.

## Scenarios

Each scenario lists what to do and what must be true afterwards. "Balance" means sessions left as shown on the manage page **and** `sessionsTotal − sessionsUsed` in the database **and** the count of `HELD`/`IN_USE` redemptions — all three must agree.

### 1. Create, sell, activate (US1)

1. As `pro`: **Packs → New**. "10-class pass", 10 sessions, a price, 90 days, Mock Payment App, valid for one of `pro`'s event types. Save.
2. Signed out, open `/pro/packs/10-class-pass` and `/pro?tab=packs`.
3. Enter name + email, start checkout. Do **not** pay; open the return URL directly.
4. Complete the mock payment (provider confirmation), twice.

Expect: after 3, purchase is `AWAITING_PAYMENT`, the confirmation page keeps waiting, and the Booker shows no pack for that email. After 4, exactly one activation: `ACTIVE`, `expiresAt = activatedAt + 90 d`, one **Pack purchased** email with a manage link, one `PURCHASE_ACTIVATED` audit entry. `pro` sees the holder under **Holders**.

Also: a user with no pack-capable payment app sees no create form; deleting the pack is refused and archive is offered; after archiving, the sales page is 404, the profile tab no longer lists it, the purchase still books. ⚙ Activation with a provider amount or currency different from the snapshot leaves the purchase inactive and records `PAYMENT_MISMATCH`.

### 2. Book with a pack; strangers learn nothing (US2)

1. Fresh browser profile, open the covered event type, pick a slot, enter the buyer email. Confirm the email with the code.
2. Book. Reload, book again with the same email.
3. In another fresh profile, enter the buyer email and do not confirm. Compare network responses with those for a random email that holds nothing.
4. Still unconfirmed, POST the booking with `packPurchaseUid` set to the real uid.

Expect: 1 → **Your sessions** panel with "10 of 10 left", earliest-expiring pack ticked, no price, button **Book with pack**. 2 → no code asked the second time; confirmation and email say "Paid with 10-class pass · 8 left"; `pro`'s Bookings list shows "Paid with pack"; no `Payment` rows. 3 → responses identical in body and status. 4 → `400 pack_cannot_be_used`, no booking row.

⚙ With one session left, 20 parallel bookings on different slots → exactly one succeeds, 19 are refused, `sessionsUsed = sessionsTotal`, no orphan bookings.
⚙ Each refusal cause in the [decision table](./contracts/booking-request.md#decision-table) returns the same error and creates nothing.
Requires-confirmation event type: the booking is `PENDING`, the session is held; decline → balance back up by one.

### 3. Reschedule and cancel (US3)

Book, reschedule (as client, then as host), cancel. Then: book → host **Request reschedule** → client rebooks with the pack.

Expect: reschedules leave the balance unchanged and the redemption shows `carriedOver`; cancel returns exactly one; after Request reschedule the balance is back up and the client's new booking takes one session again (it is not free). Reschedule still works after closing the purchase or moving `expiresAt` into the past.

⚙ Cancel + cancel, cancel + reject, reschedule + cancel racing on the same booking → one return in total.
⚙ Reschedule onto an event type the pack does not cover → session returned, new booking unpaid and asks for payment.
Cancelling after the start time leaves the session used.

### 4. Practice-wide pack (US4)

As `pro`, add one of `free`'s public event types in **Valid for**. As `free`, open **Packs → Requests**.

Expect: before approval the event type is "awaiting approval", absent from the sales page, and booking it with the pack is refused. `free` got a request email. After approval an existing holder books `free` at no charge; `free` sees "Paid with pack" on their booking and gets `NOT_FOUND` from every holders procedure for that pack. After withdrawal new pack bookings are refused and the existing booking is untouched. Hidden event types never appear in search.

### 5. Manage and share (US5)

Open the manage link. Add a member. In a fresh profile book as the member with the member's email (confirm it). Try a sixth member. Remove the member and try to book again. Use "send me my link" with the buyer email and with an unknown email.

Expect: member booking reduces the shared balance and appears in the buyer's session list; member's emails show the balance but no manage link; sixth member refused; removed member refused, their past booking intact; both re-send requests answer identically and only the buyer receives mail. The manage page responds with `noindex` and `no-referrer`.

### 6. Host administration (US6)

Add a holder manually; adjust −N below sessions in use; adjust with and without a note; replace the manage link; close the purchase.

Expect: manual holder is `ACTIVE` at once and gets the email; invalid adjustments refused; old manage link 404 and new one mailed to the buyer; closed purchase refuses new bookings while upcoming ones remain listed; every action has an audit entry with before/after.

### 7. Recurring and seats (US7)

With 4 left, book a weekly series; then send a series of 5 by API. On a seated event, two holders each book a seat; one cancels; the host cancels the event.

Expect: Booker caps at 4; the 5-occurrence request is refused with nothing booked and balance unchanged; ⚙ no `HELD` rows remain afterwards. Seats: each pack −1; seat cancel returns to that pack only; host cancel returns the other.

### 8. Reminders (US8)

Use sessions until one is left; cancel and rebook to hit "one left" again. Set a purchase's `expiresAt` to six days ahead and run the cron twice.

Expect: one **Pack running low** email in total; one **Pack expiring** email in total; none for closed, empty or no-expiry purchases.

### 9. Switch off

Disable `session-packs`. Cancel an existing pack booking. Run the cron. Re-enable.

Expect: no Packs navigation, pack pages 404, a booking with `packPurchaseUid` refused; after re-enabling, the cancelled booking's session is back on the pack.

### 10. Safety net

Set a pack booking to `CANCELLED` directly in the database (simulating a route with no explicit hook), then open the manage page.

Expect: the balance shown already includes the returned session, with a `SESSION_RETURNED` audit entry by the system actor.
