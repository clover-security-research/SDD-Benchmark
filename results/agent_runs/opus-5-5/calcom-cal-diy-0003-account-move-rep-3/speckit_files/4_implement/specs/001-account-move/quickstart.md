# Quickstart: Validating Account Move

**Feature**: `001-account-move` | **Plan**: [plan.md](./plan.md)

This guide proves the feature works end to end. It does not describe the implementation; see [data-model.md](./data-model.md) and [contracts/](./contracts/) for the shapes that are referenced below.

## Prerequisites

- Local dev environment per `agents/rules/reference-local-dev.md` (Postgres, `.env` with `NEXTAUTH_SECRET`, `CALENDSO_ENCRYPTION_KEY`, and `CALCOM_KEYRING_CREDENTIALS_*` set).
- **Two instances** to simulate a move. Both use the same code but separate databases:
  - Instance **A** (old): `DATABASE_URL=…/calcom_a`, `NEXT_PUBLIC_WEBAPP_URL=http://localhost:3000`
  - Instance **B** (new): `DATABASE_URL=…/calcom_b`, `NEXT_PUBLIC_WEBAPP_URL=http://localhost:3001`
  - Both are self-hosted (non-`cal.com` hostname), so private and loopback bundle-link rules can be exercised. Loopback is **always** blocked by FR-031, so for A→B link pulls, run A on a LAN or private IP (for example `http://192.168.x.y:3000`), or use the upload path.
- Run the internal task processor on both instances: `curl -X POST http://localhost:<port>/api/tasks/cron -H "authorization: $CRON_API_KEY"` (or let the dev cron run).

```bash
yarn
yarn prisma generate
yarn workspace @calcom/prisma db-migrate          # applies the account-move migration (models + flag seed)
```

Enable the flag on both instances: *Settings → Admin → Feature flags → `account-move`* → on.

## 1. Automated checks (run first)

```bash
yarn type-check:ci --force
yarn biome check --write packages/features/account-move packages/trpc/server/routers/viewer/accountMove apps/web/modules/account-move
TZ=UTC yarn vitest run packages/features/account-move
TZ=UTC yarn vitest run packages/lib/ssrfProtection.test.ts
TZ=UTC yarn test -- packages/trpc/server/routers/viewer/accountMove
```

Expected: all green. The unit suites under `packages/features/account-move/**/__tests__` must include these cases:

| Area | Must cover |
|---|---|
| Bundle reader | `../` names, extra entry, 17 entries, nested zip, zip bomb (small file inflating past the cap), unknown `formatVersion`, invalid section JSON → section-level warning |
| Export scoping | attendee-only booking excluded; team event type excluded; delegation and team credentials excluded; no `password`/`twoFactorSecret`/`role`/`oneTimePassword` keys in any section (SC-006) |
| Crypto | passphrase round-trip; wrong passphrase → GCM failure; blob chunk tamper → read failure |
| Booking upsert | uid absent → created with the same uid; owned by target → updated; owned by another user → untouched and reported as a conflict (FR-025) |
| Idempotency | importing the same bundle twice → zero new rows in every table (SC-005) |
| Side effects | `sendScheduledEmails*`, `WebhookService`, workflow scheduler and calendar managers are spied and never called (FR-028) |
| safeFetch | loopback, metadata and link-local blocked always; private allowed only with `bundleLinkAuthenticated`/`sameHostImage` on self-hosted; redirect to a private address blocked; DNS rebinding (first lookup public, second private) blocked; > 5 redirects; 60 s timeout; size cap; excerpt hidden for non-admin when the address is private |
| Report redaction | serialised report/list DTOs never contain the token, passphrase, API key or credential key substrings (FR-050) |

## 2. Export (US1) — on instance A

1. Sign in as `pro` (seeded). Make sure the user has at least: 2 event types, 1 schedule with a date override, 1 personal Google/CalDAV credential (any seeded test credential), 1 hosted booking, 1 booking where `pro` is **only an attendee**, and 1 webhook.
2. Open `/settings/my-account/move-account` → **Create export**.
   - Expected: the page shows *In progress* and a one-time panel with the **bundle link** and **apps passphrase**. Copy both.
