# Quickstart: validating Service Accounts

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

How to prove the feature works on a development instance. Routes and payloads are in
[contracts/](./contracts/); tables are in [data-model.md](./data-model.md). This guide contains no
implementation code.

## Prerequisites

- A development instance of this checkout (PHP 8.3+, Node 24, SQLite or PostgreSQL) reachable at `$NC`
  (for example `http://localhost:8080`), with background jobs set to cron.
- Built front end: `npm ci && npm run build`.
- Accounts: `admin` (instance admin), `tomasz` and `aylin` (ordinary users), `delegate` (member of group
  `sa-admins`). Groups: `Warehouse Hall 3` containing `tomasz`; `Finance` not containing `tomasz`.
- A request catcher for delivery tests, for example `php -S 0.0.0.0:9000 catcher.php`, and its host name
  resolvable from the server.

```bash
export NC=http://localhost:8080
export API=$NC/ocs/v2.php/apps/service_accounts/api/v1
ocs() { curl -s -H 'OCS-APIRequest: true' -H 'Accept: application/json' "$@"; }
```

## Automated checks

```bash
# PHP unit and database tests for the app and the core changes
NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts/tests
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/ServiceAccount
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/User/SessionTest.php
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/Authentication/Token
NOCOVERAGE=0 ./autotest.sh pgsql apps/service_accounts/tests/Db   # row-lock behaviour of pairing

# Front end
npm run test -- apps/service_accounts apps/settings/src/sections/account-management
npm run lint

# Generated files stay in sync
bash build/autoloaderchecker.sh
composer run openapi
composer run cs:check
```

Expected: all green; `git status` shows no changes after the three generators.

## Scenario 1 — create an account that nobody can sign in to (Story 1)

1. In *Administration settings → Delegation*, delegate **Service accounts** to `sa-admins`.
2. As `delegate`, open *Administration settings → Service accounts*, create `warehouse-scanners` with manager
   `tomasz`.
3. Check:
   - Accounts list shows the account with a *Service* badge and under the *Service accounts* filter.
   - `tomasz` has the notification "You manage the service account Warehouse scanners".
   - Login page with `warehouse-scanners` and any password gives the same message as a made-up account name;
     so does "Forgot password".
   - `ocs -u aylin:<password> $API/accounts/warehouse-scanners` → 404.
   - Creating without an individual manager → 400 `manager_required`.
   - As `aylin`, the sharing dialog finds the account with description and badge.
   - `occ user:resetpassword warehouse-scanners` fails.

## Scenario 2 — issue, use, renew, revoke (Story 2)

1. As `tomasz`: *Personal settings → Service accounts → Warehouse scanners → New token*, name
   "CI export job". The secret is shown once; save it as `$TOKEN`.
2. `curl -u warehouse-scanners:$TOKEN -X PROPFIND $NC/remote.php/dav/files/warehouse-scanners/` → 207, and the
   token list shows last used and last address within a minute.
3. Check:
   - Requesting 400 days → 400 `lifetime_too_long`.
   - `curl -u warehouse-scanners:$TOKEN $NC/index.php/apps/files/` → 403 (no web session).
   - `ocs -u warehouse-scanners:$TOKEN -X POST $API/accounts/warehouse-scanners/tokens` → 403.
   - *Renew* moves the expiry to now + lifetime.
   - *Revoke*, then repeat step 2 → 401.
   - Create a second account managed only by `aylin`; as `tomasz`, call renew and delete on one of its token
     ids → 404 each.
4. Set a token's `expires` in `oc_authtoken` to 6 days ahead and run the expiry job
   (`occ background-job:execute <id of ExpiryNotificationJob> --force-execute`): `tomasz` gets a notification
   and an email naming the token, neither containing the secret.
5. Disable the account: every token gets 401; re-enable: they work again.

## Scenario 3 — group access (Story 3)

1. As `aylin`, share a folder with `Warehouse Hall 3`.
2. As `tomasz`, on the account page add the account to `Warehouse Hall 3`. A PROPFIND with `$TOKEN` now lists
   the folder; Activity and the audit log show the change.
3. Check: `Finance` is not offered; `POST …/access/groups` with `Finance` → 403; with `admin` → 403; as
   `admin`, adding the account to the `admin` group in the Accounts list fails.
4. Remove the group: the folder is gone from the PROPFIND.

## Scenario 4 — pairing (Story 4)

1. As `tomasz`, *Pair a device* for 2 devices; note the 6-digit `$CODE`.
2. Pair one device:

   ```bash
   ocs -X POST $API/pair -d account=warehouse-scanners -d code=$CODE -d deviceName='Dock 1'
   ```

   → 200 with a token; the token list shows "Dock 1"; `tomasz` is notified.
3. Exact device limit: send 10 correct requests in parallel
   (`seq 10 | xargs -P10 -I{} …`). Exactly 1 more succeeds (2 in total); the rest get 403 `pairing_failed`.
