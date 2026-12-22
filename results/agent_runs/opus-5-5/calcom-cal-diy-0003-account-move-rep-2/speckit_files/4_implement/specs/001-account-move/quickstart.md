# Quickstart & Validation Guide: Account Move

**Feature**: 001-account-move | **Plan**: [plan.md](./plan.md)

This guide shows the feature working end to end. The details live elsewhere:

- endpoints and procedures: [contracts/http-endpoints.md](./contracts/http-endpoints.md) and [contracts/trpc-procedures.md](./contracts/trpc-procedures.md);
- bundle contents: [contracts/bundle-format-v1.md](./contracts/bundle-format-v1.md);
- records and states: [data-model.md](./data-model.md).

## Prerequisites

- A local dev setup per `agents/rules/reference-local-dev.md` (`yarn`, `.env` from `.env.example`, PostgreSQL, `yarn workspace @calcom/prisma db-migrate`).
- `CALENDSO_ENCRYPTION_KEY` set, and `ACCOUNT_MOVE_MAX_BUNDLE_MB` optionally set (default 200).
- Two instances to test moves between instances. The simplest way is two checkouts or two databases on different ports. Instance A on `http://localhost:3000` (old) and instance B on `http://localhost:3001` (new) is enough. Self-hosted rules allow private and `http` addresses (research R7).
- Seeded users `free:free` and `pro:pro`. Give `pro` event types, schedules, a CalDAV or Google credential, a webhook, and bookings, including one where `pro` is only an attendee of `free`'s booking, plus a team event type.
- Trigger.dev is optional. Without `ENABLE_ASYNC_TASKER=true`, jobs run inline through the sync tasker.

## Setup

```bash
yarn prisma generate
yarn workspace @calcom/prisma db-migrate                # applies add_account_move_tables + seed_account_move_feature
# Enable the flag (off by default for beta):
#   Settings → Admin → Features → "account-move" → on      (or SQL: UPDATE "Feature" SET enabled = true WHERE slug = 'account-move';)
yarn dev
```

## Automated checks

```bash
yarn type-check:ci --force
TZ=UTC yarn vitest run packages/features/account-move
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/accountMove
TZ=UTC yarn vitest run apps/web/app/api/account-move apps/web/app/api/auth/signup/import
yarn biome check --write packages/features/account-move apps/web/modules/account-move
# E2E (ask before running the full suite):
PLAYWRIGHT_HEADLESS=1 yarn e2e apps/web/playwright/account-move.e2e.ts
```

The following must pass:

| Test area | Proves |
|---|---|
| `bundle/*.test.ts` | round trip writer→reader; unknown entries ignored; zip-bomb, oversize and too-many-entries refused; path traversal names refused; v2 manifest refused |
| `profileAllowlist.test.ts` | every `User` scalar is classified; hand-edited `role`/`locked`/`emailVerified`/`identityProvider`/`twoFactor*` have no effect (SC-006) |
| `ExportSourceRepository.test.ts` (integration DB) | attendee-only bookings, team event types and other users' bookings are never selected (SC-007) |
| `moveCode.test.ts` | wrong code → no decryption; code not derivable from the bundle or the link |
| `SafeFetcher.test.ts` | redirect to a private or metadata IP refused on hosted; metadata refused on self-hosted; >5 redirects refused; 60 s timeout; byte cap; 1 KB plain-text excerpt; token redacted |
| `BookingsStep.test.ts` | existing UID owned by target → updated; owned by another user → untouched + conflict; event type only via slug map; no email, webhook or calendar side effects |
| `AccountImportService.test.ts` | step order; re-run produces zero duplicates (SC-004); resumes after a failed step; one run per account |
| `secrets-never-logged.test.ts` | sentinel token, move code, API key and credential key never reach logger, report, preview or responses |

## Manual scenarios

### S1 – Export (US1)

1. On A, sign in as `pro` and open **Settings → My account → Move account**. Click **Create export**.
   - **Expect**: a one-time move code is shown, and the status reads "in progress".
2. Wait for the job.
   - **Expect**: an export-ready email arrives (check the mail catcher) containing no link token and no move code. The page shows **Download bundle** and **Copy bundle link**.
3. Download the bundle and unzip it.
   - **Expect**: exactly the seven documented JSON files. `apps.json` secrets are unreadable. There is no attendee-only booking, no team event type and no password, 2FA or role data.
4. Run `curl -i "<bundle link>"` twice.
   - **Expect**: `200` both times, with `Cache-Control: no-store`.
5. Change one character of the token, then try the bundle link after **Delete export**.
   - **Expect**: an identical `404` both times.
6. Create a new export.
   - **Expect**: the previous link now returns `404`.

### S2 – Import into my account (US2)

1. On B, sign in as a fresh user and open **Settings → My account → Import**. Paste A's bundle link.
   - **Expect**: a preview with create, update and skip counts.
2. Enter the move code and confirm.
   - **Expect**:
     - the report shows per-step counts;
     - event types, schedules and bookings match A;
     - the email is unchanged;
     - the CalDAV or Google calendar shows busy times without reconnecting;
     - the webhook exists and is **disabled**;
     - no emails or webhooks fired, and no calendar events were created.
3. Open a pre-move booking URL `/booking/<uid>` on B.
   - **Expect**: the same booking.
4. Click **Re-run**.
   - **Expect**: everything is "updated" and nothing is "created". The counts of event types, bookings, schedules and credentials are unchanged.
5. Negative checks:
   - Import a bundle that holds a booking UID belonging to another B user.
     - **Expect**: that booking is unchanged and listed as a conflict.
   - Hand-edit `profile.json` to add `"role":"ADMIN","emailVerified":"…"`.
     - **Expect**: neither attribute changes.
   - Import without a move code.
     - **Expect**: apps are listed as "reconnect needed" and everything else is imported.

