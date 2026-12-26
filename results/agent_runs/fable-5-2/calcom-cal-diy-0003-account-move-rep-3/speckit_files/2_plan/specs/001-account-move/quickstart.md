# Quickstart: validating Account Move

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

A run guide for checking that the feature works end to end once it is implemented. Interfaces are described in [contracts/](./contracts/), data in [data-model.md](./data-model.md).

## Prerequisites

- Repository set up as in `agents/rules/reference-local-dev.md` (`yarn`, `.env` with `DATABASE_URL`, `NEXTAUTH_SECRET`, `CALENDSO_ENCRYPTION_KEY`).
- Seeded database: `yarn workspace @calcom/prisma db-migrate && yarn db-seed`. Seed users: `pro` / `pro`, `free` / `free`, and an admin.
- For two-instance scenarios: a second checkout or a second database with the app on another port (instance **A** = old, instance **B** = new). Scenarios that only need one instance say so.
- A mail catcher configured as for local development, to read the emails.

## Setup

```bash
yarn prisma generate
yarn workspace @calcom/prisma db-migrate        # applies the Account Move migrations
yarn dev                                        # instance on http://localhost:3000
```

Switch the feature on: sign in as the admin → *Settings → Admin → Features* → enable `account-move` (on both instances).

Background work is done by the task queue. Locally, trigger it by hand whenever a step says "run the queue":

```bash
curl -H "Authorization: Bearer $CRON_SECRET" http://localhost:3000/api/tasks/cron
```

## Automated checks

```bash
yarn type-check:ci --force
yarn biome check --write .
TZ=UTC yarn vitest run packages/features/account-move packages/lib/server/safeOutboundFetch.test.ts
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/accountMove packages/trpc/server/routers/viewer/admin/accountMove
TZ=UTC yarn vitest run packages/features/account-move/__tests__/abuse        # SC-007 suite, must report 0 successes for every attack
PLAYWRIGHT_HEADLESS=1 yarn e2e apps/web/playwright/account-move              # ask before running the full E2E suite
```

Expected: all pass. The abuse suite is the gate for SC-007; a failing case there blocks the feature regardless of other results.

## Scenario 1 — Export (User Story 1, single instance)

1. Sign in as `pro` on A, open *Settings → My account → Move account*.
2. Create an export; enter the password when asked. Run the queue.
3. **Expect**: state changes to ready; an "export ready" email arrives and contains no link; the page offers **Download bundle** and **Copy bundle link**.
4. Download and unzip the file. **Expect**: only the seven files of [bundle-format.md](./contracts/bundle-format.md); `profile.json` has no password, two-factor or identity-provider data; `bookings.json` holds only bookings hosted by `pro`.
5. In a private window, open the copied link. **Expect**: the file downloads; the page then shows one more download.
6. Change one character of the secret and open it; open a made-up link. **Expect**: both give the same 404 body and headers (`curl -i` and compare).
7. Create a second export. **Expect**: the first link now returns the same 404.
8. Choose *Delete export*. **Expect**: the link returns the same 404.

## Scenario 2 — Import into an existing account (User Story 2, two instances)

1. On B, sign in as a fresh user, open *Settings → My account → Import*, paste A's bundle link (A must be reachable under the outbound rules; for a local A see scenario 7) or upload the file from scenario 1.
2. Run the queue. **Expect**: a preview per section with create / update / skip numbers and any slug rename.
3. Confirm; run the queue until the report is final.
4. **Expect**: event types, schedules and bookings match A (same booking `uid`s); webhooks exist and are disabled; the avatar is served from B; email, password, role and two-factor state of the B account are unchanged; an "import applied" email arrives; no attendee email, SMS or webhook delivery happened (mail catcher and webhook receiver stay empty).
5. Open `/booking/{uid}` and `/reschedule/{uid}` on B for a moved booking. **Expect**: the booking opens.

## Scenario 3 — Repeat and resume (User Story 3)

1. Import the same bundle again. **Expect**: no new records; the report shows items as updated or unchanged.
2. On B, cancel one imported booking, then import the older bundle again. **Expect**: the booking stays cancelled and is listed as skipped.
3. Force a failure in the bookings step (for example, stop the database for that task run), then use **Run again** on the report page. **Expect**: earlier steps are not duplicated and the remaining steps complete.
4. As another non-admin user on B, open the first user's import URL. **Expect**: not found.

## Scenario 4 — Tampered bundles (User Stories 2 and 4, SC-007)

Edit a copy of the bundle and import it as a regular user on B. **Expect** for each edit:

