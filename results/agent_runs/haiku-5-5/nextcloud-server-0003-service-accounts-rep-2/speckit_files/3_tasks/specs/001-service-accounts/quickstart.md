# Quickstart: Validate Service Accounts

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Contracts**: [device-api.md](contracts/device-api.md), [management-api.md](contracts/management-api.md)

This guide runs the feature end to end on a live instance and states the expected result of each step. It does not restate the design. Endpoints and fields are in the contracts.

## Prerequisites

- A Nextcloud 36 development instance from this repository, with the database set to SQLite for quick runs and PostgreSQL for the migration check.
- Node 24 and npm 11 (`package.json`), PHP 8.3 (`composer.json`).
- Users: `admin`, `alice` (manager candidate), `bob` (ordinary user), and a group `scanning`.
- A test HTTP endpoint that accepts POST and records the body (for delivery). A local listener such as `python3 -m http.server` is enough, as long as delivery to private addresses is turned on.
- A test scanner client: `curl` is enough for the device API.

## Setup

```bash
# from the repository root
php occ app:enable service_accounts
php occ app:list | grep service_accounts
```

Expected: the app is listed as enabled.

Create the test users if they do not exist:

```bash
php occ user:add --display-name="Alice" alice
php occ user:add --display-name="Bob" bob
php occ group:add scanning
php occ group:adduser scanning alice
```

## Scenario 1: Create a service account (US1)

1. Sign in as `admin`. Open Administration settings, *Service accounts*.
2. Confirm the section is on by default (FR-036).
3. In the account list, create `copier-lobby` with display name "Lobby copier", description "Front desk scanner", and manager `alice`.

Expected:
- The account appears with a *Service* marker and a filter that shows only service accounts (FR-003).
- `alice` gets a notification that she manages the account (FR-005).
- Signing in as `copier-lobby` with any password fails (FR-002).
- Creating an account with no user manager is refused with a message that a user manager is required (US1 scenario 5).

Check the audit log for the creation entry (`admin_audit`, FR-038).

## Scenario 2: Issue, use, renew and revoke a token (US2)

1. Sign in as `alice`, open *Personal settings*, *Service accounts*, and choose `copier-lobby`.
2. Create a token `front-desk`, with a 30-day expiry.
3. Copy the token. It is shown once (FR-008).
4. Call the device API:

```bash
curl -s -u "copier-lobby:<token>" \
  -H "OCS-APIRequest: true" \
  "http://<host>/ocs/v2.php/apps/service_accounts/api/v1/me"
```

Expected: `200` with the account name and the token's expiry.

5. Refresh the token list. Expected: `lastUsed` and `lastIp` are set (FR-009).
6. Renew the token. Expected: its expiry moves to now plus its lifetime (FR-010).
7. Revoke the token. Repeat the call from step 4. Expected: `401` (FR-010).

## Scenario 3: Disable the account (US2, FR-033)

1. Issue two tokens for `copier-lobby`.
2. Disable the account as `admin`.
3. Call `/me` with each token.

Expected: both calls return `401` on their next use (SC-003). Repeat after the cache has been warm to confirm the refusal does not depend on cache expiry.

## Scenario 4: Pair a device with a code (US3)

1. As `alice`, create a pairing code for one device.
2. Pair a device:

```bash
curl -s -H "OCS-APIRequest: true" -H "Content-Type: application/json" \
  -d '{"account":"copier-lobby","code":"<code>","deviceName":"Lobby scanner"}' \
  "http://<host>/ocs/v2.php/apps/service_accounts/api/v1/pair"
```

Expected: `200` with a token. The token appears in `alice`'s list with device name "Lobby scanner" (FR-014).

3. Pair a second device with the same code. Expected: `403` (capacity reached).
4. Create a new code. Enter five wrong codes against it. Expected: the sixth attempt with the right code is refused, the code is `used_up`, and `alice` is notified (FR-015, SC-006).
5. Replace the used-up code in one action. Expected: a new code is issued (FR-016).

For the concurrency check (FR-017, SC-005), send 20 simultaneous pairing requests with one code of capacity 1. Expected: exactly one `200`.

## Scenario 5: Groups and sharing (US4)

1. As `alice`, share a folder with group `scanning` from the owner account.
2. Add `copier-lobby` to group `scanning` through the group picker in the manager view.
3. As the service account, list the shared folder through WebDAV (the device token as the Basic password).

Expected: the folder is listed (FR-004).

4. Remove the group. Expected: access ends.
5. As `bob` (not a manager), try to change the groups of `copier-lobby`. Expected: refused (FR-006).

## Scenario 6: Delivery and rotation (US5)

1. As `alice`, set a delivery address to the test listener.
2. Use the test delivery action. Expected: the listener receives a sample payload, and the log entry appears with status, duration and the first 4 KB of the response (FR-022, FR-023).
3. Stop the listener. Trigger a rotation (from the admin tools or by waiting for the job). Expected: the old token still works (FR-021).
4. Start the listener. Wait up to five minutes. Expected: the new token is delivered, and the old token stops working (SC-007).
5. Confirm retries: with the listener stopped for longer than the retry period in a test setup, expected: managers are notified at 24 hours (FR-025).
6. As the integration, call the existing rotation endpoint with the token. Expected: a new token and a new lifetime (FR-011).

## Scenario 7: Scan to me (US6)

1. As `alice`, enable *Scan to me* for `copier-lobby`, scope *everyone*.
2. As `bob`, set a badge number in profile (private by default, FR-029), and choose a Scans folder in Files settings (FR-028).
3. Upload a scan:

```bash
curl -s -u "copier-lobby:<token>" -H "OCS-APIRequest: true" \
  -F "person=bob" -F "file=@sample.pdf" \
  "http://<host>/ocs/v2.php/apps/service_accounts/api/v1/scans"
```

Expected: `201`. The file is in `bob`'s Scans folder and in Activity against the service account (FR-031).

4. List `bob`'s scans and download the first one. Expected: five or fewer items with previews, and the file is returned (FR-027).
5. Repeat with a person outside the allowed group (scope *groups*). Expected: `403`, and no file is written (SC-010).
6. Upload with an unknown person and with a badge shared by two profiles. Expected: `404` and `409`, with no file written (FR-030).

## Scenario 8: Convert an existing account (US7)

1. Create an account `scanner` with a file, a share and an app password.
2. As `admin`, convert it with manager `alice` (account list, or `occ service-accounts:convert scanner --manager=alice`).

Expected:
- The file, the share and the app password still work (FR-037).
- Signing in with the old password fails.
- The conversion is in the audit log.

3. Try converting an LDAP account. Expected: refused.

## Automated checks

```bash
# Unit tests for the new app (per AGENTS.md)
NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts
NOCOVERAGE=0 ./autotest.sh pgsql apps/service_accounts

# Autoloader after adding PHP classes (AGENTS.md)
build/autoloaderchecker.sh

# Frontend
npm run lint
npm run test
```

Expected: all pass. Behat features in `build/integration/` and Playwright specs in `tests/playwright/` are run as described in their READMEs.

## Reporting

Record each scenario's result in the pull request description (AGENTS.md requires validation on a live instance). Note the Nextcloud version and database used.
