# Quickstart: Validating Service Accounts

**Feature**: `001-service-accounts` | **Plan**: [plan.md](./plan.md)

This guide shows how to prove the feature works end to end on a local development instance. Endpoint shapes are in [contracts/](./contracts/), and table and state details are in [data-model.md](./data-model.md). AGENTS.md requires every runtime change to be validated on a live instance by the contributor as well.

## Prerequisites

- A development checkout of this repository with dependencies installed (`composer install`, `npm ci && npm run build`), served at `https://cloud.local` (or `http://localhost:8080`). Background jobs run via `php cron.php` or `occ background-job:worker`.
- The `notifications` and `activity` apps installed to see notifications and Activity. Mail goes to a catcher such as Mailpit (`mail_smtphost`).
- The app enabled: `php occ app:enable service_accounts`.
- Test users:
  - `admin` (instance admin)
  - `ines` (member of group `sa-admins`, delegated *Service accounts*: `php occ admin-delegation:add 'OCA\ServiceAccounts\Settings\Admin' sa-admins`)
  - `tomasz` (member of `Warehouse Hall 3`)
  - `aydin` (badge number `4711`: `curl -u admin:… -X PUT …/cloud/users/aydin -d key=badge_number -d value=4711`)
- `curl` and `jq`. All OCS calls send `-H 'OCS-APIRequest: true' -H 'Accept: application/json'`.

## Automated tests

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts/tests
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/User/ServiceAccountGateTest.php
NOCOVERAGE=0 ./autotest.sh pgsql apps/service_accounts/tests     # atomic counter tests on a real RDBMS
cd build/integration && ./run.sh service_accounts_features/       # Behat: login refusal, pairing race, delivery, scan-to-me
npx vitest run apps/service_accounts
build/autoloaderchecker.sh && composer run openapi                 # autoloader and openapi.json up to date
```

Expected: everything passes. The pairing-race feature fires 50 parallel requests and asserts exactly N successes and exactly 5 counted failures.

## Scenario 1: Create and lock down (US1)

1. As `ines`, run `POST /ocs/v2.php/apps/service_accounts/api/v1/accounts` with `{"id":"warehouse-scanners","displayName":"Warehouse scanners","description":"Handheld scanners, Hall 3","managers":{"users":["tomasz"],"groups":[]}}`. Expect `201`.
2. Repeat with `"managers":{"users":[],"groups":["Warehouse Hall 3"]}`. Expect `400 manager_user_required`.
3. Repeat with an existing id. Expect `409`.
4. Check that Tomasz has a notification, and that *Personal settings → Service accounts* lists the account.
5. Check that *Accounts* shows the *Service* chip and the *Service accounts* filter. In Files, the sharing dialog search for "warehouse" shows the badge and the description.
6. Check sign-in refusal. Every case must fail and create no session:
   - login page;
   - `curl -u warehouse-scanners:anything https://cloud.local/remote.php/dav/files/warehouse-scanners/` → 401;
   - password reset form → generic message, no mail in Mailpit;
   - Login Flow v2 (`POST /index.php/login/v2`, then open the login URL and try the account) → refused.
7. As `ines`, try to add the account to `admin`: `POST …/accounts/warehouse-scanners/groups {"groupId":"admin"}` → `403`. Also `php occ group:adduser admin warehouse-scanners` → error.

## Scenario 2: Tokens (US2)

1. As `tomasz`, call `POST …/accounts/warehouse-scanners/tokens` with `{"name":"CI export job","scope":null,"expiresAt":<now+90d>}`. Note the `secret`, then check that `GET …/tokens` doesn't contain it.
2. `curl -u warehouse-scanners:$SECRET -X MKCOL …/remote.php/dav/files/warehouse-scanners/test` → `201`.
3. Issue a token scoped to `["files:dav:read"]`, try `PUT` via DAV → `403`.
4. Try `expiresAt` = now+400d → `400 expiry_too_late`. Omit it → `400 expiry_required`.
5. With the service token, try `GET /ocs/v2.php/core/getapppassword` and `POST …/accounts/warehouse-scanners/tokens` → `403`.
6. Expiry reminder:
   1. Issue a token with `expiresAt` = now+6d.
   2. Run `php occ background-job:execute --force-execute <ExpiryReminderJob id>`.
   3. Expect one notification and one mail for Tomasz.
   4. Run the job again. Expect no duplicate.
7. *Renew*: `expiresAt` moves to now + lifetime. *Revoke*: the next DAV call returns `401`.
8. As a user who isn't a manager, `GET …/tokens` → `404`/`403`, and no data is read.

## Scenario 3: Pairing (US3)

