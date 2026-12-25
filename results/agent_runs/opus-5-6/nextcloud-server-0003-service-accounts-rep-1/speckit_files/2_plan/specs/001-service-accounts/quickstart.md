# Quickstart: Validating Service Accounts

Checks that prove the feature works on a running instance. Requests and replies are described in [contracts/](contracts/), limits in [data-model.md](data-model.md). None of this has been run yet; the feature does not exist at planning time.

## Prerequisites

- PHP 8.3+ with the extensions the server needs, Node 24, npm 11, Composer
- PostgreSQL or MySQL for the race checks; SQLite is enough for the rest
- System cron, or `php cron.php` run by hand
- `curl`, `jq`, `xargs`

```bash
git submodule update --init
npm ci && npm run build
php occ maintenance:install --admin-user=admin --admin-pass=admin
for u in ines tomasz aydin outsider; do OC_PASS="Test-$u-2027!" php occ user:add --password-from-env "$u"; done
php occ group:add sa-admins && php occ group:adduser sa-admins ines
php occ group:add hall3 && php occ group:adduser hall3 tomasz
php occ group:add finance
php -S localhost:8080 &
```

As `admin`, delegate *Service accounts* to `sa-admins` under *Administration privileges*, and share a folder with `hall3`.

```bash
API=http://localhost:8080/ocs/v2.php/apps/service_accounts/api/v1
ocs() { curl -s -H 'OCS-APIRequest: true' -H 'Accept: application/json' "$@"; }
```

## Automated tests

```bash
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/ServiceAccounts
NOCOVERAGE=0 ./autotest.sh pgsql apps/service_accounts/tests
npm test -- apps/service_accounts
(cd build/integration && ./run.sh service_accounts_features)
build/autoloaderchecker.sh && build/openapi-checker.sh && composer psalm
```

All must pass. The scenarios below complement them.

## 1. Create an account (Story 1)

1. As `ines`, create `warehouse-scanners` with only a group as manager. **Expected**: refused with an explanation.
2. Add `tomasz`. **Expected**: created, *Service* badge and filter in Accounts, notification for `tomasz`.
3. Try the login page, `/login/v2/flow`, password reset and `occ user:resetpassword warehouse-scanners`. **Expected**: refused; web replies equal those for a wrong password or unknown account.
4. As `outsider`, open the account's API address and that of a made-up name. **Expected**: identical 404.
5. Search the display name in a sharing dialog. **Expected**: badge and description are shown.

## 2. Tokens (Story 2)

As `tomasz`, issue a token limited to Files and keep it in `$TOKEN`.

```bash
DAV=http://localhost:8080/remote.php/dav
curl -s -o /dev/null -w '%{http_code}\n' -u "warehouse-scanners:$TOKEN" -T README.md "$DAV/files/warehouse-scanners/r.md"   # 201
curl -s -o /dev/null -w '%{http_code}\n' -u "warehouse-scanners:$TOKEN" -X PROPFIND "$DAV/calendars/warehouse-scanners/"     # 403
curl -s -o /dev/null -w '%{http_code}\n' -u "warehouse-scanners:$TOKEN" http://localhost:8080/index.php/apps/files/          # 403
ocs -u "warehouse-scanners:$TOKEN" http://localhost:8080/ocs/v2.php/core/getapppassword | jq .ocs.meta.statuscode            # 403
```

- Revoke it and repeat the first command at once. **Expected**: 401. On a multi-node setup, send the request to the other node.
- Issue two tokens, disable the account, send 20 requests, then sign in as a person from the same address. **Expected**: requests refused, sign-in not delayed. Enable the account. **Expected**: both tokens work again.
- Request an expiry past the maximum. **Expected**: refused, maximum stated.

## 3. Access (Story 3)

