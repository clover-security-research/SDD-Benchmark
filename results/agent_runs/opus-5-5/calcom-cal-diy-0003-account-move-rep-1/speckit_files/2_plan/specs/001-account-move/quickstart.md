# Quickstart & Validation Guide: Account Move

**Feature**: `001-account-move` | **Plan**: [plan.md](./plan.md)

This guide shows that the feature works end to end. Contracts are in [contracts/](./contracts/) and entities in [data-model.md](./data-model.md); they are not repeated here.

## Prerequisites

- Node 22, Yarn, and a PostgreSQL database. Follow the standard local setup (`agents/rules/reference-local-dev.md`).
- **Two instances** for the cross-instance scenarios:
  - Instance A (source): `NEXT_PUBLIC_WEBAPP_URL=http://localhost:3000`, database `cal_a`.
  - Instance B (target): `NEXT_PUBLIC_WEBAPP_URL=http://localhost:3001`, database `cal_b`.
  - For the same-domain link scenario (US2), run B *after* stopping A, on the same URL and port as A, with B's database.
- The `account-move` flag enabled on both instances: *Settings → Admin → Flags*, or `UPDATE "Feature" SET enabled = true WHERE slug = 'account-move';`.
- Optional: `ENABLE_ASYNC_TASKER=false`, so that tasks run inline and no Trigger.dev account is needed.
- Seeded test users (`pro:pro`, `free:free`, admin `admin:ADMINadmin2022!`).

```bash
yarn
yarn prisma generate
yarn workspace @calcom/prisma db-migrate          # applies add_account_move + seed flag migrations
```

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/account-move              # unit: bundle schemas, reader limits, moveCode, fetch policy, redaction, steps
TZ=UTC VITEST_MODE=integration yarn test packages/features/account-move   # integration: repositories + full pipeline against DB
PLAYWRIGHT_HEADLESS=1 yarn e2e apps/web/playwright/account-move.e2e.ts   # needs "ready-for-e2e" label in CI
```

The unit and integration suites must cover the cases below. Each case is named after the requirement it proves.

| Suite | Must include |
|-------|--------------|
| `BundleReader.test.ts` | zip bomb (expanded > 4× cap), `../` entry, absolute path, backslash, duplicate entry, > 10,000 entries, unknown file ignored, `formatVersion: 2` rejected, malformed JSON, a subset bundle (only manifest + profile) accepted |
| `moveCode.test.ts` | round trip, wrong code → verifier false, tampered ciphertext or AAD swap → failure, KDF param caps enforced |
| `destinationPolicy.test.ts` / `MoveFetchService.test.ts` (local HTTP server) | metadata IPs blocked even when trusted; `10.x` blocked unless trusted; anonymous context ignores trusted sources; DNS name resolving to private blocked (pinned lookup used); 6th redirect fails; redirect to private fails; 60 s timeout; size cap abort; HTML response → `sign_in_page`/`html_page` classification with excerpt; blocked → no excerpt |
| `redaction.test.ts` | tokens, move codes, API keys and `/bundle/{uid}/{token}` paths never appear in logger output or task payloads |
| `profileAllowlist.test.ts` | crafted `role`, `locked`, `emailVerified`, `identityProviderId`, `id` and `metadata` are stripped |
| `ImportRunner.integration-test.ts` | US1 happy path; re-run after an injected failure in BOOKINGS gives identical row counts (SC-004); a newer bundle adds only the new booking; a booking uid owned by another user is unchanged and reported (D4); credentials only on the target (FR-026); no `WorkflowReminder`/`Task`/email/SMS created (FR-016); webhooks are `active=false` |
| `AccountMoveExportReadRepository.integration-test.ts` | excludes team event types, bookings where the user is only an attendee, other organisers' bookings and bookings older than 24 months (SC-005) |

## Manual validation scenarios

### S1: Export (US1-1..3, FR-005–FR-008)

1. On A, sign in as `pro`, then open *Settings → My account → Account move* and click **Create export**.
2. Expected: the status is *Building*, then *Ready*. An email arrives (check Mailhog) with a link to the export page and **no** bundle link or move code. The page shows **Download bundle**, **Copy bundle link**, the move code (revealable), and the token-rotation warning.
3. Open the copied link in a private window. The bundle downloads, and does so again on a second try. The export page then shows 2 link downloads with their IPs.
4. Change one character of the token. Expected `404 account_move_link_not_valid`. Do the same for an unknown uid: the response is byte-identical.
5. Click **Create export** again. The old link now returns the same 404.
6. `unzip -l` the bundle: only the defined paths are present. `profile.json` has no password hash, 2FA secret, backup codes, identity-provider link or `metadata`; `role`/`locked`/`emailVerified` appear only under `info` (see the [bundle format](./contracts/bundle-format.md)). `apps.json` secrets are envelopes, not plaintext.

### S2: Import into my account (US1-4..9)

1. On B, sign in as a different existing user. Open *Account move → Import*, then paste A's bundle link.
2. Expected: the preview lists profile changes and per-section create/update/skip/rename counts. It asks for a move code for the apps. Nothing has changed yet (check the event types list).
3. Enter a wrong move code. `checkMoveCode` reports it invalid. Confirm anyway: apps are listed as `reconnect_needed` and everything else imports.
4. Re-run with the correct code. Apps are created with their selected and destination calendars, and the calendar shows busy times without reconnecting.
5. Check: the email is unchanged, webhooks are disabled, and no emails were sent to attendees (Mailhog shows no booking emails).

> The pull from `http://localhost:3000` is a **private** destination. The step 1 import must fail with `account_move_fetch_blocked_ask_admin` until an admin adds `localhost` (port 3000) under *Admin → Account moves → Trusted move sources*. This also validates D5. Alternatively, upload the downloaded file.

