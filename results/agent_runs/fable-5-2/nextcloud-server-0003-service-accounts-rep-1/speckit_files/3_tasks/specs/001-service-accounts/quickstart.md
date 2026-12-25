# Quickstart: Validating Service Accounts

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Contracts**: [contracts/](./contracts/) | **Data model**: [data-model.md](./data-model.md)

How to prove the feature works on a development instance. It is a run and validation guide; implementation steps belong in `tasks.md`.

## Prerequisites

- A working checkout of this repository with PHP, Composer and Node set up as for normal server development, and an installed instance (SQLite is enough; use PostgreSQL for the concurrency scenario).
- Background jobs set to *cron*, and `php cron.php` runnable by hand.
- A mail catcher configured as the instance's mail server (for the expiry reminder).
- `curl` and `jq`.

Shell variables used below:

```bash
NC=http://localhost:8080            # instance address
API=$NC/ocs/v2.php/apps/service_accounts/api/v1
H='-H OCS-APIRequest:true -H Accept:application/json'
```

## Setup

```bash
php occ user:add --password-from-env anna      # OC_PASS=… ; a manager
php occ user:add --password-from-env ben       # an ordinary person
php occ group:add "Warehouse Hall 3" && php occ group:adduser "Warehouse Hall 3" anna
php occ group:add HR
npm ci && npm run build                        # frontend assets
```

## Automated checks

```bash
# Core guards (password, sessions, token minting, groups)
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/User
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/Authentication
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/Group

# The app
NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts/tests
NOCOVERAGE=0 ./autotest.sh pgsql  apps/service_accounts/tests   # includes pairing concurrency

# Touched apps
NOCOVERAGE=0 ./autotest.sh sqlite apps/provisioning_api/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/settings/tests
NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests

# Frontend unit tests and end-to-end flows
npm run test
npx playwright test tests/playwright/e2e/service_accounts

# Repository checks
bash build/autoloaderchecker.sh
bash build/openapi-checker.sh
composer run psalm
composer run cs:check && npm run lint
```

Expected: all green, and no diff left by the two checker scripts.

## Manual scenarios

Each scenario names the user story it validates. Request and response shapes are in the contracts.

### 1. Create an account; no interactive sign-in (US1)

1. As admin open **Accounts → New service account**, name `warehouse-scanners`, manager `anna`.
2. Expected: listed under the **Service** filter with a *Service* badge and `anna` as manager; `anna` has a notification and sees the account under **Personal settings → Service accounts**.
3. Try to sign in as `warehouse-scanners` on the login page with any password, request a password reset for it, and run `php occ user:resetpassword warehouse-scanners`.
   Expected: the login page shows the ordinary wrong-login message, the reset page shows its ordinary neutral message and sends no mail, occ refuses.
4. As `ben`: `curl -u ben:… $H $API/accounts/warehouse-scanners` → `404`.
5. Create a second account with the name `anna` → refused (`409`).

### 2. Tokens (US2)

1. As `anna` open the account page, **Issue token**, name `ci`, default scope, 30 days. Copy the value (`TOKEN`).
2. `curl -u warehouse-scanners:$TOKEN -X PROPFIND $NC/remote.php/dav/files/warehouse-scanners/` → `207`.
3. Use the token on the login page as password → refused. `curl -u warehouse-scanners:$TOKEN $H $NC/ocs/v2.php/core/getapppassword` → `403`.
4. `curl -u warehouse-scanners:$TOKEN $H $API/accounts` → `403` (a service credential cannot manage).
5. Rotate: `curl -u warehouse-scanners:$TOKEN $H -X POST $NC/ocs/v2.php/core/apppassword/rotate` → new value; the old one now gets `401`; the expiry shown on the account page is unchanged.
6. Set **Maximum token lifetime** to 7 days in **Administration → Service accounts**. Expected: the token's expiry is now at most 7 days away. Run `php cron.php` → `anna` gets a notification and an email naming the token and date, without the value.
7. **Renew** → expiry moves to now + lifetime (capped). **Revoke** → next request `401`, token gone from the list.
8. **Disable account** as admin → every token `401`. As `anna` try **Enable** → refused. Enable as admin → tokens work again.

### 3. Pairing (US3)

