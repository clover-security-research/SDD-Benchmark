# Quickstart: validating Account Move

**Feature**: `001-account-move` | Contracts: [bundle format](./contracts/bundle-format.md), [HTTP endpoints](./contracts/http-endpoints.md), [tRPC](./contracts/trpc-api.md) | Data: [data-model.md](./data-model.md)

This is a run-and-check guide for the finished feature. It contains no implementation.

## Prerequisites

- Local setup as in `agents/rules/reference-local-dev.md` (`yarn`, `.env` with `DATABASE_URL`, `NEXTAUTH_SECRET`, `CALENDSO_ENCRYPTION_KEY`).
- Seeded test users (`free:free`, `pro:pro`) and an instance admin (`admin@example.com`).
- Optional: a second instance (second database and port) to act as "new instance". One instance is enough for most checks: export as `pro`, import as `free`.

## Setup

```bash
yarn workspace @calcom/prisma db-migrate      # applies the Account Move tables and seeds the flag (off)
yarn prisma generate
yarn dev
```

Turn the feature on: sign in as admin → *Settings → Admin → Features* → enable `account-move`.

Optional environment:

| Variable | Default | Purpose |
|----------|---------|---------|
| `ACCOUNT_MOVE_MAX_BUNDLE_MB` | `200` | upload / pull size limit |
| `ENABLE_ASYNC_TASKER`, `TRIGGER_SECRET_KEY`, `TRIGGER_API_URL` | unset | use Trigger.dev; otherwise jobs run from the internal task queue |

Without Trigger.dev, jobs are picked up by the task cron. Locally, trigger it by hand:

```bash
curl "http://localhost:3000/api/tasks/cron?apiKey=$CRON_API_KEY"
curl "http://localhost:3000/api/cron/account-move-cleanup?apiKey=$CRON_API_KEY"
```

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/account-move
TZ=UTC yarn vitest run packages/lib/ssrfProtection.test.ts
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/accountMove packages/trpc/server/routers/viewer/admin/accountMove
TZ=UTC yarn vitest run apps/web/app/api/account-move apps/web/app/api/auth/signup
```

Expected: all pass; new code coverage at or above 80%.

## Scenarios

### 1. Export (Story 1)

1. As `pro`, open *Settings → My account → Move account*, create an export, run the task cron.
2. Expect: status moves to ready; *Download bundle*, *Copy bundle link* and the expiry date are shown; an "export is ready" e-mail arrives and contains no link.
3. `curl -sI "<bundle link>"` signed out → `200`, `Cache-Control: no-store`. Repeat → `200` again.
4. Change one character of the token → `404`; the body is identical to the one for a made-up export id.
5. Inspect the file: `tar -tzf account.calmove` lists exactly the seven entries of the [bundle format](./contracts/bundle-format.md). `bookings.json` holds only bookings hosted by `pro`.
6. Create a second export → the first link returns `404`. *Delete export* → the new link returns `404` at once.
7. Impersonate `pro` as admin and try to create or download an export → refused.

### 2. Import into my account (Story 2)

1. As `free`, open *Settings → My account → Import*, upload the bundle (or paste the link).
2. Expect a preview with counts per section and each event type whose slug already exists listed as "will be updated".
3. Confirm, run the task cron, open the report: seven steps, each with created / updated / skipped.
4. Check: `free`'s e-mail, role, locked state and password are unchanged; event types, schedules and apps are present; `/booking/<uid from the bundle>` opens the booking with the same status and attendees.
5. Check: no e-mail was sent to attendees (the local mail catcher shows no attendee mail), no webhook fired, no calendar event was created.
6. Paste a link that returns an error page → the message shows the status and the first part of the response as plain text; nothing on the account changed.

### 3. Re-run (Story 3)

1. Import the same bundle again → counts of event types, schedules, credentials, bookings and webhooks for `free` are identical before and after (SC-005).
2. Make a step fail (for example stop the database during the bookings step in a test, or use the failing-step test hook) → report shows the failed step; *Re-run* continues from it.
3. Start a second import while one is queued → refused with "an import is already running".

### 4. Trust rules (FR-016 to FR-022)

Use the tampered fixtures in `packages/features/account-move/__fixtures__/`:

| Fixture | Expected |
|---------|----------|
| profile with `role: "ADMIN"`, `locked: true`, another e-mail, imported via settings | target role, locked state and e-mail unchanged |
| booking `uid` equal to a booking hosted by another user | skipped, warning in report, other user's booking unchanged |
| event type / schedule / credential ids equal to another user's records | new records created for the target; the other user's records unchanged |
| extra archive entry, symlink entry, unknown version, oversized expansion | whole bundle refused before any change |
| image address returning HTML | image left empty, warning |
| link redirecting to `http://169.254.169.254/…` or redirecting 6 times | fetch refused |

### 5. Sign up by import (Story 4)

1. Signed out, open `/signup` → "Moving from another Cal.diy or Cal.com? Bring your account." is offered.
2. Submit a bundle whose e-mail is unused plus a valid password → signed in, landing on `/bookings`; the account is a regular, unlocked user even when the bundle says admin/locked.
3. Submit a bundle whose e-mail exists → asked to sign in and use *Import into my account*; nothing created.
4. Enable the `disable-signup` flag or turn `account-move` off → the option disappears and `POST /api/auth/signup/import` is refused.

### 6. Admin import (Story 5)

1. As admin, *Settings → Admin → Users → Import accounts*, add three bundles (one admin, one locked, one with an existing e-mail).
2. Before starting, the list shows e-mail, username, "instance admin" and "locked" per bundle, and the existing e-mail as a problem.
3. Start → two accounts created with matching role/locked state, each gets a "Set your password" e-mail; the third is skipped with a reason and its existing account is untouched.
4. As `free`, open the admin import URL or call `viewer.admin.accountMove.list` → refused.

### 7. Import from Cal.com (Story 6)

1. *Settings → My account → Import → From Cal.com*, paste an API key → same preview and report as a bundle import; the report lists apps to reconnect.
2. Invalid key → reason shown, nothing changed.
3. Search the database and server logs for the key string → no match. *Re-run* asks for the key again.

### 8. Admin overview and switch (Story 7)

1. *Settings → Admin → Account moves* lists every import with way in, masked source, status, report and *Re-run*.
2. Turn `account-move` off → export, import, sign-up option, admin import and existing bundle links are all unavailable; turn it on again → the earlier bundle link works until its expiry.

### 9. Retention

Set an export's `expiresAt` and an import's `sourceExpiresAt` to the past, call the clean-up cron → the export row and chunks are gone, the import source is gone, and *Re-run* reports that the source must be provided again.