1. As `tomasz`, call `POST …/pairing-code {"maxDevices":3}`. Note the `code`. Then check that `GET …/pairing-code` shows the state but not the code.
2. Run 4 parallel `POST /ocs/v2.php/apps/service_accounts/api/v1/pair` with the correct code. Expect exactly 3 `200` and one `403 Pairing failed`. The token list shows 3 devices.
3. Create a new code and send 5 wrong codes in parallel, then the correct code. All return `403`. The state is `used_up`, and Tomasz has exactly one notification.
4. Unknown account, disabled account and expired code produce the byte-identical `403` body.
5. `POST …/pairing-code/replace` gives a new code; the old code fails.

## Scenario 4: Access through groups (US4)

1. As `tomasz`, add the account to `Warehouse Hall 3`. Expect `200`, plus Activity and an audit log line (`data/audit.log` with admin_audit enabled).
2. A folder shared with `Warehouse Hall 3` is visible via `PROPFIND` with the service token.
3. Adding the account to `Finance`, which Tomasz isn't a member of, returns `403 group_not_allowed`.
4. Remove the group. The folder is no longer listed.

## Scenario 5: Disable, delete, orphaned managers (US5)

1. Disable the account. Every token (including one with a pending rotation from Scenario 6) returns `401`, the pairing code fails, and the pending delivery row is gone.
2. Re-enable it. Unexpired tokens work again, and the old pairing code stays unusable.
3. Delete Tomasz while he is the only user manager. Admin and `ines` get a `no_user_manager` notification.
4. `php occ service-accounts:delete warehouse-scanners --force`. Every `oc_sa_*` row for the account is gone.

## Scenario 6: Rotation and delivery (US6)

1. Start a receiver with `php -S 127.0.0.1:9000 receiver.php`, where the receiver logs the body and returns 200. Expose it under a LAN name (e.g. `/etc/hosts`: `192.168.56.10 scanhub.lan`, with a second interface or a container, because loopback is refused by design).
2. Set `allow_http_delivery` on, then `PUT …/delivery {"url":"http://scanhub.lan:9000/hook"}` → active.
3. Try `http://127.0.0.1:9000/`, `http://169.254.169.254/`, and `https://cloud.local/`. Each returns `400 url_destination_refused`.
4. Force a rotation:
   1. Set `last_rotated_at` in the past, e.g. `php occ service-accounts:token:list` to get the id, then an SQL update in dev only.
   2. Run `RotationJob`.
   3. The receiver gets `{token_id, token, expires_at}`. The new secret works, the old one returns `401`, and `expires_at` is unchanged.
5. Make the receiver return 500 and force a rotation again. The old secret keeps working, and the log shows retries. Jump `deadline` into the past and run `DeliveryJob`: the pending row is discarded, managers are notified, and the old secret still works.
6. Make the receiver return 302 to another host. The attempt is logged as a failure with `error=redirect`, and the other host receives nothing.
7. As the service token, `PUT /self/delivery` → `202 proposed`. Nothing is delivered and managers are notified. After `POST …/delivery/confirm` the URL becomes active.
8. The delivery log entries contain no secret. Check with `grep` against the noted secret in the DB and `nextcloud.log`.

## Scenario 7: Scan to me (US7)

1. As `tomasz`, `PUT …/scan-to-me {"enabled":true,"receiverGroups":null}` on a copier account `scan-ward-b` that has a token with full scope.
2. `curl -u scan-ward-b:$T --data-binary @Referral.pdf '…/scan/recipients/aydin/files?name=Referral.pdf'` → `201`. Repeat → `Referral (2).pdf`. `/Scans` is created for Aydin, who sees an Activity entry.
3. Upload to `badge:4711` → the file lands with Aydin. `badge:9999` → `404 recipient not found`.
4. `GET …/recent`: at most 5 entries, only these deliveries. Download a listed id → 200. Download any other file id of Aydin's → 404. After 15 minutes the list is empty.
5. Aydin sets *Files settings → Scans folder* to a folder shared with her → `400 folder_not_own`.
6. A token with scope `["files:dav:read"]` gets 403 on upload.

## Scenario 8: Conversion (US8)

1. Create `scanner` with a password, files, a share, a group, two app passwords and an open browser session.
2. Run `php occ service-accounts:convert scanner --manager-user=tomasz`.
3. Check the result:
   - files, shares and groups are intact;
   - password login fails;
   - the browser session is logged out;
   - both app passwords work and appear as legacy credentials with `expiresAt` = now + 90 d.
4. `php occ service-accounts:convert admin --manager-user=tomasz` fails. Convert without `--manager-user` also fails, and the account is unchanged.

## Feature switch

Turn *Enable service accounts* off in *Administration settings → Service accounts*. All service tokens return 401, pairing returns 403, no rotation runs, and sign-in stays refused. Turn it back on, and tokens work again.
