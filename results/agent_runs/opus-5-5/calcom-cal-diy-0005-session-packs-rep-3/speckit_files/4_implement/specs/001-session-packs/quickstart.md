# Quickstart: validating Session Packs

**Feature**: `001-session-packs` | **Plan**: [plan.md](./plan.md)

This guide shows how to prove the feature works end to end. Entity details are in [data-model.md](./data-model.md). Interfaces are in [contracts/](./contracts/).

## Prerequisites

- A local Cal.diy setup per `agents/rules/reference-local-dev.md` (`yarn`, `.env` with `DATABASE_URL`, `CALENDSO_ENCRYPTION_KEY`, `NEXTAUTH_SECRET`, `CRON_API_KEY`).
- Apply migrations and regenerate types:
  ```bash
  yarn workspace @calcom/prisma db-migrate
  yarn prisma generate
  ```
- Turn the flag on (it is seeded off):
  ```sql
  UPDATE "Feature" SET enabled = true WHERE slug = 'session-packs';
  ```
- Seed users `pro` (pack owner / coordinator) and `free` (second instructor). Install **mock-payment-app** for `pro` via `/apps`. Stripe or PayPal test credentials are optional, for provider smoke tests.
- `yarn dev`, then sign in as `pro`.

## Automated checks (run first)

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/session-packs
TZ=UTC yarn vitest run packages/features/bookings/lib/handleNewBooking/test/session-packs.test.ts
TZ=UTC yarn vitest run packages/features/bookings/lib/handleCancelBooking/test/session-packs.test.ts
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/sessionPacks packages/trpc/server/routers/publicViewer/sessionPacks
VITEST_MODE=integration TZ=UTC yarn vitest run packages/features/session-packs   # DB-backed concurrency + reconciliation
```

Expected: all pass. The integration suite runs `SessionPackReconciliationService.verify` after every scenario and fails on any drift (SC-003, SC-004).

## Manual scenarios

| # | Story | Steps | Expected outcome |
|---|---|---|---|
| 1 | US1 | `/packs` → New: "10-class pass", 10 sessions, 150.00 EUR, 365 days, mock-payment-app, one of `pro`'s event types | Saved. `/pro/packs/10-class-pass` shows title, price, sessions, validity and covered event types grouped by host. `/pro` shows a Packs tab |
| 2 | US1 | In a private window, buy on the sales page as `ana@example.com` and complete the mock checkout | Redirect lands on the success state. The purchase is ACTIVE, `sessionsTotal = 10`, `expiresAt = today + 365d`. The "Pack purchased" email (see the local email preview) has a working `/packs/m/<code>` link |
| 3 | US1 | Start a checkout and abandon it | The purchase stays PENDING_PAYMENT and does not appear in the Booker panel for that email |
| 4 | US1 | Configure the mock to confirm 100.00 instead of 150.00, then buy | Not activated. Holders shows a payment-mismatch entry |
| 5 | US1 | Set the limit to 1 per email, then buy again as `ANA@example.com` | Refused with the "already bought" message (case-insensitive) |
| 6 | US1 | Try to delete the pack | Refused, archive offered. Once archived, the sales page shows unavailable and the existing purchase still books |
| 7 | US2 | Open the covered event type, pick a slot, enter `ana@example.com`, click **Verify email to use a pack**, enter the code | The panel shows "10-class pass — 10 of 10 left, valid until …", pre-selected. Payment is hidden; the button reads **Book with pack** |
| 8 | US2 | Enter `ana@example.com` but a wrong code | Same generic invalid-code error as for an email with no packs. No panel |
| 9 | US2 | Book with the pack | No payment. Booking `paid = true`. Confirmation and email say "Paid with 10-class pass · 9 left". The booking-created webhook (use a local webhook.site URL) contains `sessionPackPurchaseUid` |
| 10 | US2 | Untick the pack | The normal price and payment step returns |
| 11 | US3 | Reschedule the booking twice, then cancel | Sessions used: 1 → 1 → 1 → 0. Audit: REDEEMED, CARRIED_OVER ×2, RETURNED |
| 12 | US3 | Book with the pack, then the host uses **Request reschedule** | The session is returned. The rebooking link does not get a free booking: it asks for a pack (verification) or payment |
| 13 | US3 | Event type requiring confirmation: book with the pack, then the host rejects | Used goes to 1 while pending, back to 0 after rejection |
| 14 | US4 | As `pro`, add `free`'s public event type to the pack | Coverage PENDING. A booking of `free`'s event type with the pack is refused with "This pack can't be used for this booking." |
| 15 | US4 | As `free`: `/packs` → Included in other packs → Approve. Book `free`'s event type with Ana's pack | Allowed. `free` sees "Paid with pack" in Bookings but cannot open Holders for the pack |
| 16 | US4 | `free` revokes | New pack bookings refused. The existing booking remains |
| 17 | US5 | On the manage page, add member `leo@example.com`. Leo verifies his own email and books | Uses Ana's pack. Ana's manage page lists the booking. Leo's panel shows the balance but no members |
| 18 | US5 | Add 5 members, then try a sixth | Refused |
| 19 | US5 | **Get a new link** | The old link 404s. A new link is emailed to Ana only |
| 20 | US6 | With 4 left, book a weekly recurring event | The Booker caps at 4. All 4 bookings use 1 session each. Submitting 5 via a crafted request creates nothing |
| 21 | US6 | Seated event: two verified holders each take a seat, then cancel one seat | Each pack goes to −1. Only the cancelled seat's pack is restored |
| 22 | US7 | Holders → adjust −2 with a note, then close | Audit shows actor, note, before and after. Afterwards the pack is refused in the Booker. Adjusting beyond the total or below zero is refused |
| 23 | Flag | Turn `session-packs` off | Packs nav, pages and public routes 404. A booking request with `sessionPackPurchaseUid` is refused |
| 24 | Cron | `curl -H "authorization: $CRON_API_KEY" localhost:3000/api/cron/sessionPackReminders` with a purchase expiring in 6 days | The expiring email is sent once. A second run sends nothing |

## Concurrency smoke test (SC-003)

With a purchase at 1 session left, submit two pack bookings for different slots at the same time, using the same token, for example with two parallel `curl` POSTs to `/api/book/event`. Expected: exactly one returns 200; the other returns 400 `session_pack_not_usable`. `sessionsUsed = sessionsTotal`, and reconciliation passes. This case is also covered by the integration test `redeem.concurrency.integration-test.ts`.

## Security checks (SC-005, SC-006)

- Call `viewer.public.sessionPacks.listForBooker` without a token, with an expired token, and with a token for a different email. Each must return UNAUTHORIZED, with no data.
- Call booking create with `sessionPackPurchaseUid` and no token, or with another email's token: refused.
- Hammer `verifyEmail` from one IP: 429 after the limit, with an identical body for emails with and without packs.
- `free` calls `viewer.sessionPacks.holders.list({ packId })` for `pro`'s pack: FORBIDDEN.