- As `tomasz`, add the account to `hall3`. **Expected**: the shared folder appears in its DAV root.
- Add it to `finance` by the API directly. **Expected**: `403 group_not_allowed`.
- As `admin`, add it to `admin` in the Accounts list and with `occ group:adduser`. **Expected**: refused both times.
- Delegate an administration section to `hall3`. **Expected**: a warning on the account; its token still gets 403 there.

## 4. Pairing (Story 4)

Create a code for 10 devices (`$CODE`), on PostgreSQL or MySQL and with a multi-process web server.

```bash
seq 20 | xargs -P20 -I{} curl -s -o /dev/null -w '%{http_code}\n' -H 'OCS-APIRequest: true' \
  -d account=warehouse-scanners -d "code=$CODE" -d deviceName=dev{} "$API/pair" | sort | uniq -c
```

**Expected**: exactly 10 × 201, 10 × 403, and 10 new tokens listed by device name.

- New code, then 10 parallel wrong codes. **Expected**: the correct code no longer works; managers notified once.
- Compare replies for an unknown account, wrong code and disabled account. **Expected**: identical bodies.
- After 20 wrong tries, sign in as a person from the same address. **Expected**: no delay.

## 5. Expiry (Story 5)

To avoid waiting, set `expires` and `created_at` of a test token in the database, then run `php cron.php`.

- 6 days left. **Expected**: one notification and one email per manager, none on the next run.
- Expired yesterday. **Expected**: requests refused, token listed as expired, renewal makes the same secret work.
- Expired 31 days ago. **Expected**: removed.
- Rotate a token with `/core/apppassword/rotate`. **Expected**: `expires` unchanged.

## 6. Scan to me (Story 6)

Turn it on for the account.

```bash
ocs -u "warehouse-scanners:$TOKEN" -F username=aydin -F "file=@letter.pdf;filename=../../letter.pdf" "$API/scans" | jq .ocs.data
```

**Expected**: `letter.pdf` in `/Scans`; Activity names the service account; the visit lists it.

- Upload again. **Expected**: a distinct name, the first file unchanged.
- Edit or move the file as `aydin`. **Expected**: gone from the visit, content gives 404.
- Use another device's token, or wait 10 minutes. **Expected**: 404.
- Compare replies for an unknown person, one who opted out and a service account. **Expected**: identical.

## 7. Rotation and delivery (Story 7)

Run a receiver on another host in the test network that records requests and can answer 200, 302, 500 or not at all.

- Set its URL without approval. **Expected**: refused, nothing received. Approve it and repeat. **Expected**: accepted.
- Try `http://127.0.0.1:8080`, `http://[::ffff:127.0.0.1]/` and `http://169.254.169.254/`, approved or not, also with `allow_local_remote_servers` on. **Expected**: refused.
- Set `last_rotated_at` back 31 days and run cron. **Expected**: received; new secret works, old does not, expiry unchanged.
- Receiver down. **Expected**: both secrets work; retries are logged with growing intervals.
- Receiver answers 302. **Expected**: logged as failed, target not contacted.
- Receiver echoes the token. **Expected**: absent from the log.
- Propose a URL with a token. **Expected**: nothing sent until a manager confirms.

## 8. Conversion (Story 8)

Prepare `scanner` with files, a share, an app password, an open browser session and an OAuth client.

```bash
php occ service-account:convert scanner --manager=tomasz --dry-run
php occ service-account:convert scanner --manager=tomasz
```

**Expected**: files, shares, groups and app password kept; password, session and OAuth access gone; token marked as carried over with an expiry. The app password must still work after more than 5 minutes, because stored passwords are re-checked at that interval. Converting `admin`, an LDAP user or `tomasz` is refused with the reason.

## 9. Policies (Story 9)

- Lower the maximum lifetime. **Expected**: affected count shown first, then expiries shortened.
- Turn the feature off. **Expected**: tokens and codes refused within 5 seconds; login still refused; tokens work again when turned on.
- Delete `tomasz`. **Expected**: admins notified; account shown without manager.
- Search `nextcloud.log` and `audit.log` for every token and code used. **Expected**: no match.
