# Quickstart: validating Session Packs end to end

**Feature**: `001-session-packs` | **Plan**: [plan.md](./plan.md)

This guide proves the feature works. It does not show how to build it. For field names and procedure names, see [data-model.md](./data-model.md) and [contracts/](./contracts/).

## Prerequisites

- **Local setup**: follow `agents/rules/reference-local-dev.md` (`yarn`, `.env` with `DATABASE_URL`, `NEXTAUTH_SECRET`, `CALENDSO_ENCRYPTION_KEY` and `CRON_API_KEY`).
- **Database**:
  ```bash
  yarn prisma generate
  yarn workspace @calcom/prisma db-migrate   # applies add_session_packs + seed_session_packs_feature
  yarn db-seed                               # test users: pro/pro, free/free
  ```
- **Feature flag**: turn on `session-packs` with `UPDATE "Feature" SET enabled = true WHERE slug = 'session-packs';`, or in **Settings → Admin → Features**.
- **Payment app**: sign in as `pro` and install **Mock Payment App** from `/apps/categories/payment`. It confirms every checkout instantly ([contracts/pack-checkout-service.md](./contracts/pack-checkout-service.md)).
- **Second host**: create a second user, `free`, with a public event type "Mat Pilates 55 min" for the multi-host scenario.
- **Run the app**: `yarn dev` (web on `http://localhost:3000`).

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write packages/features/session-packs apps/web/modules/session-packs packages/trpc/server/routers/viewer/sessionPacks
TZ=UTC yarn test packages/features/session-packs                         # unit: rules, tokens, selection, return rule
VITEST_MODE=integration TZ=UTC yarn test session-packs                    # integration: locking, reserve/attach/release, carry-over, sweeps
TZ=UTC yarn test packages/features/bookings/lib/handleNewBooking/test     # booking-flow tests incl. pack cases
PLAYWRIGHT_HEADLESS=1 yarn e2e session-packs.e2e.ts                       # end-to-end (ask before running full E2E suites)
```

The concurrency integration test must show 20 parallel reserves against a purchase with 1 session left producing exactly 1 success and `sessionsUsed == sessionsTotal` (SC-003).

## Manual scenarios

| # | Scenario (spec reference) | Steps | Expected |
|---|---|---|---|
| 1 | Create and publish (US1 #1, #5) | As `pro`, open `/packs`. Create "10-class pass": 10 sessions, price 100.00 USD, 180 days, Mock Payment App, covering two of `pro`'s event types. Publish | The pack is listed. `/pro/packs/10-class-pass` renders. `/pro` shows a **Packs** tab. As a user with no payment app, `/packs` shows "A payment app is required" and the nav item is hidden |
| 2 | Buy (US1 #2) | In a private window, open the sales page and buy as `Ana@Example.com ` (note the casing and trailing space) | You are redirected to `/pro/packs/10-class-pass/purchased?purchase=…`, which shows the confirmation. **Packs → Holders** lists `ana@example.com`, ACTIVE, 0/10 used, expiry about 180 days out. The Pack purchased email (check the local mail catcher or logs) contains a `/pack-manage/…` link |
| 3 | Tampered return (US1 #4) | With a non-mock provider in sandbox, start checkout, abandon it, then open the `purchased` URL by hand | Status stays "Waiting for payment confirmation". The purchase stays `PENDING_PAYMENT` with no sessions. After 24 h, or by running the lapse task manually, it becomes `LAPSED` |
| 4 | Book with pack (US2 #1–#3) | Open `/pro/<covered-event>`, pick a slot, enter `ana@example.com`, click "Have a session pack? Use it", and enter the emailed code | The panel lists "10-class pass — 10 left". It is pre-selected, the price is hidden and the button says **Book with pack**. After booking: no payment step, the success page shows "Paid with 10-class pass · 9 left", and the booking list shows the **Paid with pack** badge |
| 5 | Non-disclosure (US2 #7, SC-004) | Repeat step 4 with `ana@example.com` but skip verification. Then send `POST /api/book/event` with `sessionPack.purchaseUid` and no or forged `accessToken` | No pack information is shown. The API returns 400 `session_pack_cannot_be_used` and no booking is created |
| 6 | Concurrency (US2 #8) | Adjust a purchase down to 1 session left. Fire two bookings at once (two browser tabs, or the integration test) | Exactly one booking uses the pack. The other gets the pack error. Used ≤ total |
| 7 | Reschedule and cancel (US3 #1–#4) | Book (9 → 8 left), reschedule the booking, then cancel the new one | After the reschedule, still 8 left, and the holder history shows `SESSION_CARRIED_OVER`. After the cancel, 9 left and one `SESSION_RETURNED` |
| 8 | Request reschedule and reject (US3 #5, US2 #4) | As host, use **Request reschedule** on a pack booking. On an event that requires confirmation, book with the pack, then reject | The session is returned in both cases (balance restored, audited) |
| 9 | Other cancel paths (US3 #7) | Cancel a pack booking through a path without a direct hook (for example uninstall the event type's payment credential, which cancels unpaid bookings, or set `status = 'CANCELLED'` in SQL). Then call `curl -H "authorization: $CRON_API_KEY" -X POST localhost:3000/api/cron/session-packs` | The response reports `returned: 1`. A second call reports `returned: 0` (at most once) |
| 10 | Multi-host coverage (US4) | As `pro`, add `free`'s "Mat Pilates 55 min" in **Valid for** (search "free" or "Pilates") | It shows as "Awaiting approval". `free` gets an email and a nav badge. Booking it with the pack fails until `free` approves at `/packs/approvals`, then it succeeds. `free` sees the booking with "Paid with pack" but cannot open Holders (NOT_FOUND) |
| 11 | Members (US5) | On `/pack-manage/{code}`, add `kid@example.com`, then try to add 5 more. Book as `kid@example.com` after verification | The sixth member is refused (limit 5). The kid's booking reduces the shared balance. The kid's booking email shows "Paid with pack" without a Manage link |
| 12 | Holder management (US6) | In Holders: add a manual holder, adjust −2 with a note, try to reduce below used, close the purchase | The manual holder is ACTIVE and emailed. Reducing below used is refused. After closing, bookings with the pack are refused while existing bookings stay. Every action appears in the history with before and after counts |
| 13 | Recurring and seats (US7) | With 5 left, open a weekly recurring event | Occurrence input is capped at 5. Booking 5 leaves 0. On a seated event, one seat uses 1 session, and cancelling that seat returns 1 |
| 14 | Notifications (US8) | Use sessions until 1 is left. Create a manual holder on a 30-day pack and move `expiresAt` to 7 days from now in SQL, then run the tasker cron (`/api/tasks/cron`) | One Pack running low email. One Pack expiring email. Neither repeats |
| 15 | Flag off (FR-035) | Disable `session-packs` | `/packs`, sales and manage pages return 404, and the panel disappears. Rescheduling or cancelling an existing pack booking still moves or returns its session |

## Done when

- All automated checks pass.
- Scenarios 1–15 behave as expected.
- The SQL invariant check returns zero rows:
  ```sql
  SELECT p.id FROM "SessionPackPurchase" p
  LEFT JOIN "SessionPackRedemption" r ON r."purchaseId" = p.id AND r.status IN ('RESERVED','USED')
  GROUP BY p.id HAVING p."sessionsUsed" <> COUNT(r.id) OR p."sessionsUsed" > p."sessionsTotal";
  ```