1. As `anna`: **Pair a device**, 2 devices. Note the code (`CODE`).
2. `curl $H -H 'Content-Type: application/json' -d '{"account":"warehouse-scanners","code":"'$CODE'","deviceName":"Copier A"}' $API/pair` → `200` with a token. Repeat with `Copier B` → `200`. A third time → `403 {"message":"Pairing failed"}`.
3. Both tokens are listed with their device names.
4. Create a new code, submit five wrong codes, then the right one → all six answers are the same `403`; the page shows the code as used up; `anna` has a notification. **Replace** creates a new code with the same settings.
5. Submit for an unknown account and for `ben` → same `403`, same body.
6. Concurrency (PostgreSQL): create a code for 3 devices and send 100 correct submissions in parallel (`seq 100 | xargs -P 100 -I{} curl …`). Expected: exactly 3 tokens. Repeat with a fresh code and 100 wrong submissions; expected: `failed` is 5 and the code is used up.

### 4. Access (US4)

1. As `anna`: **Access → Add to group** offers *Warehouse Hall 3*, not *HR*, not *admin*. Add it.
2. As `ben` share a folder with *Warehouse Hall 3* → reachable with the account's token.
3. `curl -u anna:… $H -X POST -d groupId=HR $API/accounts/warehouse-scanners/groups` → `403`. As admin: `php occ group:adduser admin warehouse-scanners` → refused.
4. As `ben` search for `warehouse` in the sharing dialog → the account appears with display name, description and *Service* badge.

### 5. Scan to me (US5)

1. As `anna` turn on **Scan to me** for the account and issue a token with *May use Scan to me* (`SCAN`); keep the token from scenario 2 as `PLAIN`.
2. As admin set badge number `10482` for `ben`. Put an unrelated PDF into `ben`'s `/Scans`.
3. `curl -u warehouse-scanners:$SCAN $H "$API/scan/recipient?recipientType=badge&recipient=10482"` → `ben`'s display name only.
4. Upload: `curl -u warehouse-scanners:$SCAN $H --data-binary @scan.pdf "$API/scan/files?recipientType=username&recipient=ben&fileName=../../scan.pdf"` → `201`; the file is directly in `ben`'s `/Scans` as `scan.pdf`; `ben`'s Activity names the service account and the file.
5. `…/scan/recent?…recipient=ben` → only the file just uploaded, not the unrelated PDF. Download and preview work for its `id`; any other id → `404`.
6. With `PLAIN` every `/scan/…` route → `403`.
7. Upload a `.pdf` whose content is a ZIP → `415`. Upload above the size limit → `413`. Set `ben`'s quota to 1 MB and upload 2 MB → `507`; nothing is written.
8. As `ben` opt out in **Files settings → Scans** → lookup and upload get `404 Recipient not available`, the same as for a non-existent user.
9. As `ben` try to choose a folder shared to him by someone else as Scans folder → refused.

### 6. Rotation and delivery (US6)

1. Start a receiver that logs request bodies, for example on `https://hub.example.test` (public) and on `http://127.0.0.1:9000` (local).
2. As `anna` set the local address → refused. As admin add `http / 127.0.0.1 / 9000` to **Approved delivery destinations**; as `anna` set it again → saved; all managers are notified.
3. **Send test delivery** → the receiver gets the test message; the log shows status and duration.
4. With a token: `curl -u warehouse-scanners:$TOKEN $H -X PUT -d url=https://other.example.test/x $API/self/delivery` → `202`; the page shows a pending request; deliveries still go to the confirmed address until `anna` confirms.
5. Make a token due for rotation (set `last_rotated_at` back 31 days in `oc_svcacct_tokens`), run `php cron.php` twice. Expected: receiver gets `token.rotated`; old and new value both work; after a request with the new value the old one gets `401`.
6. Stop the receiver, make another token due, run cron: log shows failed attempts; the old value keeps working. Make the receiver answer `302` → logged as failed, the redirect target is never contacted.
7. Make the receiver echo the request body → the log excerpt shows `[removed]` instead of the token.

### 7. Conversion (US7)

1. Create `scanner` with a password, a file, membership in *Warehouse Hall 3*, a browser session and an app password.
2. `php occ service-account:convert scanner --manager=anna` and confirm.
3. Expected: the browser session is signed out; the password no longer works; file and group remain; the app password still works and is listed as *legacy* with an expiry of today plus the maximum lifetime.
4. `php occ service-account:convert admin --manager=anna` → refused with the reason. A service-account admin who is not an instance admin calling `POST $API/accounts/convert` → `403`.

### 8. No secrets leak (SC-014)

After the scenarios above, search `data/nextcloud.log`, `data/audit.log`, the mail catcher, the notifications and activity tables and `oc_svcacct_delivery_log` for every token value and pairing code used. Expected: no match.
