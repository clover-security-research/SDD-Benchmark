# Quickstart: Validating Account Move

Use this guide to prove that the feature works end to end. Rules and formats are in [contracts/](./contracts/) and [data-model.md](./data-model.md).

## Prerequisites

- Node and Yarn as in the repository, Docker for PostgreSQL and a mail catcher
- Two instances with **different** databases, `NEXTAUTH_SECRET` and `CALENDSO_ENCRYPTION_KEY`

| | Old (A) | New (B) |
|---|---|---|
| Address | `http://localhost:3000` | `http://localhost:3001` |
| Database | `calendso_a` | `calendso_b` |

Test downloads between A and B **without** `NEXT_PUBLIC_IS_E2E=1`, because that setting allows localhost in the address check and hides errors.

## Setup

```bash
yarn
yarn prisma generate
yarn workspace @calcom/prisma db-migrate   # once per database
yarn db-seed                               # A only
yarn dev                                   # once per instance, each with its own .env
```

Turn on `account-move` under *Settings → Admin → Feature flags* on both. Set `CRON_SECRET` on both, and run the background work by hand when needed:

```bash
curl -H "Authorization: Bearer $CRON_SECRET" http://localhost:3001/api/cron/account-move
```

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check .
TZ=UTC yarn vitest run packages/features/account-move packages/lib/outbound
VITEST_MODE=integration yarn test packages/features/account-move
PLAYWRIGHT_HEADLESS=1 yarn e2e account-move
```

Also add an unclassified field to `User` in a scratch copy of the schema and regenerate. The type check must fail (FR-005).

## Scenarios

### 1. Export (Story 1)

1. On A, use a user with event types, schedules, CalDAV, a webhook, hosted bookings, a seated booking, and one booking they only attend.
2. Create an export under *Settings → My account → Move account*.

**Expected**: an email without a link to the bundle. The page shows size, expiry, warning and download count. The ZIP has the seven entries and none of the attended bookings. Searching it for the password hash, `twoFactorSecret`, `backupCodes`, API keys and app client secrets finds nothing.

3. Open the link signed out, twice. Then create a new export and open the old link.

**Expected**: both downloads work and the count rises. The old link gives 404, with the same body and headers as a random token.

### 2. Import into my account (Story 2)

1. On B, sign up, paste the link, review and confirm.

**Expected**: no changes before confirming. The report shows counts for each step. The mail catcher receives nothing for attendees, and no calendar event is created.

2. On B, open `/booking/{uid}`, `/reschedule/{uid}` and `/booking/{uid}?cancel=true` for an imported booking, and a seat link.
3. Import again, unchanged. Then cancel one booking on B and import once more.

**Expected**: the links open the same bookings. No duplicates. The cancelled booking stays cancelled and is listed as kept.

4. Stop B's process during the bookings step, restart it, and call the cron route.

**Expected**: the import continues and completes without duplicates.

### 3. Connected apps (Story 3)

**Expected**: CalDAV reads "Working", and its key in B's database can be decrypted only with B's key. Rescheduling an imported booking moves the existing calendar event. After changing Google's `client_id` on B, Google reads "Needs reconnecting" and the affected event types are listed.

### 4. Sign up by import (Story 4)

| Case | Expected |
|---|---|
| Upload, bundle claims a confirmed email and an admin role | Regular user, unconfirmed, confirmation email sent |
| Link from A, not trusted, private address | Refused with `ADDRESS_NOT_ALLOWED` |
| Link from A, trusted, email confirmed on A | Confirmed, no email |
| Link to another path on trusted A | Not treated as confirmed |
| Email already in use | Nothing changed, asked to sign in |
| Sign-up disabled, request sent with `curl` | 403 |

### 5. Admin import (Story 5)

Submit a regular user, an instance admin, a locked user, an existing email and a damaged file.

**Expected**: the admin is listed by name with approval off. Without approval the account is a regular user. The locked account is locked. The last two are skipped with reasons. Each new person gets one password email.

### 6. Import from Cal.com (Story 6)

Use a local stand-in for the v2 API with 250 bookings, one `429` and one redirect to another origin.

**Expected**: all pages are read. The redirect fails without sending the key. Searching a database dump and the logs for the key finds nothing.

### 7. Overview and re-run (Story 7)

**Expected**: an admin sees all imports and no link secrets. An unrelated user gets `NOT_FOUND`. Re-running a user's import as admin leaves the role unchanged.

## Altered bundles

Each must leave other accounts untouched ([import-rules.md](./contracts/import-rules.md)).

| Change | Expected |
|---|---|
| Booking uid of another host | Skipped, neutral message |
| Seat uid equal to another host's booking uid | Skipped. The other host's link still opens their booking |
| `recurringEventId` of another host, then "cancel all remaining" | Only the importer's bookings are cancelled |
| Daily room of another host | Reference dropped |
| Another person's `stripe_user_id` | Stripe not connected |
| CalDAV address `http://169.254.169.254/` | Not contacted, needs reconnecting |
| Small ZIP that expands to 10 GB, an eighth entry, or `../x` | Rejected before any change |
| `javascript:` in a redirect address | Rejected or removed |
| SVG or HTML as avatar | Import continues without it |

## Address rules

Test `safeOutboundFetch` with a public name that resolves to `169.254.169.254`, a name that changes its address between lookups, a redirect to a metadata address, `http://2852039166/`, `[::ffff:169.254.169.254]`, a sixth redirect, a response that never ends, and a body beyond the limit. All must fail with the right code. `http://10.x` must work for a signed-in user on a self-hosted instance.

## Clean-up

Set the stored dates back and call the cron route. Exports past 7 days, retained copies past 30 days and visitor bundles past 30 minutes must be gone, including their chunks. Delete a user and check that no rows remain in the `AccountExport`, `AccountImport`, `AccountMoveBlob` and `AccountMoveOrigin` tables for them.