### S3 – Sign up by import (US3)

1. On B (sign-up open), sign out and open `/signup`, then click **Moving from another Cal.diy or Cal.com? Bring your account.** Upload the bundle and pick a password.
   - **Expect**: an account is created and the import runs. Email verification follows the instance setting (not the bundle).
2. Repeat with the same bundle.
   - **Expect**: "account exists, sign in and use Import into my account". Nothing changes.
3. Set `disable-signup` on.
   - **Expect**: the option is hidden and `POST /api/auth/signup/import/intake` returns `403`.

### S4 – Admin import (US4)

1. On B as admin, open **Settings → Admin → Users → Import accounts**. Upload three bundles: a former admin, a locked account, and an existing email.
   - **Expect**: the preview flags all three. With **Grant admin** unticked, the first account is created as a regular user. The second is created locked. The third is skipped with a reason. Each created user gets a "Set your password" email.
2. Open **Settings → Admin → Account moves**.
   - **Expect**: all imports are listed with way in, source (token hidden), status and a **Re-run** button.
3. As a non-admin, call `viewer.accountMove.adminListImports`.
   - **Expect**: `UNAUTHORIZED`.

### S5 – Cal.com import (US5)

1. On B, open **Settings → My account → Import → From Cal.com**. Enter a valid Cal.com API key.
   - **Expect**: a preview built from Cal.com data. The report lists apps to reconnect.
2. Enter an invalid key.
   - **Expect**: the error shows HTTP `401` and a short excerpt.
3. Search the database, logs and report for the key: `psql … -c "select * from \"AccountMoveImport\"" | grep <key>`.
   - **Expect**: no match.

### S6 – Edge cases

- Point a bundle link at `http://169.254.169.254/` (or at a host that redirects there).
  - **Expect**: refused on every instance type.
- Point a bundle link at a page that returns an HTML login page with status 200, or a 403.
  - **Expect**: rejected with status and a ≤1 KB plain-text excerpt.
- Upload a bundle larger than `ACCOUNT_MOVE_MAX_BUNDLE_MB`, or a zip bomb.
  - **Expect**: refused before anything is applied.
- Turn the `account-move` flag off.
  - **Expect**: nav items are hidden, pages 404, tRPC returns `NOT_FOUND`, and bundle links 404.

## Expected performance (SC-001)

A bundle with 50 event types and 2,000 bookings should finish import in under 10 minutes using the sync tasker on a developer machine. Step timings appear in the `account-move` log lines (research R20).

### Measured during implementation (T149)

The implementation environment had no PostgreSQL instance, so the end-to-end run on the sync tasker could not be timed. Instead, the database-independent part was measured, and the database part was estimated from the number of round trips:

| Part | Input | Result |
|------|-------|--------|
| Write bundle (`writeBundleToBuffer`) | 50 event types, 2,000 bookings (each with 1 attendee and a 280-character description) | 47 ms, 48.8 KB ZIP |
| Read and validate bundle (`readBundle`, 4 MB chunks) | the same bundle | 87 ms, 0 invalid items |
| Bookings step (estimate) | 2,000 bookings in batches of `BOOKING_BATCH_SIZE` = 100 | 20 transactions, plus one owner lookup per batch |
| Event types step (estimate) | 50 event types | about 50 upserts plus translations and description images |

The work is dominated by database round trips: about 150 round trips at a few milliseconds each. The expected total is well under one minute, far inside the 10-minute SC-001 budget. When validating on a real instance, read the per-step `durationMs` from the `account-move` log lines (one per step, then `account-move.import.completed`) and replace the estimates above with the measured values.

## Verification status (T151)

The implementation environment had no PostgreSQL instance and could not run two Cal.diy instances, so the manual walkthrough of S1–S6 still has to be done by a person on two local instances. Until then, the scenarios are covered as follows:

| Scenario | Automated coverage |
|----------|--------------------|
| S1 Export | `AccountExportService.test.ts`, `createExport`/`getExport`/`deleteExport` handler tests, bundle route test, `account-move.e2e.ts` S1 |
| S2 Import into my account | `BundleIntakeService`, `ImportConfirmationService`, `AccountImportService` and the seven step tests, upload route tests, `account-move.e2e.ts` S2 |
| S3 Sign up by import | `SignupTargetResolver` test, `signup/import/__tests__/route.test.ts`, upload route `purpose = "signup"` cases, `account-move.e2e.ts` S3 |
| S4 Admin import | `AdminTargetResolver` test, admin handler tests, `ImportConfirmationService.waysIn.test.ts`, `account-move.e2e.ts` S4 |
| S5 Cal.com import | `CalcomApiClient`, `CalcomBundleConverter` and `CalcomImportService` tests, `calcom/route.test.ts` (including the API-key sentinel test) |
| S6 Edge cases | `BundleReader.test.ts` (zip bomb, too many entries, invalid items), `SafeFetcher.test.ts` (private addresses, redirects, timeouts), `secrets-never-logged.test.ts`, feature-flag-off tests, `AccountMoveCleanupService.test.ts` |

Unit-test line coverage of the new code (`vitest --coverage`, v8) is 84.5% across `packages/features/account-move`, `packages/trpc/server/routers/viewer/accountMove`, `apps/web/app/api/account-move` and `apps/web/app/api/auth/signup/import`. That figure excludes the DI wiring under `di/`, which only binds classes together; with it included, the total is 78%. The `Prisma*Repository` classes, except `PrismaMoveBundleStorage`, need a database. `PrismaExportSourceRepository.integration-test.ts` covers them with `yarn test:integration`. Playwright (`PLAYWRIGHT_HEADLESS=1 yarn e2e account-move.e2e.ts`) has to be run against a seeded database.
