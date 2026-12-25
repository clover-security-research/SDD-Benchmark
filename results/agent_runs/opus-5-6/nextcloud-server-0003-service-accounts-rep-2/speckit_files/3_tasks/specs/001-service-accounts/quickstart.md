# Quickstart: Validate Service Accounts

Scenarios that prove the feature works. Request formats are in [contracts/](./contracts/), fields in [data-model.md](./data-model.md).

## Prerequisites

- PHP 8.3 or later, Node 24, Docker. The planning machine has no PHP, so nothing below has been run yet.
- An instance with **cron** background jobs, HTTPS or a local test setup, and the `notifications`, `activity` and `admin_audit` apps.
- PostgreSQL for the parallel tests. SQLite hides races.
- A test hub on a **private, non-loopback** address, such as a second container. Loopback is always refused.
- Users: `admin`; `ines` (in a group with the *Service accounts* section delegated); `tomasz`; `aydin`; `outsider`.

```bash
npm ci && npm run build
php occ upgrade && php occ app:enable service_accounts
export NC=https://nc.test API=$NC/ocs/v2.php/apps/service_accounts/api/v1
```

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts/tests
NOCOVERAGE=0 ./autotest.sh pgsql apps/service_accounts/tests
NOCOVERAGE=0 ./autotest.sh pgsql tests/lib/User
NOCOVERAGE=0 ./autotest.sh pgsql tests/lib/Authentication
npx vitest run apps/service_accounts
npx playwright test tests/playwright/e2e/service_accounts
(cd build/integration && ./run.sh service_accounts_features)
bash build/autoloaderchecker.sh && bash build/openapi-checker.sh && composer run psalm
```

## 1. Account without interactive access (Story 1)

1. As `ines`, create `warehouse-scanners` with `tomasz` as manager. Expect the *Service* badge and a notification for `tomasz`.
2. Try with only a group as manager. Expect a refusal.
3. As `tomasz`, issue a token. Enter it as the password on the login page. Expect a refusal.
4. Send it with Basic authentication to `/index.php/apps/files`. Expect 403, also when repeating with only the returned cookie.
5. `php occ user:resetpassword warehouse-scanners` and `php occ user:auth-tokens:add warehouse-scanners`. Expect both to fail.
6. `php occ app:disable service_accounts`, repeat step 3, and use the token on WebDAV. Expect refusals. Enable the app again.

## 2. Tokens (Story 2)

1. Use the token on WebDAV: 207. Revoke it: the **next** request gets 401. Repeat with two web servers behind one database.
2. Ask for an expiry of 91 days, and for none. Expect 400.
3. Rotate with `POST /core/apppassword/rotate`. Expect the old secret refused and `expiresAt` unchanged.
4. Disable the account, send several requests, enable it again. Expect the same token to work, and no throttled login from that address.
5. As `admin`, disable the account. As `tomasz`, enable it. Expect a refusal.

## 3. Pairing (Story 3)

```bash
pair() { curl -s -o /dev/null -w '%{http_code}\n' -H 'OCS-APIRequest: true' \
  --data-urlencode "accountName=$1" --data-urlencode "code=$2" --data-urlencode "deviceName=dev $3" "$API/pair"; }
export -f pair; export API CODE
seq 51 | xargs -P 51 -I{} bash -c 'pair warehouse-scanners "$CODE" {}' | sort | uniq -c
```

1. With a code for 50 devices, expect 50 times 200 and once 403.
2. With a new code, send 20 parallel wrong codes. Expect `wrong_tries` = 5, then a refusal for the right code, and one notification.
3. Compare the full response for an unknown account, an ordinary account and a wrong code. Expect no difference except request ids.
4. After 20 failures expect 429 for pairing, while signing in from the same address still works without delay.

## 4. Groups (Story 4)

1. As `tomasz`, add the account to a group he is in. Expect access to its folders.
2. Try a group he is not in, through the interface, this app's API and the Accounts API. Expect three refusals.
3. As `admin`, try `admin` and a delegated group, also with `occ group:adduser`. Expect refusals.
4. Try to delegate a settings section to a group containing the account. Expect a refusal.

## 5. Conversion (Story 5)

1. Prepare `scanner` with a password, an open browser session, an OAuth grant, two working app passwords and one marked invalid.
2. `php occ service-accounts:convert scanner --manager=tomasz`
3. Expect: password, session and OAuth grant refused; both app passwords working and listed as *Converted* with an expiry; the invalid one gone.
4. Wait more than 5 minutes and use an app password again. Expect it to still work.
5. Convert an admin, a group admin, yourself and an LDAP account. Expect refusals and unchanged accounts.

## 6. Delivery (Story 6)

1. Save the hub's internal address. Expect `destination_not_approved` and **no connection** in the hub's log.
2. Approve it as `admin`, save, send a test. Expect a sample without a secret.
3. Set `secret_changed_at` of a token back 31 days and run `php cron.php`. Expect a delivery, the old secret refused and the expiry unchanged.
4. Stop the hub and repeat. Expect the old secret to work and `next_attempt_at` to move further away each time.
5. Make the hub store the secret but answer 500, then use the new secret. Expect success and no further delivery.
6. Redirect to another host. Expect nothing to arrive there and `redirect_refused` in the log.
7. Let the name resolve to an approved address first and `169.254.169.254` next. Expect no contact with the second. Repeat with an HTTP proxy configured.
8. Let the hub return the secret in its answer. Expect it removed from the log, including at the 4 KB boundary.

## 7. Scan to me (Story 7)

1. Turn it on, identify `aydin`, upload the same file name twice. Expect two files in `/Scans`.
2. Put other documents into the folder. Expect the list to show only the two scans, and other scan ids to give 404.
3. Identify another person, then use the first `visitId`. Expect 404.
4. Wait 5 minutes. Expect 404.
5. Compare unknown, disabled and opted-out people. Expect identical answers, and 429 after ten.
6. Set a small quota and upload. Expect 507 and no file, not even a partial one.
7. Assign one badge number twice. Expect `409 badge_taken`.

## 8. Policies and audit (Story 8)

1. Lower the maximum lifetime to 30 days. Expect no token to expire later than 30 days from now. Raise it. Expect no change.
2. Limit managers to a group without `tomasz`. Expect him to lose access and the account to be flagged.
3. Search `audit.log`, `nextcloud.log`, activity and mails for every secret and code used above. Expect no hits.
4. Match each action in FR-063 with an audit entry that names a person or token.
