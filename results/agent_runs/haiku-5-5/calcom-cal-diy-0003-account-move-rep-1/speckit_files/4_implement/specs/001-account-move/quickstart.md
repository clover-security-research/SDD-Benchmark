# Quickstart: Account Move

**Feature**: 001-account-move | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/)

This guide shows how to run each entry point against two local instances and what to expect. It is a validation guide. Implementation detail is in `tasks.md` and the plan.

## Prerequisites

- Local setup from `agents/rules/reference-local-dev.md` (`yarn`, `.env`, database migrated).
- Two instances: **A** (old, source) and **B** (new, target). Run B on a different port, or on a different domain for the cross-domain check. A's domain must match B's for the same-domain checks (SC-003).
- Feature switch on for both instances, via the `Feature` row `account-move` (`enabled = true`), or via the admin screen.
- New environment variables (defaults shown):

```bash
ACCOUNT_MOVE_STORAGE_DIR=/tmp/account-move-storage   # bundle files
ACCOUNT_MOVE_MAX_BUNDLE_BYTES=209715200               # 200 MB
ACCOUNT_MOVE_ALLOW_PRIVATE_NETWORK_SOURCES=false      # set true only for local testing against localhost
ENABLE_ASYNC_TASKER=false                             # run export and import inline for local checks
CALENDSO_ENCRYPTION_KEY=<32 chars>                    # already required by the app
```

- Test accounts: a populated user on A (event types, availability, one connected calendar, an upcoming and a past booking, another user's booking where this user is not the host), and an empty user on B with the same email.

## Scenario 1: Export (User Story 1)

1. Sign in on A as the populated user. Open **Settings → My account → Account move**.
2. Click **Create export**. Expected: status shows *in progress*.
3. Wait for completion (immediate when `ENABLE_ASYNC_TASKER=false`). Expected: **Download bundle** and **Copy bundle link** appear. An email is queued (check the mail log).
4. Unzip the downloaded bundle. Expected: only `manifest.json`, `profile.json`, `schedules.json`, `event-types.json`, `apps.json`, `bookings.json`, `webhooks.json`, plus `images/` if any. Grep for the other user's booking uid and event type slug. Expected: no matches (SC-005). Grep for `password`, `twoFactorSecret`, and any unwrapped credential key. Expected: no matches.
5. Open the bundle link in a private window. Expected: the zip downloads with `200`. Open it with the fragment removed. Expected: the server still serves the file (the fragment is client-only), but the import step requires the key (see Scenario 2).
6. Create a second export. Expected: the first link now returns `404 BUNDLE_NOT_FOUND`; only the new link works (US1-4).
7. Delete the export. Expected: its link returns `404`.

## Scenario 2: Import into my account (User Story 2)

1. On B, sign in as the same person. Open **Account move → Import**.
2. Paste the bundle link from A, or upload the zip. For a downloaded file, enter the **move code** shown on A's export page. Expected: a preview lists created, updated and renamed items. Upload of a tampered or non-zip file is rejected with the reason and nothing changes (FR-010).
3. Confirm. Expected: an import report with counts per step.
4. On B, check: event types present; availability matches A; bookings present with their original uid; the connected calendar shows as connected without a reconnect prompt (FR-019). The email on B is unchanged (FR-012).
5. Open an attendee's original booking link from A on B (same domain). Expected: the same booking opens (SC-003).
6. Check the mail log and webhook log. Expected: no emails, SMS or webhook calls for imported bookings (FR-022).
7. Run the import again from the report page. Expected: zero new event types, bookings or attendees (SC-004).
8. Start two imports for the same account at once. Expected: the second is refused with `IMPORT_ALREADY_RUNNING` (FR-026).

## Scenario 3: Sign up by import (User Story 3)

1. On B, open the sign-up page. Expected: the link "Moving from another Cal.diy or Cal.com? Bring your account." appears below the form.
2. Upload a bundle for an account with a new email. Choose a password. Expected: the account is created and the user lands on Bookings with the imported data.
3. Expected in this release: the **confirmation email is still sent** (research §7 deviation). The account is usable after confirmation.
4. Use a bundle whose username is taken on B. Expected: a free username is assigned and the report states the change.
5. Use a bundle whose email already exists on B. Expected: the visitor is told to sign in and use the import in settings. No account is changed (FR-034).

## Scenario 4: Admin import (User Story 4)

1. Sign in on B as an instance admin. Open **Settings → Admin → Account move**.
2. Upload or paste three bundles. Expected: a preview with one new account per bundle.
3. Start the batch. Expected: one account per bundle; each new user gets one "Set your password" email (FR-036).
4. Include a bundle with `role = ADMIN` and one with `locked = true`. Expected: the new accounts match those flags (FR-013).
5. Include one corrupt bundle. Expected: the other two import; the corrupt one shows its own reason (FR-037).
6. Sign in as a non-admin and open the admin page. Expected: redirected, no data shown (FR-035).

## Scenario 5: Import from Cal.com (User Story 5)

1. On B, choose **From Cal.com**, enter a key from a test Cal.com account. Expected: the URL defaults to the cloud service.
2. Confirm the preview matches the Cal.com event types and bookings.
3. After the import, the report lists every app to reconnect (FR-040).
4. Inspect stored data and logs for the key. Expected: not present (FR-039).
5. Enter an invalid key. Expected: stop at the first step with a clear message and no changes (US5-5).

## Failure checks

- **Bundle link not a bundle**: point the import at a page that returns HTML. Expected: report shows `SOURCE_NOT_A_BUNDLE` with status and first 1 KB; the token is redacted (SC-008, FR-031).
- **Redirect to a private address**: a redirect from a public host to `127.0.0.1` is refused unless the private-network setting is on (FR-029, FR-030).
- **Oversized bundle**: a file above 200 MB is rejected before processing (edge case).
- **Interrupted import**: stop B mid-run, then re-run from the report page. Expected: the account ends in the same state as one complete import (SC-009).

## Automated checks

```bash
TZ=UTC yarn vitest run packages/features/account-move
TZ=UTC yarn vitest run packages/trpc/server/routers/viewer/accountMove
yarn type-check:ci --force
yarn biome check --write .
```

Playwright E2E for this feature runs only when the PR has the `ready-for-e2e` label.