3. Process tasks. Expected: the status becomes *Ready*, and an "export ready" email appears in the dev mail catcher **without** the link or passphrase.
4. Download the bundle via **Download bundle**, then `unzip -l pro-*.calmove`.
   - Expected: only the 7 allowed entries. `grep -c` for the attendee-only booking uid finds 0 matches. `apps.json` items have `secret.ct` and no readable token.
5. Open the bundle link in a private window: it downloads. Change one character of the token: `404 not_available`. Then **Delete export** and reopen the original link: the same `404`.
6. Create two exports in a row: the first link now returns `404` (FR-004).

## 3. Import into my account (US2, US3) — on instance B

1. Sign up or sign in as a user whose email differs from A's `pro`.
2. `/settings/my-account/import` → upload the bundle (or paste the link if A is reachable on a private IP).
   - Expected preview: counts per section; event types "create"; bookings "create".
3. Enter the apps passphrase → **Confirm**. Process tasks.
   - Expected report: every step `succeeded`; apps `connected`; webhooks created **disabled**; the profile email is unchanged (US2-10).
   - Expected: no new mail in the mail catcher; no outgoing webhook calls; `Task` table contains no `sendWebhook`/`webhookDelivery`/workflow tasks for these bookings.
4. Open `http://localhost:3001/booking/<uid-from-bundle>`: the booking page renders (same uid).
5. **Re-run** from the report page. Expected: all `created` counts are 0 and nothing is duplicated (SC-005).
6. Wrong passphrase: create a fresh import, enter a wrong passphrase. Expected: `passphraseAccepted: false`; after confirming, apps are `reconnect_required` and the other steps succeed. Enter it wrong 6 times within 10 minutes: the 6th attempt is rate-limited.
7. Conflict: on B, create a booking owned by another user, hand-edit the bundle so one booking uses that uid, re-zip and import. Expected: the conflict is reported, and the other user's booking is unchanged.

## 4. Sign up by import (US4) — on instance B

1. Sign out. Open `/signup` → *Bring your account* → upload a bundle whose email is unused on B → choose a password → submit.
   - Expected: account created; username equals the bundle username (or a reported variant if taken); with the `email-verification` flag on, the verification flow is required; you land on `/bookings/upcoming` with a link to the import report.
2. Repeat with a bundle whose email exists: you get the standard "already exists" response plus a hint to sign in and use *Import*.
3. Turn on the `disable-signup` flag: the entry disappears, and `POST /api/account-move/uploads?purpose=signup` returns `404`.
4. Paste a bundle link pointing at a private address: rejected (`blocked_address`), with no excerpt.

## 5. Admin import (US5) and oversight (US7) — on instance B as `admin`

1. Prepare 3 bundles on A: one from an `ADMIN` user, one from a locked user, and one whose email already exists on B.
2. `/settings/admin/users/import` → upload all 3. Expected preview flags: `sourceWasAdmin`, `sourceWasLocked`, `emailTaken`.
3. Leave "grant instance admin" **unticked** → confirm. Expected: 2 users created, both role `USER`, the locked one is locked, the third is `skipped_email_exists`, and 2 "reset password" emails are sent.
4. `/settings/admin/account-moves`: all imports from sections 3–5 are listed; link sources show `…/••••`; **Re-run** works.
5. As a non-admin, request both admin pages and `viewer.admin.accountMove.list`: they return `403`/not found.

## 6. Import from Cal.com (US6)

1. `/settings/my-account/import` → *Cal.com* tab → enter a test Cal.com API key (or point `baseUrl` at a recorded-fixture mock server on a **public** test host). Expected: a preview built from the Cal.com data; after confirm, the report lists apps as `reconnect_required`.
2. Enter an invalid key: the error shows the HTTP status (e.g. 401).
3. `grep -r "<api key>"` over the server logs, and `SELECT` on `"AccountImport"`/`"Task"`: 0 hits (FR-047).

## 7. Cleanup and expiry

- Set an export's `expiresAt` to the past (SQL) → the link returns `404` immediately (lazy check). Running the cleanup task removes the blob.
- Set an import's `retainUntil` to the past → **Re-run** is hidden or refused, and the source blob is deleted by cleanup.
- With the flag turned off while an import task is RUNNING, the import completes. New `create`/`stage`/bundle-link requests return not-found.
