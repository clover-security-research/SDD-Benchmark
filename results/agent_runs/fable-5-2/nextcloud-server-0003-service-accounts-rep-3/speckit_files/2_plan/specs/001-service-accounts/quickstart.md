# Quickstart: validating Service Accounts end to end

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

A run guide for a developer instance. Request and response shapes are in [contracts/](./contracts/); tables and rules are in [data-model.md](./data-model.md).

## Prerequisites

- A development instance of this checkout (Nextcloud 36 dev, PHP 8.3), installed with SQLite or PostgreSQL, reachable as `$NC` (for example `http://localhost:8080`).
- Background jobs set to cron, so jobs can be run on demand with `php cron.php`.
- Frontend built: `npm ci && npm run build`.
- Users: `admin` (instance admin), `tomasz`, `aydin`, `eve`. Groups: `Warehouse Hall 3` (tomasz), `Finance` (nobody of the above), `Ward B staff` (aydin).
- A test receiver for delivery that prints requests and can be told which status to answer, reachable under a public HTTPS name, and a second one on a private address (for example `http://127.0.0.1:8099/hook`).

```bash
php occ app:enable service_accounts
php occ user:add --password-from-env tomasz   # repeat for aydin, eve
php occ group:add "Warehouse Hall 3" && php occ group:adduser "Warehouse Hall 3" tomasz
```

## Automated checks

```bash
# PHP unit and DB tests of the app and of the touched core classes
NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts/tests
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/User
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/Authentication
NOCOVERAGE=0 ./autotest.sh pgsql apps/service_accounts/tests/Service/PairingServiceTest.php   # row-lock behaviour on a real database

# Static checks
composer run cs:check && composer run psalm && composer run openapi
build/autoloaderchecker.sh

# Frontend
npm run lint && npm run test
npm run playwright -- tests/playwright/e2e/service_accounts
```

Expected: all green; `composer run openapi` leaves no diff.

## Scenario 1 — Create, and no way to sign in (Stories 1, 9)

1. As `admin`: *Administration settings → Service accounts → New*. Create `warehouse-scanners`, display name "Warehouse scanners", a description, manager `tomasz`.
2. Expected: listed with a *Service* badge in *Accounts*; the *Service* filter shows it with its manager; `tomasz` has the notification "You manage the service account Warehouse scanners" and sees it under *Personal settings → Service accounts*.
3. Try to create one with only a group as manager → rejected: at least one user must be a manager.
4. Sign-in refusals, each compared with the answer for an account name that does not exist — they must be identical:
   - login page with any password;
   - password reset for `warehouse-scanners`;
   - `curl -u warehouse-scanners:anything $NC/ocs/v2.php/cloud/user -H 'OCS-APIRequest: true'` → `401`.
5. `php occ user:resetpassword warehouse-scanners` → refused. Setting a password from *Accounts* → not offered; the provisioning API call → refused.
6. As `eve`: `GET /accounts` → empty list; `GET /accounts/warehouse-scanners` → `404`; `POST /accounts` → `404`.

## Scenario 2 — Tokens (Story 2)

1. As `tomasz` on the account page: *New token* "CI export job", default scope. Password confirmation is asked. The secret is shown once; keep it as `$T`.
2. `curl -u warehouse-scanners:$T $NC/remote.php/dav/files/warehouse-scanners/ -X PROPFIND` → `207`. The token list shows last used and last IP after about a minute.
3. Ask for 400 days → capped at 90 and the page says so.
4. With `$T`: `POST /accounts/warehouse-scanners/tokens` → `404` (tokens cannot manage). Type `$T` as the password on the login page → refused like a wrong password.
5. `POST /ocs/v2.php/core/apppassword/rotate` with `$T` → new secret; the old one gets `401`; *Expires at* is unchanged.
6. *Renew* → expiry is now + 90 days, secret still works. *Revoke* → next request `401`, gone from the list.
7. Expiry: set the token's expiry into the past (test helper or database), request → `401`; it stays listed as *expired* with *Renew*.
8. Reminder: set an expiry 6 days ahead, run `php cron.php` → `tomasz` gets a notification and an email naming the token and date. Run again → no second reminder.
9. Create a second account managed by `admin` only. As `tomasz`, call renew and revoke with that account's token id under both account paths → `404` each time.

## Scenario 3 — Access (Story 3)

1. As `tomasz`: *Access* lists shares and groups; *Add to group* offers `Warehouse Hall 3` and not `Finance` or `admin`.
2. Add `Warehouse Hall 3`. Share a folder with that group as another member → reachable with a token of the account.
3. `POST /accounts/warehouse-scanners/groups` with `Finance` and with `admin` → `403`.
4. As any user in the Files sharing dialog, search "Warehouse" → the account appears with description and *Service* badge and can be shared with.

## Scenario 4 — Pairing (Story 4)

1. As `tomasz`: *Pair a device*, 2 devices → a 6-digit code, printable, valid 7 days.
2. Pair twice (`POST /pair`, see [device-api.md](./contracts/device-api.md)) with names "Zebra MC33 #0042" and "#0043" → two tokens, both listed with their device names.
3. A third attempt with the right code → `403 Pairing failed`.
4. New code; send 5 wrong codes → the 6th request with the right code is refused; `tomasz` is notified; *Replace* creates a new code with the same settings.
5. Compare the responses for: unknown account, account without a code, disabled account, wrong code → identical status and body.
6. Concurrency: new code for 3 devices; send 100 parallel requests, 60 right and 40 wrong:

   ```bash
   seq 100 | xargs -P 100 -I{} sh -c 'curl -s -o /dev/null -w "%{http_code}\n" -H "OCS-APIRequest: true" -H "Content-Type: application/json" \
     -d "{\"account\":\"warehouse-scanners\",\"code\":\"$( [ $(( {} % 5 )) -lt 3 ] && echo $CODE || echo 000000 )\",\"deviceName\":\"dev-{}\"}" \
     $NC/ocs/v2.php/apps/service_accounts/api/v1/pair' | sort | uniq -c
   ```

   Expected: at most 3 answers `200`, at most 3 new tokens in the list, and the code's wrong-try count never above 5. Run on PostgreSQL as well as SQLite.

