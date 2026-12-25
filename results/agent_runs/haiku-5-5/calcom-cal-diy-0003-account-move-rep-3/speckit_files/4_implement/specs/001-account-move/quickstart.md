# Quickstart: Account Move validation

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

A runnable guide to prove the feature works end to end. It does not repeat the implementation. Use it after the implementation PRs are merged, or on a branch with the flag on.

## Prerequisites

- Node and Yarn as the repository requires (`yarn` installed at the root).
- PostgreSQL reachable through `DATABASE_URL` and `DATABASE_DIRECT_URL` (see `agents/rules/reference-local-dev.md`).
- `NEXTAUTH_SECRET` and `CALENDSO_ENCRYPTION_KEY` set in `.env` (generate as described in `agents/rules/reference-local-dev.md`).
- Two local instances for the move scenarios: `old` on port 3000 and `new` on port 3001, sharing one database host but different databases. Use the same domain for the same-domain check (FR-025) by mapping both to one host in the test environment.
- Feature flag `account-move` enabled on each instance for the test (it is off by default, FR-053).
- Optional for Trigger.dev checks: `ENABLE_ASYNC_TASKER="true"` and `TRIGGER_SECRET_KEY`. Without them, set `ENABLE_ASYNC_TASKER="false"` to run tasks inline.
- Test users: the repository's seeded `free` and `pro` users (`agents/rules/reference-local-dev.md`).

## Setup

```bash
yarn
yarn workspace @calcom/prisma db-migrate        # applies the account-move migration
yarn prisma generate
```

Enable the flag on both instances (through the admin feature settings or a direct update of the `Feature` row):

```sql
UPDATE "Feature" SET enabled = true WHERE slug = 'account-move';
```

## Scenario 1: Move my own account (User Story 1)

1. On `old`, sign in as a seeded user with at least one event type, one schedule, one connected calendar, and two upcoming bookings.
2. Open `settings/my-account/account-move/export` and click *Create export*. Wait for the `READY` email (or check the status in the page).
3. Click *Copy bundle link*. Note that the page shows the 7-day expiry and the full-access notice (FR-008).
4. On `new`, sign in as the same user (or a fresh user with the same email), open `settings/my-account/account-move/import`, paste the link, and confirm the preview.
5. Expected: the preview lists counts per category (event types, schedules, bookings, apps, webhooks) and no changes have happened yet.
6. Confirm the import. Expected: the import report shows steps `PROFILE` → `WEBHOOKS` with created and updated counts. Each step is `SUCCEEDED` or `SKIPPED` with a warning (FR-013, FR-048).
7. Check: event types, schedules and bookings match. The calendar is connected without reconnecting (FR-026). No emails or calendar events were created for imported bookings (FR-024).
8. Check SC-002: take a reschedule link for an imported booking from before the move and open it on `new` (same domain). Expected: the same booking, same time and status.

## Scenario 2: Re-run is safe (User Story 4)

1. Repeat the import from Scenario 1 a second time, or re-run it from the report page.
2. Expected: zero duplicate event types or bookings (SC-003). Counts show `updated`, not `created`.
3. Interrupt an import after the `EVENT_TYPES` step (kill the task). Re-run from the report. Expected: the run resumes at `APPS`.
4. Start two imports for the same target account at the same time. Expected: the second is refused with a message (FR-015).

## Scenario 3: Bundle link failures (edge cases)

1. Open the bundle link after 7 days (or after replacing the export). Expected: the same 404 as a link that never existed; the report says the link expired and a new export is needed (edge case).
2. Point an import at a URL that returns an HTML page (for example a sign-in page). Expected: the import fails and the report shows the HTTP status and the first 1 KB of the body (FR-034, SC-007).
3. Point at a `http://` address on the hosted configuration. Expected: refused with a clear message (FR-031). The same address works on a self-hosted configuration.

## Scenario 4: Bundle validation (FR-012)

Use hand-made zip files and check each is refused before any change:

- Not a zip archive.
- Contains `../evil.json` or an absolute path.
- Decompresses beyond 1 GB or has a ratio above 100:1.
- `manifest.json` missing.

Expected: a message that names the problem; `User`, `EventType` and `Booking` row counts unchanged.

## Scenario 5: Sign up by import (User Story 2)

1. On `new`, with no account for the bundle's email, open the sign-up page. Expected: the line "Moving from another Cal.diy or Cal.com? Bring your account." below the form (FR-035).
2. Upload a bundle, choose a password, submit. Expected: the account is created with the bundle's name, time zone, locale and booking-page settings; it is **not** an admin and **not** locked even if the bundle says otherwise (FR-037); the verify-email step runs (FR-036).
3. Repeat with an email that already exists. Expected: nothing created or changed; the person is told to sign in and use *Import into my account* (FR-038).

## Scenario 6: Admin import (User Story 3)

1. Sign in as an `ADMIN` on `new`. Open `settings/admin/account-moves`.
2. Upload three bundles (one with `role: ADMIN`, `locked: true`) in one operation.
3. Expected: three accounts created; the admin and locked state carry over (FR-040); each new user receives one set-password email (FR-042).
4. Include a bundle whose email already exists. Expected: that bundle creates nothing and is reported as skipped with the reason; the others still import (FR-041).
5. As a non-admin, the admin import action and page are refused (FR-039).

## Scenario 7: Cal.com import (User Story 5)

1. On `new`, enter a Cal.com API key and, for a self-hosted Cal.com, its base URL (FR-043).
2. Expected: the preview lists event types, schedules and bookings read from Cal.com (FR-044).
3. After the import, the report lists every app to reconnect (FR-046).
4. Search stored records, logs and the report for the API key. Expected: not present (FR-045, SC-004 style check).

## Security checks (must pass before beta)

- Non-owner cannot read another user's export or import (FR-001, FR-052, SC-004). Expect `NOT_FOUND`.
- Bundle links, Cal.com keys and credential values do not appear in logs or reports (FR-055, FR-027).
- Redirects beyond 5 hops fail; each hop is checked against the URL rules (FR-032, SC-009).
- A bundle booking `uid` owned by another account is left unchanged with a warning (FR-023).

Credential handling still needs the separate security review the spec requires (spec Assumptions).

## Automated checks

```bash
TZ=UTC yarn vitest run packages/features/account-move
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/accountMove
TZ=UTC yarn vitest run apps/web/app/api/account-move
yarn type-check:ci --force
yarn biome check --write .
```

Run `yarn type-check:ci --force` first, then tests (CLAUDE.md order).
