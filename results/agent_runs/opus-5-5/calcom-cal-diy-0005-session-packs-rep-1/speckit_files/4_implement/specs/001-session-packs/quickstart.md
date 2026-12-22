# Quickstart: Validating Session Packs

**Feature**: `001-session-packs` | **Plan**: [plan.md](./plan.md)

This guide shows how to prove the feature works end to end. It references the contracts and the data model rather than repeating them:

- Data: [data-model.md](./data-model.md)
- Host API: [contracts/trpc-host.md](./contracts/trpc-host.md)
- Public API: [contracts/trpc-public.md](./contracts/trpc-public.md)
- Booking: [contracts/booking-api.md](./contracts/booking-api.md)
- Payments: [contracts/pack-checkout-service.md](./contracts/pack-checkout-service.md)
- Routes: [contracts/http-routes.md](./contracts/http-routes.md)
- Emails and webhooks: [contracts/emails-and-webhooks.md](./contracts/emails-and-webhooks.md)

## Prerequisites

- Local setup per `agents/rules/reference-local-dev.md`: `.env` with `DATABASE_URL`, `NEXTAUTH_SECRET`, `CALENDSO_ENCRYPTION_KEY`, `CRON_API_KEY`.
- Database migrated, which includes the Session Packs migrations:
  ```bash
  yarn prisma generate
  yarn workspace @calcom/prisma db-migrate
  ```
- Enable the flag: set `Feature.enabled = true` for slug `session-packs`, via **Settings → Admin → Features** or SQL:
  ```sql
  UPDATE "Feature" SET enabled = true WHERE slug = 'session-packs';
  ```
- Two seeded users, for example `pro` (pack owner) and `free` (second instructor). Install **mock-payment-app** for `pro` from the App Store. For a real provider test, install Stripe (test mode, connected account) or PayPal or HitPay sandbox.
- Mail capture: `INTEGRATION_TEST_MODE` for automated tests, or a local SMTP catcher (for example MailHog) for manual runs.
- Run the app: `yarn dev`. Run the crons manually with:
  ```bash
  curl -H "authorization: $CRON_API_KEY" http://localhost:3000/api/cron/session-packs-reconcile
  curl -H "authorization: $CRON_API_KEY" http://localhost:3000/api/cron/session-packs-daily
  ```

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .

# Unit tests (services, adapters, email recipient filtering, token)
TZ=UTC yarn vitest run packages/features/session-packs packages/app-store/_utils/payments packages/emails/lib

# Integration tests (real Postgres: concurrency, idempotency, booking flows)
TZ=UTC VITEST_MODE=integration yarn vitest run packages/features/session-packs