## Scenario 5 — Disable and delete (Story 5)

1. With three tokens and an active code, `tomasz` disables the account → every token gets `401` within a minute and pairing is refused.
2. `tomasz` re-enables → unexpired tokens work again (none was deleted).
3. `admin` disables → `tomasz` cannot re-enable (`403`).
4. `admin` deletes the account → tokens, codes, delivery setting, log and manager rows are gone (check the eight `oc_svcacct_*` tables).
5. Create an account managed only by a throwaway user, delete that user → `admin` is notified that the account has no individual manager.

## Scenario 6 — Conversion (Story 6)

1. Create a personal account `scanner` with a password, sign in in a browser, create two app passwords, add it to a group, share a folder with it.
2. `php occ service-account:convert scanner` → fails, nothing changed. `--dry-run --manager=tomasz` → prints groups and app-password count.
3. `php occ service-account:convert scanner --manager=tomasz`.
4. Expected: the browser session is ended; sign-in is refused; both app passwords still work **after waiting more than 5 minutes**; they are listed as *carried over* with an expiry of today + 90 days and can be renewed and revoked; files, shares and groups are unchanged.
5. Converting `admin`, a group admin, or as a service-account admin who is not an instance admin → refused with the reason.

## Scenario 7 — Rotation and delivery (Story 7)

1. As `tomasz`, set the public HTTPS receiver as delivery URL → accepted; other managers are notified.
2. Set `http://127.0.0.1:8099/hook` → refused, an administrator must approve. As `admin` add `127.0.0.1:8099` to the approved destinations → now accepted.
3. *Send test delivery* → the receiver gets `"test": true` and no real secret; the log shows status, duration and excerpt.
4. Make a token due (set its last rotation 31 days back), run `php cron.php` until the rotation and delivery jobs have run → receiver gets the payload; the new secret works, the old one gets `401`; *Expires at* unchanged.
5. Receiver answers `500`: after the job the old secret still works; the log has a failed entry. Move the pending row's creation time back 25 hours and run cron → pending secret gone, `tomasz` notified, old secret still valid.
6. Receiver answers `302` to `http://169.254.169.254/` → attempt logged as failed, nothing sent there.
7. Receiver echoes the request body → the log excerpt shows the secret masked.
8. With a token: `POST /self/delivery-url` → `202 pending`; managers are notified; nothing is sent to it and the confirmed URL is unchanged until `tomasz` confirms.
9. As `admin` turn delivery off → setting a URL is refused and a due token is not rotated.

## Scenario 8 — Scan to me (Story 8)

1. Create a service account `scan-ward-b` ("Ward B copiers") managed by `tomasz`. As `tomasz` turn on Scan to me for it, *Everyone*. Issue a token and keep it as `$T`.
2. Upload:

   ```bash
   curl -u scan-ward-b:$T -H 'OCS-APIRequest: true' -H 'Content-Type: application/pdf' --data-binary @sample.pdf \
     "$NC/ocs/v2.php/apps/service_accounts/api/v1/scan?recipient=aydin&filename=Referral_2027-01-20.pdf&format=json"
   ```

   Expected: `201` with `recipientDisplayName`; the file is in `aydin`'s `/Scans` (created on first delivery); her Activity shows the scan entry.
3. Upload the same name again → stored with a suffix, the first file untouched.
4. `POST /scan/recent` for `aydin` → the two scans with thumbnails; `GET /scan/{id}/download` returns the file and adds an Activity entry.
5. Put another PDF into `aydin`'s Scans folder by hand; deliver one with a second token. With `$T`: neither is listed, and the second token's record id → `404`.
6. Move a record's time back 31 minutes → not listed, download `404`.
7. Refusals with the generic `404`: recipient `nobody`, a disabled user, another service account, Scan to me off, and (after limiting to `Ward B staff`) `eve`.
8. Upload a `.pdf` whose content is a ZIP → `415`; a file over the size limit → `413`; with `aydin`'s quota set to 1 MB a 2 MB scan → `507`. Nothing is written in any of the three.
9. As `aydin` set the Scans folder to `/Documents/Referrals` → the next scan lands there. Choosing a folder shared with her or on external storage → refused.
10. Badge: as `aydin` set badge number `40123`; upload with `badge=40123` → delivered to her. `eve` tries to save `40123` → refused. `badge=99999` → generic `404`.
11. Issue a token scoped to Scan to me only: uploads work; `PROPFIND` on its own files and on `aydin`'s files → refused.

## Scenario 9 — Policies and audit (Story 9)

1. Lower the maximum lifetime to 30 days → a new token is limited to 30 days and existing later expiries are shortened; the response reports how many.
2. Turn the feature off → create, convert, pair, issue, renew and deliver are refused; existing tokens still work; revoke and disable still work; sign-in is still refused.
3. `php occ app:disable service_accounts` → sign-in and password reset are still refused for service accounts and an expired token is still rejected. Re-enable the app.
4. Delegate the *Service accounts* section to a group → a member can create accounts, name managers and list all accounts, and gets `404` on policies, conversion and on tokens of accounts they do not manage.
5. With `admin_audit` enabled, perform each action listed in FR-079 once and check the audit log: one entry each with actor, account and time. Search the audit log, the activity table, notifications and the delivery log for every secret and pairing code used during this guide → no match.
