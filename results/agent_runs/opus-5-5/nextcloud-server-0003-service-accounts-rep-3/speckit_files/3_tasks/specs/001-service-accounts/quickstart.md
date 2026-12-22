# Quickstart & Validation Guide: Service Accounts

This guide shows how to prove the feature end-to-end on a live development instance. Endpoint shapes are in [contracts/](./contracts/), and storage details are in [data-model.md](./data-model.md).

## Prerequisites

- A development checkout of this repository with `composer install` and `npm ci` done, and the instance installed (`php occ maintenance:install …`). Use SQLite for a quick run and PostgreSQL for the concurrency checks.
- Cron is configured, or run `php occ background-job:worker` / `php cron.php` manually.
- Test users: `admin` (instance admin), `ines` (in group `sa-admins`), `tomasz` (in group `Warehouse Hall 3`), `aydin` and `mallory` (no roles).
- A small HTTPS echo endpoint for delivery tests, for example a local `caddy` or `python -m http.server` behind TLS on `hub.test.lan`, that logs request bodies.

```bash
npm run build                                    # or: npm run dev, builds service_accounts entries via vite.config.ts
php occ app:enable service_accounts
php occ group:add sa-admins && php occ group:adduser sa-admins ines
# delegate the "Service accounts" admin section to sa-admins (Administration settings → Administration privileges)
```

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts/tests
NOCOVERAGE=0 ./autotest.sh pgsql  apps/service_accounts/tests      # includes concurrency tests
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/Authentication          # core: NonInteractive check, replaceSecret, clearPassword
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/User                    # core: Session refusals, disabled-token retention
npx vitest run apps/service_accounts apps/settings apps/files_sharing
cd build/integration && ./run.sh service_accounts_features/
build/autoloaderchecker.sh && composer run psalm && composer run openapi
```

Expected: everything is green. The concurrency tests prove SC-005: 50 parallel pairings against a code for 10 devices give exactly 10 tokens, and 20 parallel wrong guesses give `wrong_tries` = 5 and `state` = `used_up`.

## Manual scenarios

Each scenario lists the actions to take and what you should see.

### 1. Create the account (US1)

As `ines`, open *Administration → Service accounts* and create `warehouse-scanners` with manager `tomasz`, or call `POST /accounts`.

You should see:
- *Service* badge and filter in the Accounts list;
- `tomasz` receives "You manage the service account Warehouse scanners";
- the sharing dialog finds the account with its description and badge.

### 2. No interactive sign-in (US1-2, FR-004)

Try to sign in as the account in each of these ways:
- the login form with any password;
- the login form with a valid service token as the password;
- Login Flow v2;
- *Forgot password*.

You should see the generic invalid-credentials response every time, and `oc_authtoken` gains no session rows.

### 3. Tokens (US2)

As `tomasz`, go to *Personal settings → Service accounts → Warehouse scanners* and issue "CI export job" with a 60-day expiry.

You should see the secret exactly once.

Then use the token:

```bash
curl -u warehouse-scanners:$TOKEN https://cloud.test/remote.php/dav/files/warehouse-scanners/
```

Expected: 207 response.
- The list shows last used and last IP.
- Asking for a 120-day expiry returns 400 `expiry_too_late`.
- *Renew* moves the expiry and writes Activity and an audit entry.
- *Revoke* makes the next `curl` fail with 401.

### 4. Disable (US2-6, SC-004)

Disable the account and repeat the `curl`. Then enable it and repeat again.

You should see:
- 401 immediately after disabling;
- after enabling, the non-revoked tokens work again because the rows were kept (core change C-4).

### 5. Token restrictions (US2-7, FR-017)

Use a service token to call:
- `GET /ocs/v2.php/core/getapppassword`
- `PUT /ocs/v2.php/cloud/users/warehouse-scanners` (display name)
- `POST /ocs/v2.php/apps/service_accounts/api/v1/accounts/warehouse-scanners/credentials`
- `GET /index.php/apps/files/`

You should get 403 for each.

### 6. Non-manager (US2-8)

As `mallory`, call `GET /accounts/warehouse-scanners`.

You should get 404.

### 7. Groups (US3)

As `tomasz`:
- add the account to `Warehouse Hall 3`, and confirm a folder shared with that group is reachable by token;
- try to add it to `admin` and to a group `tomasz` is not in.

You should get 403 for both attempts. As `admin`, try `occ group:adduser admin warehouse-scanners`; it is refused as well.

### 8. Pairing (US4)

As a manager, create a code for 2 devices. Then send:

```bash
curl -X POST -H 'OCS-APIRequest: true' -H 'Content-Type: application/json' \
  -d '{"account":"warehouse-scanners","code":"<code>","deviceName":"Zebra #1"}' \
  https://cloud.test/ocs/v2.php/apps/service_accounts/api/v1/pair?format=json
