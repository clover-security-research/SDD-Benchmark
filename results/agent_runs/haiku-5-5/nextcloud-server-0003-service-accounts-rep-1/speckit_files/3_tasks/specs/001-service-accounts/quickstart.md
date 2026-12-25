# Quickstart: Service Accounts

**Feature**: `001-service-accounts` | **Date**: 2026-12-24 | **Inputs**: [spec.md](./spec.md), [plan.md](./plan.md), [data-model.md](./data-model.md), [contracts/](./contracts/)

This is a validation guide: it lists how to prove the feature works end to end. It does not repeat code. Implementation work is in `tasks.md`.

## 1. Prerequisites

- A Nextcloud 36 development checkout from this repository, on the feature branch.
- PHP, Composer and Node set up as in `contribute/`. Dependencies installed with `composer install` and `npm ci`.
- A test instance with SQLite (quick) and, before submission, PostgreSQL.
- Accounts: one instance administrator (`admin`), one service-account administrator (`sa-admin`, member of the group `service-admins`), two ordinary users (`alice`, who becomes a manager, and `bob`, who is not), a group `Warehouse Hall 3` with `bob` as a member.
- A test HTTP endpoint for delivery. Any local listener that answers 200 and logs its request body is enough, for example `python3 -m http.server` with a small handler, or a request catcher you run on the same network as the instance.
- A test scanner or a `curl` script that plays the device.

Enable the app and the administrator's delegation:

```bash
php occ app:enable service_accounts
php occ group:add service-admins
php occ group:adduser service-admins sa-admin
```

## 2. Automated tests

