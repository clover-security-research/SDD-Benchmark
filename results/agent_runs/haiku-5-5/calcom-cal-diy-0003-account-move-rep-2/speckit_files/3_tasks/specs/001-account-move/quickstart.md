# Quickstart: Account Move validation

**Feature**: `001-account-move` | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

This guide proves the feature works end to end. It points at the contracts and does not repeat them.

## Prerequisites

- Repo set up as in `agents/rules/reference-local-dev.md` (`yarn`, `.env` with `DATABASE_URL`, `CALENDSO_ENCRYPTION_KEY`, `NEXTAUTH_SECRET`).
- Two local instances, or one instance and a second port, to act as source and target. Example: source on `http://localhost:3000`, target on `http://localhost:3100`. Both need their own database.
- `ACCOUNT_MOVE_STORAGE_DIR` set to a writable directory on each instance.
- `ENABLE_ASYNC_TASKER=false` for local runs, so export and import run in-process (D6).
- Feature flag `account-move` enabled on both instances (D21), through the admin flags page or SQL.
- Test users: a source user with event types, a schedule, a connected calendar app, bookings and a webhook. The seeded `pro` user is enough for event types and bookings.

## Setup commands

```bash
yarn
yarn workspace @calcom/prisma db-migrate        # applies the account-move migration
yarn prisma generate
cd packages/trpc && yarn build                  # per ci-git-workflow.md after tRPC changes
```

## Scenario 1: Export (User Story 1)

1. Sign in on the source as `pro`. Open the account-move export page.
2. Click "Create export". Expect status `PENDING`.
3. Wait for the build (or run the build task directly in tests). Expect status `READY`, an email to the user, and the buttons "Download bundle" and "Copy bundle link".
4. Open the bundle link in a private window with no session. Expect the file to download (contract: [bundle-link.md](./contracts/bundle-link.md)).
5. Open the file with `gunzip -c file.calmove | head -1`. Expect the manifest line from [bundle-format.md](./contracts/bundle-format.md), with `formatVersion: 1`.
6. Check that the file contains no password, no 2FA field and no other user's data (FR-002, FR-003, SC-006).
7. Create a second export. Expect the first link to return `404` (FR-007).
8. Request the first link with a wrong `t` value. Expect the same `404` body as for an unknown export (FR-009).
9. Delete the export. Expect the file gone and the link `404` at once (FR-008).

## Scenario 2: Import into my account (User Story 2)

1. On the target, sign in as a new user. Open the import page.
2. Paste the source bundle link and the move code, then start the preview. Expect a list of creates and updates per item type, and any slug renames, before any write (FR-016).
3. Confirm the import. Expect event types, schedules, bookings, apps and webhooks on the account, and a report with created, updated and skipped counts (FR-024).
4. Check the account email is unchanged, while other profile fields match the bundle (FR-028).
5. Run the same import again. Expect zero new event types and zero new bookings (SC-003).
6. Upload the same bundle as a file without the move code. Expect the import to succeed, apps listed as needing reconnect, and no credential values in the preview or report (FR-020, D7).

## Scenario 3: Links keep working (User Story 3)

1. On the source, create a booking. Copy its reschedule and cancel links.
2. Move the account to a target serving the same domain (in a test, use the same host name in the manifest and in the target's configuration).
3. Open the recorded links on the target. Expect the same booking, status and times (SC-002).
4. Check the import sent no email, SMS or webhook and created no calendar event. An integration test asserts this with spies (D10, SC-005).

## Scenario 4: Sign-up by import (User Story 4)

1. On a fresh target, open the sign-up page and choose "Bring your account" (FR-030).
2. Paste a bundle link, choose a password, and submit. Expect the account active immediately, with no confirmation email (SC-009).
3. Repeat with an uploaded file. Expect one confirmation email and the account inactive until confirmed (FR-032).
4. Repeat with an email that already exists. Expect no change and a sign-in prompt (FR-034).

## Scenario 5: Admin import (User Story 5)

1. As an instance admin, open the user administration page and import three bundles at once, one from an admin account and one from a locked account (FR-037).
2. Expect three accounts with matching admin and locked status, and one password-setup email each (FR-038).
3. Include a bundle with a duplicate email. Expect that item skipped and reported while the others import (FR-039).

## Scenario 6: Cal.com import (User Story 6)

Needs a live Cal.com test account (see research D20 verification).

1. Choose "From Cal.com", enter the key, leave the default API address (FR-040).
2. Run the import. Expect schedules, event types and bookings to follow the same preview and confirm steps.
3. Check the report lists every app to reconnect (FR-043).
4. Search the database, logs and report JSON for the key. Expect no match (SC-010).

## Failure checks

- Bundle link that returns an HTML page: expect the report to show the HTTP status and the first 1 KB of the body (FR-024, SC-008).
- Unreachable link: expect a failure with the reason, and a re-run works while the link is valid (spec edge case).
- File over `ACCOUNT_MOVE_MAX_BYTES`: expect refusal before any data is created.
- Unknown `formatVersion`: expect refusal with a clear message (FR-013).
- Two imports for one account at once: expect the second to be refused (FR-026).

## Automated checks

```bash
TZ=UTC yarn vitest run packages/features/account-move
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/accountMove
yarn type-check:ci --force
yarn biome check --write .
```

Integration tests (`*.integration-test.ts`) cover the idempotency rule (SC-003), the booking ownership rule (FR-018), and the side-effect silence rule (SC-005).