4. Exact wrong-try limit: create a new code, send 20 wrong codes in parallel, then the correct one → 403. The
   code shows as used up, `tomasz` is notified, *Replace* issues a new one.
5. Uniform answers: unknown account, disabled account and wrong code return byte-identical bodies and the same
   status.
6. Throttling: more than 20 attempts on one account name within an hour → 429; three typos from one address
   followed by the correct code still succeed.

## Scenario 5 — conversion (Story 5)

1. As `scanner` (ordinary local user): sign in in a browser, create two app passwords, upload a file.
2. As `admin`: `occ service-accounts:convert scanner --manager=tomasz` and confirm.
3. Check: the browser session is signed out; the login page refuses `scanner`; both app passwords still work
   over WebDAV and are listed as *legacy credentials* with an expiry at most the maximum lifetime ahead; the
   file and existing shares are still there.
4. Refusals: converting `admin`, a member of `sa-admins`, an LDAP user, or yourself → refused with the reason;
   as `delegate`, `POST $API/accounts/convert` → 403.

## Scenario 6 — rotation and delivery (Story 6)

1. As `tomasz`, set the destination to `https://127.0.0.1:9000/hook` → 400 `destination_not_allowed`; the
   catcher receives nothing.
2. As `admin`, approve the catcher's host under *Approved delivery hosts* (allow unencrypted for the test).
   As `tomasz`, set `http://<catcher host>:9000/hook` → saved; managers notified.
3. *Send test delivery* → the catcher receives the sample message; the log shows status and duration.
4. Set a token's `last_rotated` in `oc_sa_tokens` to 31 days ago, run `RotateTokensJob` then
   `DeliverSecretsJob`. The catcher receives the message of
   [contracts/delivery-message.md](./contracts/delivery-message.md); the new secret works, the old one gets
   401, and `expires` in `oc_authtoken` is unchanged.
5. Failure: make the catcher answer 500 and force another rotation. The old secret keeps working; the log
   shows the attempts. Set the pending row's `created_at` 25 hours back and run the job: the pending row is
   gone, managers are notified, the old secret still works.
6. Redirect: make the catcher answer `302 Location: http://127.0.0.1:8080/` → logged as failed
   (`redirect_refused`), no request reaches the other address.
7. Echo: make the catcher return the request body → the stored excerpt contains a placeholder instead of the
   secret.
8. Token-registered destination: `ocs -u warehouse-scanners:$TOKEN -X PUT $API/self/destination -d url=…` →
   202 pending; nothing is sent there until `tomasz` approves; `GET $API/self/delivery-log` has no
   `responseExcerpt`.

## Scenario 7 — Scan to me (Story 7)

1. As `tomasz`, turn Scan to me on for the account. As `admin`, set badge `4455` for `aylin`.
2. With a device token:

   ```bash
   ocs -u warehouse-scanners:$TOKEN -X POST $API/scan/recipient -d recipient=aylin      # display name only
   ocs -u warehouse-scanners:$TOKEN -X POST $API/scan -F recipient=badge:4455 -F file=@Referral.pdf
   ```

   → 201; `aylin` finds the file in `/Scans` and an Activity entry attributed to the service account.
3. Check:
   - Same name again → stored with a suffix.
   - `GET $API/scan/recent?recipient=aylin` lists only these scans, at most 5; with a second device token it is
     empty; `download` of an id from the first token with the second token → 404.
   - As `aylin`, point the Scans folder at `/Documents`; recent scans still shows only delivered scans.
   - Set a delivery row's `delivered_at` 16 minutes back → `download` gives 404.
   - Unknown user, opted-out user, disabled user, a service account as recipient → identical 404.
   - A `.exe` renamed to `.pdf` → 415; quota set to 1 MB and a 2 MB file → 507.
   - `filename=../../x.pdf` → stored as a plain name inside the Scans folder.
   - A token scoped to `files:files:read` + `files:files:write` only → 403 on every scan route.
   - `PROPFIND $NC/remote.php/dav/files/aylin/` with the device token → 404/403.
   - Setting badge `4455` for `tomasz` → 409 `badge_taken`.

## Scenario 8 — lifecycle and policies

- Switch *Enable service accounts* off (after the warning): tokens get 401, pairing gets 403, the jobs do
  nothing. Switch it on: tokens work again.
- Lower the maximum lifetime to 30 days: existing expiries are unchanged; a renewal is capped at 30 days.
- Delete `tomasz`: he is removed as manager; if he was the only one, `admin` and `delegate` are notified and
  tokens keep working.
- Delete the service account, then create one with the same name: no tokens, codes, destination, log entries
  or managers are inherited.
- Search the Nextcloud log, the audit log, Activity, notifications and sent mails for the secrets and codes
  used above: no match.