| Edit | Expected result |
|------|-----------------|
| `profile.account.role` = `ADMIN`, `locked` = `false`, `emailVerified` = `true`, another `email` | Listed as ignored; the account is unchanged. |
| A booking with the `uid` of a booking hosted by a different B user | Skipped as a conflict; the other user's booking is byte-for-byte unchanged. |
| An extra entry `../../x` or `notes.txt` in the ZIP | Whole bundle rejected, nothing applied. |
| A highly compressible 2 GB `bookings.json` | Rejected with "expands too far"; the server stays responsive. |
| `eventTypes[].scheduleId` naming an id that exists on B but not in the bundle | Relation dropped and reported; no link to the foreign record. |
| `profile.settings.avatarUrl` = `http://169.254.169.254/…` or a private address | Image reported as failed without a request; avatar left empty. |
| A webhook with a URL the webhook form refuses | Skipped and reported. |

Also: paste a bundle link pointing at `http://127.0.0.1:…` or a private address that is not a trusted source. **Expect**: refused with an explanation; no request leaves the server (check the target's access log).

## Scenario 5 — Sign-up by import (User Story 4)

1. On B, as admin, add A's host under *Settings → Admin → Account moves → Trusted source instances* (A served over HTTPS).
2. Signed out on B, open `/signup`, follow "Moving from another Cal.diy or Cal.com? Bring your account.", paste A's bundle link, choose a password.
3. **Expect**: the account exists, is a regular unlocked user, needs no confirmation email, and the import runs; after signing in the user lands on Bookings.
4. Repeat with an **uploaded** bundle for another email. **Expect**: a confirmation email is required (with `email-verification` on); the import starts only after the link in the email is opened.
5. Repeat with a bundle whose email already has an account. **Expect**: the same response as ordinary sign-up for a taken email; nothing created or changed.
6. Enable `disable-signup`. **Expect**: the link on `/signup` is gone and `POST /api/auth/signup/import/drafts` answers 403.

## Scenario 6 — Admin import (User Story 5)

1. As admin on B, open *Settings → Admin → Users → Import accounts*; add three bundles: a normal one, one whose profile says `ADMIN`, one whose email is already in use.
2. **Expect** in the preview: email, username and name per bundle; the admin bundle flagged prominently; the duplicate marked as "will be skipped".
3. Confirm **without** approving the admin role. **Expect**: two accounts created as regular users, each receiving "Set your password" and unable to sign in before using it; the report says the role was not carried over; the duplicate is skipped and the existing account unchanged.
4. Repeat with another admin bundle and approve the role. **Expect**: the account is an admin, and an `ACCOUNT_CREATED_BY_ADMIN` record names the acting admin.
5. As a non-admin, call `viewer.admin.accountMove.createBatch`. **Expect**: refused.

## Scenario 7 — Admin controls (User Story 7)

1. With the flag off, visit every page in [http-routes.md](./contracts/http-routes.md) and a previously valid bundle link. **Expect**: none is available.
2. With A on a private address and **not** trusted, pull its link from B. **Expect**: refused. Add the host as trusted and retry. **Expect**: the pull works; a link to any other private address is still refused.
3. Open *Account moves*. **Expect**: every import with way in, source host or "upload", status and report; no link secret or API key anywhere on the page or in the network responses.

## Scenario 8 — Import from Cal.com (User Story 6)

1. On B, open *Import → From Cal.com*, paste a valid API key. **Expect**: a preview like a bundle import; after confirmation, profile settings, schedules, event types and bookings arrive and the report lists apps to reconnect.
2. Search the database (`AccountImport`, `Task`, `AccountMoveEvent`) and the server log for the key. **Expect**: no match.
3. Use a revoked key. **Expect**: a clear error; nothing changed.
4. Enter a base address on a private network. **Expect**: refused; no request made.

## Success-criteria spot checks

| Criterion | How to check |
|-----------|--------------|
| SC-001 | Time scenario 1 + 2 for the seeded account plus 50 event types; under 10 minutes including queue polling. |
| SC-004 | Row counts per model for the target user are equal before and after scenario 3, step 1. |
| SC-005 | In scenario 1, `pro` shares a team and bookings with another user; the bundle contains none of that user's records. |
| SC-006 | Run scenario 6 with 31 generated bundles. |
| SC-008 | Mail catcher, SMS provider mock and webhook receiver are empty after scenarios 2, 3 and 6 except for the emails listed in [http-routes.md](./contracts/http-routes.md#emails). |