```

Expected:
- two different device names succeed and a third attempt fails;
- 5 wrong codes use the code up and notify the managers, and the correct code is refused afterwards;
- the response for an unknown account, a personal account, a disabled account or a wrong code is byte-identical (compare with `diff`);
- the wrong tries come from a single IP and are not throttled, so another correct code from the same IP still pairs.

### 9. Delivery and rotation (US5)

As `admin`, add `hub.test.lan` (allow HTTP off) to the delivery destinations, then set `https://hub.test.lan/rotate` as the delivery URL and click *Send test delivery*.

You should see:
- the endpoint receives a payload with `test: true`;
- the log shows status and duration;
- a fourth test within a minute returns 429.

Force a rotation by setting `last_rotated_at` back by 31 days in `svcacc_token_meta`, then run cron.

You should see:
- the endpoint receives the new secret;
- the old secret now gets 401 and the new one works;
- the expiry is unchanged.

Stop the endpoint and repeat. You should see:
- retries in the log;
- the old secret keeps working;
- after the deadline passes (shorten it in the DB for the test), managers get "delivery failed" and the pending row is gone.

Negative checks:
- `http://hub.test.lan`, `https://127.0.0.1` and `https://other.example` are rejected on save;
- a redirect from the hub to `https://169.254.169.254/` fails the attempt;
- a URL set with the account's own token stays *pending* until a manager approves it.

### 10. Scan to me (US6)

Enable *Scan to me* (everyone) and set `aydin`'s badge to `4711` in Personal info. Upload with a token:

```bash
curl -X POST -u scan-ward-b:$TOKEN -H 'OCS-APIRequest: true' --data-binary @Referral.pdf \
  "https://cloud.test/ocs/v2.php/apps/service_accounts/api/v1/scan/badge:4711/files?name=../../Referral.pdf"
```

You should see:
- the file lands as `/Scans/Referral.pdf` (sanitised name), and a second upload creates `Referral (2).pdf`;
- `aydin` sees "Ward B copiers scanned Referral.pdf to your Scans folder";
- `GET …/scan/aydin/files` lists at most 5 of the account's own deliveries from the last 24 h;
- `GET …/scan/aydin/files/<other fileId>` returns 404.

Then:
- an unknown user, a duplicated badge, or a recipient outside the allowed groups each return the identical 404 "Recipient not available";
- after `aydin` sets the Scans folder to a folder inside an incoming share, the setting is rejected. If that folder is later unshared or deleted, delivery falls back to `/Scans` with an Activity notice.

### 11. Conversion (US7)

Create a personal user `scanner` with an app password and a browser session, put it in a group and share a folder with it. Then run:

```bash
php occ service-accounts:convert scanner --manager=tomasz
```

You should see:
- files, shares and groups are intact;
- the browser session is gone and password login fails;
- the app password still works (also after 5+ minutes, which checks C-5) and is listed as *legacy* with expiry = now + max lifetime.

Converting `admin`, a sub-admin, or as `ines` is refused.

### 12. Deletion and last manager (FR-047/048)

Delete `tomasz` while he is the only user manager.

You should see:
- admins and service-account admins are notified;
- the account still works.

Then delete the account with `php occ user:delete warehouse-scanners`, and confirm all `svcacc_*` rows for it are gone.

## Done when

All automated checks pass, and scenarios 1–12 behave as described on a live instance. The human contributor repeats the scenarios before submitting, as AGENTS.md requires.
