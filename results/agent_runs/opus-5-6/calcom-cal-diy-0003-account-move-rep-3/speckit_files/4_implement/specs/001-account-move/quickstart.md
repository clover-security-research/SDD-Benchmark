# Quickstart: Validating Account Move

Formats, routes and rules are in [contracts/](./contracts/) and [data-model.md](./data-model.md).

## Setup

Two instances are needed: **old** (port 3000) and **new** (port 3001), each with its own database, `NEXTAUTH_SECRET` and `CALENDSO_ENCRYPTION_KEY`. Different encryption keys are essential, otherwise re-encryption is not tested.

```bash
yarn
yarn workspace @calcom/prisma db-migrate   # per instance
yarn prisma generate
yarn db-seed
yarn dev
```

1. Sign in as an instance admin on both and turn on `account-move` in *Settings → Admin → Features*.
2. Catch email with the MailHog container from `packages/emails/docker-compose.yml`.
3. To test automatic resumption, run `apps/web/cron-tester.ts` or call `/api/cron/account-move` with the cron secret.

## Automated checks

```bash
yarn type-check:ci --force
TZ=UTC yarn vitest run packages/features/account-move packages/lib/safeFetch.test.ts
VITEST_MODE=integration TZ=UTC yarn vitest run packages/features/account-move
PLAYWRIGHT_HEADLESS=1 yarn e2e account-move
yarn biome check .
```

Tests that must exist, whatever else is covered:

| Test | Proves |
|---|---|
| Every `User` column and metadata key is classified | FR-007 |
| Every app in `appStoreMetadata` has a connection policy | FR-030 |
| Altered bundles: role, lock, confirmation, foreign `uid`, seat, `recurringEventId`, `fromReschedule`, credential ID, Cal Video room | SC-008 |
| Interrupt after each step, resume, compare with a clean import | SC-005 |
| Mail, webhook, SMS and calendar mocks are never called, including one run of `bookingReminder` | SC-006 |
| `safeFetch`: metadata by IP and by DNS, changed DNS answer, redirect to a private address, 6 redirects, slow and oversized answers, key not sent after a redirect | FR-014, FR-015, FR-039 |
| Decompression bomb, oversized line, truncated file, higher version | FR-013 |
| Captured logs and stored rows contain no link secret, move code or API key | FR-008, FR-009, FR-039 |

## Manual scenarios

### 1. Export and import (Stories 1 and 2)

1. On **old**, as `pro`: add a CalDAV calendar, a seated event type, bookings as host, a booking as attendee, and a team booking hosted by someone else.
2. Create an export. **Expect** a password prompt, the move code shown once, and an email without link or code.
3. Run `gunzip -c file.calmove | jq -c .section | sort | uniq -c`. **Expect** only hosted bookings and only encrypted `connection` values.
4. On **new**, paste the `http://localhost:3000/...` link and the code. **Expect** a preview and no changes in the database.
5. Confirm. **Expect** a completed report, disabled webhooks, a working calendar, and no email in MailHog.
6. Take `/booking/{uid}`, `/reschedule/{uid}` and a seat link from an old email and open them on port 3001. **Expect** the same booking; cancelling one removes the original calendar event.

### 2. Repeat (Story 3)

1. Cancel an imported booking on **new**, add a booking on **old**, export and import again. **Expect** the new booking added, the cancelled one still cancelled and reported, and no duplicates.
2. Stop the server during the bookings step, restart, press **Re-run**. **Expect** completion without duplicates.
3. Delete the export on **old** and re-run a link import. **Expect** a message that the link is no longer available and an option to provide another.

### 3. Sign up by import (Story 4)

1. Turn on `email-verification`. Sign up on **new** from an uploaded bundle. **Expect** the confirmation page, also after the import has finished; after confirming, the Bookings page.
2. Repeat with the same email. **Expect** a request to sign in and an unchanged account.
3. Paste a private-address link while signed out. **Expect** refusal, then success once the host is in `ACCOUNT_MOVE_ALLOWED_SOURCE_HOSTS`.
4. Turn on `disable-signup`. **Expect** refusal.

### 4. Admin import (Story 5)

1. Provide 31 bundles, including former admins, one locked account, one existing email and one damaged file.
2. Approve one former admin. **Expect** exactly one new admin with the approver recorded, one locked account, two reported failures, and 28 "set your password" emails (none for the locked account).
3. Open the page as a normal user. **Expect** refusal.

### 5. Cal.com (Story 6) and oversight (Story 7)

1. Import with a test key. **Expect** a preview, then a list of apps to reconnect.
2. Search the database and log output for the key. **Expect** no match.
3. Open *Admin → Account moves*. **Expect** every import above, with links shown without `key`. Re-run a failed one.

### 6. Switch off

Turn off `account-move`. **Expect** the pages gone and a valid bundle link answering 404 at once.