### S3: Attendee links (US2, SC-003)

1. Before exporting from A, record `/booking/{uid}`, `/reschedule/{uid}` and the cancel links for an upcoming, an unconfirmed, a recurring, a past and a cancelled booking.
2. Stop A. Start B on A's URL and port (`localhost:3000`) and import as in S2.
3. Each link shows the same booking (uid, times, status, attendees). Reschedule and cancel complete.
4. On B, create another user who owns a booking with uid `X`. Edit a bundle so that it contains uid `X` and import it. User X's booking is unchanged, and the report shows `booking_owned_by_other`.

### S4: Re-run safety (US3, SC-004)

1. Run an import with the injected failure toggle (the test-only env `ACCOUNT_MOVE_TEST_FAIL_STEP=BOOKINGS`, honoured only when `NODE_ENV=test` or E2E). The report shows BOOKINGS as FAILED, and later steps as PENDING.
2. Unset the toggle and click **Re-run**. It resumes at BOOKINGS. `SELECT count(*)` on event types, schedules, credentials and bookings for the user equals a clean single import.
3. Add a booking on A, export again and import again. Only +1 booking is added.
4. Set `purgeAt` in the past on an upload import and run the cleanup cron. **Re-run** now asks for the bundle again.

### S5: Sign up by import (US4)

1. Sign out on B. The sign-up page shows "Moving from another Cal.diy or Cal.com? Bring your account."
2. Upload a bundle whose email is new and whose username is taken. The preview shows the alternative username. Submit a password.
3. The account exists with `emailVerified = NULL` and the bundle's allowed profile fields. A verification email is sent. The imported event types and bookings are present after verification.
4. Repeat with an existing email: `409`, nothing created.
5. Set `NEXT_PUBLIC_DISABLE_SIGNUP=true`: the option is hidden and direct `POST`s return `403`.
6. Paste a link to `http://localhost:3000/...` (even if trusted). Expected: refused (anonymous context, FR-029).

### S6: Admin import (US5, SC-006)

1. As admin on B, open *Admin → Users → Import accounts* and add 3 bundles (or 31 for SC-006). One of them has `role: ADMIN` and `locked: true` in its profile info, and one has an email that already exists.
2. The per-account choices show "Grant instance admin" unticked and "Locked" pre-ticked for that account. The existing-email bundle is flagged.
3. Confirm. Expected: 2 accounts are created, 1 is skipped, and the admin role is not granted unless ticked. Each new user receives the set-password email. After the password is set, `emailVerified` is set.
4. As a non-admin, call `viewer.admin.accountMoves.adminImport.createDrafts`: `FORBIDDEN`.

### S7: Cal.com import (US6)

1. With a Cal.com test API key, open *Account move → Import → From Cal.com*.
2. The preview lists the schedules, event types and bookings. After the import, the report lists the apps to reconnect.
3. Search the logs, DB (`AccountImport`, `Task`) and Trigger.dev run payloads for the key: **0 matches**.
4. With an invalid key: a clear error, and no import record is left in `PREVIEW_READY`.

### S8: Admin oversight (US7)

1. Open *Admin → Account moves*. It lists all imports with way in, source, status, target and starter. Link sources show `…/bundle/{uid}/••••••`.
2. Re-run an import from there.
3. As a non-admin, the page redirects or returns 403 (the check lives in `page.tsx`).

### S9: Flag off

Disable `account-move`. The settings entry, sign-up option and admin pages are hidden, the tRPC procedures return `NOT_FOUND`, and the bundle link returns the generic 404.

## Success-criteria mapping

| Criterion | Validated by |
|-----------|--------------|
| SC-001 (< 10 min, ~50 ET / ~2,000 bookings) | Seed script `yarn workspace @calcom/prisma seed-account-move-perf` (added with PR 15), then time S1 + S2 |
| SC-002 | Post-beta metric: `reconnect_needed` vs re-auth events (observability) |
| SC-003 | S3 |
| SC-004 | S4 + `ImportRunner.integration-test.ts` |
| SC-005 | Export repository integration test + S1 bundle inspection |
| SC-006 | S6 with 31 bundles |
| SC-007 | The threat checklist in data-model.md, automated in the unit and integration suites above |
| SC-008 | S2 note (blocked link) plus fetch diagnostics tests. Beta report review |
