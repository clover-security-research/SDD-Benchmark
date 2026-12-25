# Quickstart: Validate Account Move

Checks that the feature works end to end. Formats and rules are in [contracts/](./contracts/), tables in [data-model.md](./data-model.md).

## Setup

Two instances, **old** and **new**, each with its own database and a **different** `CALENDSO_ENCRYPTION_KEY`.

```bash
yarn
cp .env.example .env          # set DATABASE_URL, NEXTAUTH_SECRET, CALENDSO_ENCRYPTION_KEY, CRON_SECRET
yarn workspace @calcom/prisma db-migrate
yarn prisma generate
yarn dev
```

1. On both, turn on `account-move` under *Settings → Admin → Flags*.
2. Call the cron route every minute:
   `curl -H "Authorization: Bearer $CRON_SECRET" http://localhost:3000/api/cron/account-move`
3. On **old**, prepare a user with a password, a photo, two schedules, five event types and bookings that are past, upcoming, cancelled, pending (more than 48 hours old), seated, recurring and paid. Make them a team admin whose Bookings list shows a colleague's booking.

| Variable | Default | Purpose |
|----------|---------|---------|
| `ACCOUNT_MOVE_MAX_BUNDLE_MB` | `200` | Bundle size limit |
| `ACCOUNT_MOVE_MAX_BATCH_ROWS` | `50` | Most accounts in one admin batch |
| `ACCOUNT_MOVE_SIGNUP_ALLOWED_HOSTS` | empty | Extra old-instance hosts that sign-up may reach |

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check .
TZ=UTC yarn vitest run packages/features/account-move packages/lib/safeOutboundFetch.test.ts
VITEST_MODE=integration TZ=UTC yarn vitest run packages/features/account-move
PLAYWRIGHT_HEADLESS=1 yarn e2e account-move.e2e.ts
```

The integration tests need a migrated database. The end-to-end tests need a production build made with `NEXT_PUBLIC_IS_E2E=1`.

## Scenarios

### 1. Export (US1)
Create an export and note the move code.
- A wrong password is refused; the email has no link, code or attachment.
- `unzip -l` shows only the entries of the format. The colleague's booking is absent. `apps.json` has no readable secret.
- The link works twice in a private window. After **Delete** it returns the same 404 as a made-up link.
- An impersonating admin is refused.

### 2. Import into an account (US2)
On **new**, sign in as a user with one matching slug and import the bundle.
- The preview marks the slug "will be updated", and the database is unchanged until confirmation.
- Afterwards, booking, reschedule, cancel and seat links with the host changed to **new** open the right booking. For event types with seats, a reschedule link without a seat ID asks for the host's sign-in, as before the move.
- The mail catcher holds nothing for attendees. After `POST /api/cron/bookingReminder` there is still no reminder for the old pending booking.
- Webhooks are off and have no secret.

### 3. Altered bundles (US2, SC-007)
Edit one value at a time and import as a regular user.

| Change | Expected |
|--------|----------|
| `role: ADMIN`, a confirmed-email field, `identityProviderId` | Ignored and reported |
| A booking `uid` or a seat ID equal to another user's booking `uid` | Skipped; that booking and its links unchanged |
| `seriesRef` equal to another user's series ID, then cancel the series | Only the importer's bookings are cancelled |
| A reference of type `daily_video` or `zoom_video` with another user's room name | `/video/{uid}` never opens that room |
| Another Stripe account ID | "Reconnect needed", no credential created |
| An extra file, `../x`, a highly compressed 10 GB entry | Rejected before the preview |

### 4. Apps (US3)
With the same OAuth clients on both and the keys of each app entered on **new**, import with the code: Google, CalDAV, Zoom and Stripe work, and a new booking lands in the destination calendar. Repeat with a different client, then with a wrong code: those apps say "Reconnect needed" and everything else is imported.

### 5. Interrupt and repeat (US4)
Stop the server during the bookings step, start it again and call the cron route. Then cancel an imported booking, make a newer export on **old** and import it.
- Counts match an uninterrupted import, with no duplicates.
- The cancelled booking stays cancelled, and the report says so.
- Confirming from two tabs starts one import.

### 6. Sign-up (US5)
- With `email-verification` on, the account is created unconfirmed, the email is sent and the import finishes.
- An email in use gives "sign in and import", with nothing created.
- With sign-up closed, all four sign-up routes return 403.
- A link to `http://127.0.0.1` or a private host is refused with the merged message, until its host is listed.

### 7. Admin import (US6)
Import 31 bundles, including a former admin, a locked account, a damaged file and an email in use.
- One confirmation starts all. Only the damaged one fails, and the email in use is skipped.
- The former admin is a regular user unless selected. A re-run does not grant the role.
- The locked user gets the "Set your password" email only after being unlocked.
- Removing the admin's role before the worker runs stops the remaining rows.

### 8. Cal.com (US7)
Import with a key from a test account, then dump the database and search it and the logs for the key: no result. A re-run asks for the key again.

### 9. Oversight and clean-up (US8)
- A link to a sign-in page gives a clear category without page text.
- Another user opening the report gets "not found". An admin sees only the source host.
- With the flag off, pages, procedures and links return 404. Expired files are still deleted by the cron route.
- Deleting the imported user removes their import rows, files and chunks.

### 10. Size and time (SC-001, SC-002)
With 50 event types and 2,000 bookings, the export is ready within 1 minute and the move takes under 10 minutes. Memory stays flat with a 200 MB bundle.

`performance.integration-test.ts` measures both. It uses a bundle of 60 MB; set `ACCOUNT_MOVE_TEST_BUNDLE_MB=195` for one close to the limit.
