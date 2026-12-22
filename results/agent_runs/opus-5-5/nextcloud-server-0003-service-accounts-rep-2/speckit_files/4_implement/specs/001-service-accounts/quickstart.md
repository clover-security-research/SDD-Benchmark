# Quickstart: Validating Service Accounts

**Feature**: `001-service-accounts` | **Plan**: [plan.md](./plan.md)

This guide proves the feature works end to end on a live Nextcloud development instance. It covers both the automated suites and manual checks. Endpoints and payloads are defined in [contracts/ocs-api.md](./contracts/ocs-api.md), roles in [contracts/permissions.md](./contracts/permissions.md), and core login rules in [contracts/core-auth.md](./contracts/core-auth.md).

## Prerequisites

- A development checkout of this repository on branch `001-service-accounts`, with the PHP dependencies installed (`composer install`) and the frontend built (`npm ci && npm run build`).
- A running instance (for example the repository's `Caddyfile` or the nextcloud-docker-dev setup), reachable as `$NC` (for example `http://nextcloud.local`).
- An admin user `admin`/`admin`.
- Test users and group:

  ```bash
  ./occ user:add --password-from-env tomasz      # OC_PASS=… ; manager
  ./occ user:add --password-from-env aydin       # Scan to me recipient
  ./occ user:add --password-from-env mallory     # unrelated user
  ./occ group:add "Warehouse Hall 3" && ./occ group:adduser "Warehouse Hall 3" tomasz
  ```

- `./occ app:enable service_accounts` (it is enabled by default once shipped).
- For the delivery checks: a local HTTPS receiver that logs request bodies (for example `npx http-echo-server` behind a self-signed certificate, or any request-bin on an allowed host).

## 1. Automated suites

```bash
# Core rules C1–C11 and the app unit tests
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/User/
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/Authentication/Token/
NOCOVERAGE=0 ./autotest.sh sqlite tests/Core/Controller/
NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts/tests/
NOCOVERAGE=0 ./autotest.sh pgsql apps/service_accounts/tests/   # includes the pairing concurrency test

# Behat end-to-end auth and API scenarios
cd build/integration && ./run.sh service_accounts_features/

# Frontend
npx vitest run apps/service_accounts apps/settings/src/sections/account-management apps/files/src/components/FilesAppSettings

# Static checks the repository runs in CI
composer run psalm -- apps/service_accounts
build/autoloaderchecker.sh
build/openapi-checker.sh
```

Expected result: every suite passes. The pairing concurrency test reports exactly 10 successes out of 20 parallel requests, and never more than 5 accepted wrong guesses.

## 2. Manual scenarios on the live instance

Shorthand: `ocs() { curl -s -H 'OCS-APIRequest: true' -H 'Accept: application/json' "$@"; }`, with `API=$NC/ocs/v2.php/apps/service_accounts/api/v1`.

### US1: create the account, and no interactive sign-in

1. As `admin`, create the account:

   ```bash
   ocs -u admin:admin -X POST $API/accounts -H 'Content-Type: application/json' \
     -d '{"uid":"warehouse-scanners","displayName":"Warehouse scanners","description":"Hall 3 handhelds","managers":[{"type":"user","id":"tomasz"}]}'
   ```

   Expected: 201. Then check the result in the UI:
   - *Accounts* shows the *Service* badge.
   - The *Service accounts* filter lists the account.
   - `tomasz` has the notification "You manage the service account Warehouse scanners".

2. Try every sign-in route and check each response is the same as for a wrong password:
   - the login page with any password;
   - `curl -u warehouse-scanners:anything $NC/remote.php/dav/files/warehouse-scanners/`, which returns 401;
   - Login Flow v2 (`POST $NC/index.php/login/v2`, then sign in on the returned URL).
3. Request a password reset for the account on the login page. Expected: the same confirmation as for an unknown user, and no email in the mail log.
4. Try to set a password:
   - `./occ user:resetpassword warehouse-scanners` fails;
   - `ocs -u admin:admin -X PUT $NC/ocs/v2.php/cloud/users/warehouse-scanners -d key=password -d value=Secret123!` returns 403.
5. As `mallory`, `POST $API/accounts` returns 403, and nothing is created.

### US2: tokens

1. As `tomasz`: `POST $API/accounts/warehouse-scanners/tokens {"name":"CI export job"}` returns a `token` value. Store it as `$TOK`.
2. `curl -u warehouse-scanners:$TOK -X PROPFIND $NC/remote.php/dav/files/warehouse-scanners/` returns 207.
3. `GET …/tokens` shows the name, the `scopes:null` value, createdBy `tomasz`, expiresAt ≈ now+90d, and a non-null `lastUsed` and `lastIp`.
4. Revoke the token with `DELETE …/tokens/{id}`, then repeat step 2. Expected: 401.
5. As `mallory`, `GET …/tokens` returns 404.
6. Try to mint a token from the token itself with `curl -u warehouse-scanners:$TOK -H 'OCS-APIRequest: true' $NC/ocs/v2.php/core/getapppassword`. Expected: 403.
7. Run the expiry reminder by issuing a token with `expiresAt` = now+7d+1h, then `./occ background-job:execute <ExpiryReminderJob id> --force-execute`. Expected: `tomasz` gets a notification and an email offering *Renew*.

### US3: groups

1. As `tomasz`, `POST …/groups/Warehouse%20Hall%203` returns 200. Share a folder with that group as `admin` and check that the token can see it over WebDAV.
2. `POST …/groups/admin` as `tomasz` returns 403.
3. `GET …/access` lists the group and any direct shares.

### US4: pairing

1. As `tomasz`, create a code with `POST …/pairing-code {"maxDevices":2}` and note the `code`.
2. Pair a device:

   ```bash
   ocs -X POST $API/pair -H 'Content-Type: application/json' -d '{"account":"warehouse-scanners","code":"<code>","deviceName":"Zebra MC33 #0042"}'
   ```

   Run it twice. Both return 200, and the token list shows the device names. A third run returns 403 `Pairing failed`.
3. Create a new code and send 5 wrong codes, then the right one. Expected: all six return 403, the code state is `used_up`, and `tomasz` gets a notification.
4. Send a pairing request for `nosuchaccount`, for `aydin` and for a disabled account. Expected: byte-identical 403 bodies.

### US5: disable, delete, convert

1. `POST …/disable`. Expected: every token (manual, paired) returns 401 on its next request. `POST …/enable` restores the tokens that have not expired.
2. Conversion:
   - Create user `scanner` with an app password, a file and a share.
   - Run `./occ service-accounts:convert scanner --manager=user:tomasz`.
   - Expected: the files, shares and groups are intact. The app password still works and is listed as `legacy`, with expiry now+90d. Password login fails. Existing browser sessions are logged out.
3. `./occ group:adduser admin scanner2 && ./occ service-accounts:convert scanner2 --manager=user:tomasz` exits 1.

### US6: rotation and delivery

1. As `admin`, set the policy: `PUT $API/policy {"delivery_allowlist":["scanhub.test"],"delivery_allow_http":false}`.
2. As `tomasz`, set the URL with `PUT …/delivery {"url":"https://scanhub.test/hook"}`. Saving `https://127.0.0.1/` or `http://scanhub.test/` returns 400.
3. Click *Send test delivery*. Expected: the receiver gets the test payload with no real secret, and the log shows the status and duration.
4. Enroll a paired token, set its `last_rotated_at` back 31 days in a test database, and run `RotationJob`. Expected:
   - the receiver gets `{token_id, token, expires_at}`, with the same `expires_at` as before;
   - the new secret works;
   - the old secret returns 401 after the 2xx.
5. Stop the receiver and repeat step 4. Expected: the old and new secrets both work during the window. After the window, which can be simulated by moving `previous_valid_until` back, only the new secret works, managers are notified and Activity shows "delivery failed for 24 h".
6. Make the receiver answer `302 Location: https://other.test/`. Expected: the attempt is logged as failed with `redirect to other origin`.

### US7: Scan to me

1. As `tomasz`, turn on Scan to me with `PUT …/scan-to-me {"enabled":true,"recipientGroups":null}` and issue a token `$SCAN` with scopes `["service_accounts:scan"]`.
2. Upload a file:

   ```bash
   curl -u warehouse-scanners:$SCAN -H 'OCS-APIRequest: true' -F file=@Referral.pdf $API/scan/aydin/files
   ```

   Expected: 201. `aydin` has `/Scans/Referral.pdf`, and Activity says "Warehouse scanners scanned Referral.pdf to your Scans folder". A second upload is stored as `Referral (2).pdf`.
3. `GET …/scan/aydin/recent` returns only those files, at most 5. Put an unrelated file into `aydin`'s Scans folder: it is not listed, and `GET …/files/<its id>` returns 404.
4. As `admin`, set a badge with `PUT $API/badges/aydin {"badge":"4711"}`. Then `POST …/scan/badge%3A4711/files` delivers to `aydin`. Setting `4711` for another user returns 409.
5. Target `mallory` after restricting recipients to a group `mallory` is not in, target a disabled user, and target `warehouse-scanners` itself. Expected: all return the same 404 "Recipient not available".
6. Upload with the name `../../etc/passwd`. Expected: the file is stored with a sanitised name inside the Scans folder.

### US8: policies

1. Lower `max_token_lifetime_days` to 30. Expected: after `ShortenLifetimesJob` runs, no token of the account expires later than now+30d.
2. Set `enabled=false`. Expected: `$API/accounts` returns 404, and tokens return 401. With `keep_tokens_when_disabled=true` the tokens work again, and the login page still refuses.

## 3. Sign-off checklist for the contributor

- [ ] Every scenario above was run on a live instance by the human contributor, not only by an agent.
- [ ] No token secret or pairing code appears in `nextcloud.log` or the audit log (`grep` for the values used).
- [ ] `openapi.json` is regenerated, and `build/autoloaderchecker.sh` passes.