# E2E (mock payment app) — ask before running full E2E suites
PLAYWRIGHT_HEADLESS=1 yarn e2e apps/web/playwright/session-packs.e2e.ts
```

**Expected**: everything is green, and new code under `packages/features/session-packs` has at least 80% coverage.

## Manual validation scenarios

### S1 — Create and sell a pack (US1, FR-001–FR-013)

1. As `pro`, open `/packs`, then **New pack**:
   - title "10-class pass", slug `ten`
   - 10 sessions, price 15000 (USD), validity 180 days
   - payment app **mock-payment-app**
   - **Valid for**: one of `pro`'s event types

   Save.
2. Open `/{pro}/packs/ten` in a private window and enter name and email `Ana@Example.com ` (with mixed case and a trailing space). Pay on the mock page.
3. **Expected**:
   - The result page shows "Payment received".
   - The purchase is `ACTIVE` with `sessionsTotal = 10`, `buyerEmail = ana@example.com`, and `expiresAt ≈ activatedAt + 180d`.
   - One "Pack purchased" email reaches the buyer only, with a **Manage pack** link.
   - `/packs?tab=holders` lists Ana.
4. Reload the return URL `/api/session-packs/checkout/return?purchase=<uid>` twice. **Expected**: still one email and one `ACTIVATED` audit entry (US1-5).
5. Set the pack's limit to 1 purchase per email and start a second checkout with Ana's email. **Expected**: `session_pack_purchase_limit_reached` (US1-6).
6. Try deleting the pack. **Expected**: the delete option is not shown. Archive it and confirm the sales page returns 404 and the profile tab hides it. Ana's purchase still works (US1-7, US1-8).
7. As a user with no payment app, open `/packs`. **Expected**: an empty state pointing to installing a payment app (US1-2).

### S2 — Book with a pack (US2, FR-019–FR-027)

1. As `pro`, use **Holders → Add holder** for `ben@example.com`. **Expected**: active immediately, and Ben receives "Pack purchased".
2. Open a covered **paid** event type of `pro` and enter `ben@example.com`. **Expected**:
   - Only the generic "Have a session pack? Verify your email" prompt shows.
   - There is no pack data before verification (US2-8).
3. Verify with the emailed code. **Expected**:
   - **Your sessions** shows "10-class pass — 10 of 10 left", pre-selected.
   - The price is hidden and the button reads **Book with pack** (US2-1, FR-022).
4. Book. **Expected**:
   - The booking is `ACCEPTED`, `paid = true`, with no `Payment` row.
   - The redemption is `USED` and the balance is 9.
   - The success screen and Ben's email show "Paid with 10-class pass · 9 left" plus the Manage pack link (US2-4, US8-1).
   - The organizer email shows only "Paid with pack · 10-class pass" (US8-2).
5. Book again in the same browser session. **Expected**: no new code is requested (FR-020).
6. Untick the pack and book. **Expected**: the normal payment flow, and the balance is unchanged (US2-3).
7. **Concurrency** (US2-6, SC-003): adjust Ben's purchase down to 1 session left, then submit two bookings simultaneously:
   ```bash
   # two parallel POSTs to /api/book/event with the same sessionPackPurchaseUid + packAccessToken
   ```
   **Expected**: exactly one succeeds, and the other returns 400 `session_pack_cannot_be_used`. `sessionsUsed = sessionsTotal`. Covered by the integration test `reserve.concurrency.integration-test.ts`.
8. Event type with **requires confirmation**: book with the pack. **Expected**: `PENDING` with a `USED` redemption. Reject as host. **Expected**: the session is returned (US2-5).
9. Send a request with a token for a different email, or a closed or expired purchase, or an uncovered event type. **Expected**: the identical refusal message each time, and the balance is unchanged (US2-7).

### S3 — Reschedule and cancel (US3, FR-028–FR-032)

1. Reschedule a pack booking from its booking page. **Expected**:
   - The balance is unchanged.
   - The old redemption is `CARRIED_OVER`, and the new one is `USED` with `carriedOverFromId`.
   - Audit entry `CARRIED_OVER`.
2. Cancel the rescheduled booking. **Expected**: exactly +1 session in total (US3-4).
3. Call the cancel endpoint twice. **Expected**: the balance changes once (US3-6).
4. As host, run **Request reschedule** on another pack booking. **Expected**: the session is returned (US3-3).
5. Close the purchase, then reschedule an existing pack booking. **Expected**: it succeeds and the booking stays covered. Cancel it: the session is recorded `RETURNED`, but the purchase can't be used (US3-5).
6. **Seats**: on a seated event, Ben books one seat and a member books another. Cancel one seat. **Expected**: only that seat's session is returned (FR-032).
7. **Safety net**: cancel a pack booking through a path without an explicit hook. In a test you can simulate this by setting `status = CANCELLED` in SQL. Run the reconcile cron. **Expected**: the redemption is `RETURNED` once, and a second run changes nothing.

### S4 — Practice-wide pack (US4, FR-005–FR-009, FR-035)

1. As `pro`, edit the pack. In **Valid for**, search for `free`'s name and add their public event type. **Expected**: listed as "awaiting approval", and `free` gets a coverage request email.
2. Book `free`'s event type with the pack. **Expected**: the pack is not offered (`coversEventType = false`).
3. As `free`, open `/packs?tab=requests` and approve. Book again. **Expected**: works for existing purchases (US4-3, US4-4).
4. As `free`, the bookings list shows "Paid with pack · 10-class pass". Calling `viewer.sessionPacks.holders.list` or `holders.get` for `pro`'s purchase returns `NOT_FOUND` (US4-5, US6-4).
5. As `free`, withdraw approval. **Expected**: new pack bookings are refused, and existing bookings are unaffected.

### S5 — Members and Manage pack (US5, FR-014–FR-018)

1. Open Ben's Manage pack link and add member `cleo@example.com`. **Expected**: Cleo receives no email.
2. Book as Cleo after verifying her email. **Expected**: the booking uses the pack. Cleo's email shows the title and sessions left but no Manage link (US5-4).
3. Add 5 more members. **Expected**: the sixth is refused. Adding the buyer's own email or a duplicate is refused.
4. Use **Book with this pack**. **Expected**: the Booker pre-selects the pack for Ben with no code (US5-6).
5. Rotate the link. **Expected**: the old link shows "link no longer valid", and a new link is emailed to Ben only (US5-5).

### S6 — Holders and adjustments (US6, FR-033–FR-034)

1. With 3 sessions in use out of 10, try a delta of −8. **Expected**: refused (US6-2). Try +2 with a note. **Expected**: the total is 12, and an `ADJUSTED` audit entry has the before and after values and the note.
2. Close the purchase. **Expected**: new bookings are refused, and upcoming bookings remain (US6-3).

### S7 — Recurring (US7, FR-030)

1. With 4 sessions left, open a recurring covered event type. **Expected**: the occurrence input max is 4.
2. Book 4 occurrences. **Expected**: 4 `USED` redemptions. Cancel one: +1.
3. Send 5 occurrences directly to the API. **Expected**: 400 for the whole series, no bookings created, and the balance is unchanged (US7-2).

### S8 — Emails, jobs and flag (US8, FR-038, FR-039)

1. Book down to 1 left. **Expected**: one "Pack running low". Adjust +1 then book again. **Expected**: a second email (A-16).
2. Set `expiresAt = now() + 6.5 days` and run the daily cron twice. **Expected**: one "Pack expiring".
3. Create a checkout and don't pay. Set `createdAt = now() - 25h` and run the daily cron. **Expected**: `DISCARDED`, no longer counted for the per-email limit.
4. Turn the flag off. **Expected**:
   - **Packs** nav and the sales pages are hidden, and new pack bookings are refused.
   - Cancelling an existing pack booking still returns the session, and rescheduling keeps it (A-20).
   - Manage pack is read-only.
5. Inspect a `BOOKING_CREATED` webhook delivery for a pack booking. **Expected**: `payload.sessionPack.purchaseId` is present, with no manage link or balance (FR-041).

## Done when

- [ ] S1 to S8 behave as expected.
- [x] Automated suites pass.
- [x] The balance invariant `sessionsUsed = count(RESERVED + USED)` holds after every integration test, including the concurrency scenarios.
