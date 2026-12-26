# Quickstart: validate Service Accounts

Shows that the feature works end to end. Request and response details are in [contracts/](contracts/README.md), rules in [data-model.md](data-model.md).

## Prerequisites

- PHP 8.3 with the extensions from `composer.json`, Node 24, `git submodule update --init` (for `3rdparty`).
- An installed development instance with background jobs run by hand (`php cron.php` or `occ background-job:execute`).
- PostgreSQL for the parallel tests. SQLite puts writes in order anyway and cannot show the races.
- Accounts: `admin`; `ines` in group `sa-admins`, to which *Service accounts* is delegated; `tomasz` in `hall3`; `mallory` in no group; `aydin` with quota and one earlier login.

```bash
npm ci && npm run build
composer serve                                   # http://localhost:8080
occ app:enable service_accounts
occ admin-delegation:add 'OCA\ServiceAccounts\Settings\Admin' sa-admins
export API=http://localhost:8080/ocs/v2.php/apps/service_accounts/api/v1
alias nc='curl -s -H "OCS-APIRequest: true" -H "Accept: application/json" -H "Content-Type: application/json"'
```

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts/tests
NOCOVERAGE=0 ./autotest.sh pgsql  apps/service_accounts/tests
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/Authentication/Token
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/User
(cd build/integration && ./run.sh service_accounts_features)
npm run test -- apps/service_accounts
npx playwright test tests/playwright/e2e/service_accounts
composer cs:check && composer psalm && composer openapi && bash build/autoloaderchecker.sh
```

All pass. The last line leaves no changed files.

## Scenarios

### 1. Account without interactive access (User Story 1)

1. As `ines`, `POST $API/accounts` for `warehouse-scanners` with manager `tomasz`. Expected: `201`, badge *Service* in the Accounts list, notification for Tomasz.
2. Same without an individual manager: `400 individual_manager_required`.
3. Sign in on the login page, ask for a password reset, and start a login flow with the account name: same answers as for a wrong password.
4. `occ user:resetpassword warehouse-scanners`: refused.
5. As `mallory`, `GET $API/accounts/warehouse-scanners`: `404`.

### 2. Tokens (User Story 2)

1. As `tomasz`, issue a token, then `nc -u warehouse-scanners:$TOKEN $API/self`: account and token details. The list shows last use and address.
2. `lifetimeDays: 120`: `400 lifetime_too_long`, maximum 90.
3. `curl -u warehouse-scanners:$TOKEN http://localhost:8080/index.php/apps/files/`: `403`.
4. `POST /ocs/v2.php/core/apppassword/rotate` with the token: new secret works, old one `401`, expiry unchanged.
5. Issue a token *with* the service token: `404`.
6. Revoke: the next request gives `401`. Repeat on a second web server sharing the database, directly after revoking.
7. Issue two tokens, disable the account: both refused, also for a client that keeps cookies. Enable: both work again.

### 3. Pairing (User Story 3)

1. Code for two devices, pair twice: two tokens with device names. A third try: `403 pairing_failed`.
2. Code for 10 devices, 30 parallel correct requests: exactly 10 succeed.
3. New code, 20 parallel wrong tries, then the right code: `403`. `wrong_tries` is 5, managers are notified once.
4. Compare unknown account, personal account, disabled account, no code and wrong code: same status, same body, similar time.
5. 50 devices from one address with 4 wrong tries spread over two codes: all are paired, and web sign-in from this address is not delayed.

### 4. Groups (User Story 4)

1. As `tomasz`, add the account to `hall3`: a folder shared with `hall3` is reachable over WebDAV. Remove it: no longer reachable.
2. Direct request for a group he is not in: `403`. For `admin` or `sa-admins`, also as `admin`: `409 group_has_admin_rights`.
3. Delegate a settings section to `hall3` while the account is a member: refused.

### 5. Delivery (User Story 5)

Use a small HTTPS receiver with a certificate known to the instance, or an approved HTTP one.

1. `http://127.0.0.1:9000`, `http://169.254.169.254` and the instance's own address: refused, even after approving the host.
2. A private address: refused. After approval by `admin`: accepted.
3. Test delivery: sample data arrives, log shows result and duration.
4. Make one token's secret 30 days old in the database, run `DeliveryJob`: the new secret arrives and works, the old one gives `401`, expiry unchanged.
5. Receiver off, run again: both the old secret and the scheduled retry remain. Receiver on: same `deliveryId` and `secret`.
6. Receiver answers `307` to an address that is not approved: `redirect_refused`, nothing arrives there.
7. A host name that resolves to a public address when saved and to an internal one later: `destination_refused`.
8. Search the database, `nextcloud.log` and `audit.log` for each secret: no hit.

### 6. Scan to me (User Story 6)

1. Switch it on, deliver a PDF for `aydin`: file in `/Scans`, owned by her, Activity names the account, answer has her display name.
2. Deliver the same name again: second file, first one unchanged.
3. Choose `/Documents/Referrals` with other files: list, preview and content only for the current visit.
4. New visit for the same person: list empty. Other token with the known visit ID: `404`.
5. File names `../../x.pdf` and `a/b.pdf`: `400`. A person over quota: `422`, no leftover file.
6. Unknown person, person outside the allowed groups, disabled person: same `404`.
7. `aydin` sets a badge number for herself: `403`.

### 7. Conversion (User Story 7)

1. `scanner` with files, shares, two app passwords, an open browser session, a passkey, TOTP and an authorised OAuth2 app.
2. `occ service-accounts:convert scanner --manager=tomasz --dry-run`, then with `--yes`.
3. Both app passwords still work without a new sign-in and have an expiry of at most 90 days. The browser session, passkey and OAuth2 token are refused.
4. `admin`, a delegated admin, a group administrator and an LDAP account: refused with a reason, and nothing changed.

### 8. Governance (User Story 8)

1. Delete `tomasz`: account marked as unmanaged, `admin` and `ines` notified once, his unused code cancelled.
2. Lower the maximum lifetime to 30 days: preview shows the number of tokens, no expiry later than 30 days from now.
3. `occ app:disable service_accounts`: all tokens refused, and sign-in still not possible. Enable again: tokens work.
4. Delete the account as `ines`: `403`. As `admin`: no rows left in `svcacc_*`, `authtoken` and `authtoken_pending` for it.

## Timing checks

- 140 due rotations with a fast receiver finish within two hours of normal background jobs (SC-010).
- 95 of 100 uploads of 20 MB are listed for the device within 10 seconds after the upload (SC-011).