Run the unit and integration tests for the app (AGENTS.md command):

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts
NOCOVERAGE=0 ./autotest.sh pgsql apps/service_accounts
```

Expected: all tests pass. The tests named in `research.md` R15 cover the 5-attempt limit under concurrency, disabled-account refusal, expiry arithmetic, scan-name suffixing, the 5-item recent list, and redirect and body-cap handling.

Frontend tests:

```bash
npx vitest run apps/service_accounts
```

Expected: the list filter and the one-time token dialog pass.

Static checks for new PHP files (AGENTS.md):

```bash
build/autoloaderchecker.sh
```

## 3. Scenario A: Create a service account (User Story 1)

1. Sign in as `sa-admin`. Open **Settings → Service accounts**.
2. Create `warehouse-scanners` with display name "Warehouse scanners", a description, and manager `alice`.
3. Expected: the account is listed with a **Service** marker. `alice` receives a notification. The account has no password: signing in as `warehouse-scanners` with any password fails.
4. Sign in as `bob` (ordinary user). Open the settings. Expected: no access to create or change service accounts.

## 4. Scenario B: Issue, renew and revoke a token (User Story 2)

1. Sign in as `alice`. Open `warehouse-scanners` → **Tokens** → **Issue**.
2. Name "CI export job", scope limited to reading files, lifetime 30 days. Expected: the value is shown once.
3. Reload the page. Expected: the value is gone; the list shows name, scope, created by, created at, expires at, last used, last IP.
4. Use the token from the integration (`curl -H "Authorization: Bearer <token>" …/ocs/v2.php/apps/service_accounts/api/v1/scan/recent?person=bob`). Expected: the call is accepted by the token's scope rules.
5. Try a lifetime of 400 days. Expected: refused with the maximum stated.
6. Click **Renew** on the token. Expected: expiry becomes now + 30 days.
7. Click **Revoke**. Expected: the token stops working at once (the same `curl` returns 401) and disappears from the list.
8. With that token, try to call a management endpoint, for example `GET /ocs/v2.php/apps/service_accounts/api/v1/accounts/warehouse-scanners/tokens`. Expected: refused (FR-014).

## 5. Scenario C: Pair a device with a code (User Story 3)

1. As `alice`, create a pairing code for 2 devices. Note the 6-digit code.
2. From the test device, call `POST /ocs/v2.php/apps/service_accounts/api/v1/pair` with the account name, the code and device name "Copier A". Expected: `201` and a token. The token appears in the list named "Copier A".
3. Pair "Copier B" with the same code. Expected: accepted. The code is now completed.
4. Pair "Copier C". Expected: refused with the generic `pairing_refused` message.
5. Create a new code. Use the old one. Expected: refused.
6. Wrong-code test: five times send a wrong code for an active code. Expected: the fifth attempt fails, the code is used up, `alice` is notified.
7. Concurrency test: send 20 parallel wrong-code requests (`xargs -P 20`). Expected: at most 5 are counted as wrong attempts; the code ends used up (SC-007).

## 6. Scenario D: Disable an account (User Story 4)

1. With `warehouse-scanners` holding two tokens and one paired device, disable it as `alice`.
2. Expected: both tokens are refused at once, and a pairing attempt with the existing code is refused.
3. As `alice`, try to issue a new token. Expected: "account is disabled".
4. As `admin`, enable it. Expected: the two tokens that were not revoked or expired work again.
5. As `alice`, try to enable it. Expected: refused (only administrators may re-enable).

## 7. Scenario E: Group access (User Story 5)

1. Share a folder `Hall 3 plans` with group `Warehouse Hall 3`.
2. As `alice`, open the group picker on the account. Expected: the same groups the sharing dialog offers.
3. Add `warehouse-scanners` to the group. Using a token of the account, list `Hall 3 plans`. Expected: visible.
4. Remove the account from the group. Expected: the folder is no longer visible to the token.
5. As `bob`, try to change the groups. Expected: refused.

## 8. Scenario F: Delivery and rotation (User Story 6)

1. As `alice`, set a delivery address to the test endpoint. Expected: stored; activity and audit entries appear.
2. Click **Send test delivery**. Expected: the endpoint receives a `delivery.test` payload, and the log shows the attempt with status, time, duration and response excerpt.
3. Stop the endpoint. Force a rotation (`php occ service-accounts:rotate warehouse-scanners`, the operator command in the app). Expected: the old token still works; attempts appear in the log as failed.
4. Start the endpoint again and run the background job (`php occ background-job:execute <job id>` or wait for the cron run). Expected: the endpoint receives `token.rotated` with a new token; the previous token stops working; the log shows success.
5. Redirect check: point the address at a URL that redirects once. Expected: the delivery follows it.
6. Redirect loop check: point it at a redirect loop. Expected: the attempt fails after 3 redirects.

## 9. Scenario G: Scan to me (User Story 7)

1. As `alice`, turn on Scan to me for `warehouse-scanners`, audience "everyone".
2. As `bob`, open **Personal settings** and choose a Scans folder (default `/Scans`).
3. From the test device, deliver a file for `bob`: `POST /ocs/v2.php/apps/service_accounts/api/v1/scan` with the device token and `person=bob`. Expected: `201`; the file is in `bob`'s Scans folder within 30 seconds (SC-010).
4. Deliver a file with the same name. Expected: a suffix is added; nothing is overwritten (FR-032).
5. Call `GET …/scan/recent?person=bob`. Expected: up to 5 items, newest first, with thumbnails.
6. Turn Scan to me off. Deliver again. Expected: `403 scan_disabled`.
7. Limit the audience to group `Ward B`, deliver for `bob` (not in the group). Expected: `403 scan_refused` with a generic message.
8. Assign the badge number `0042871` to `bob` and another to `carol`; try to give `carol` the same badge. Expected: refused as a duplicate.

## 10. Scenario H: Convert an existing shared account (User Story 8)

1. Create an ordinary account `scanner` with files, a share, a group membership, and an app password used by a test client.
2. As `admin`, convert `scanner` naming `alice` as manager.
3. Expected: files, share and group membership are unchanged; the test client still works; signing in with the former password is refused; the app password is listed as **legacy, no expiry** and can be revoked.

## 11. Checks across contexts (AGENTS.md)

- Sharing dialog and Smart Picker: search for `warehouse` as a sharer. Expected: the account appears with **Service** and its description.
- Public share pages: sharing with a service account from a public link is not offered (no new public surface in this feature).
- Account list filter "Service accounts" returns only service accounts.

## 12. Expected outcome

All scenarios A to H pass on SQLite and PostgreSQL. Each step's expected result matches the acceptance scenarios in `spec.md`. Any mismatch is a defect to be fixed before the feature is submitted, not a note to be left in the spec.
