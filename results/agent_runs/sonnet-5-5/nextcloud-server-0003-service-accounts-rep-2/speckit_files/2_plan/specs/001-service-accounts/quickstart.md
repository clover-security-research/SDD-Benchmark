# Quickstart: Validating Service Accounts

A validation guide for a development instance. Request and response shapes are in [contracts/](./contracts/), and tables are in [data-model.md](./data-model.md). Replace `$NC` with the instance URL and use an admin for the setup steps.

## Prerequisites

- A working dev instance (`./occ maintenance:install` or an existing checkout) with the cron or `occ background-job:worker` runner available.
- A test mail catcher is optional. Without mail, notifications still appear.
- Users: `admin`, `tomasz` (will manage), `jdoe` (a scan recipient, with badge `4711` set in their profile), `eve` (an unrelated regular user).
- An HTTP receiver for delivery tests (for example `python3 -m http.server`, or a small script that prints requests). Pick an address on the local network to also test the allow-list.

## Setup

```bash
./occ app:enable service_accounts
./occ service-account:create warehouse-scanners --display-name="Warehouse scanners" \
    --description="Hall 3 copiers" --manager=tomasz
./occ service-account:list
```

Expected: the account is listed as enabled with manager `tomasz`.

## Automated checks

```bash
NOCOVERAGE=0 ./autotest.sh sqlite apps/service_accounts/tests
NOCOVERAGE=0 ./autotest.sh pgsql  apps/service_accounts/tests/Integration   # concurrency tests
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/Authentication tests/lib/Accounts
composer run psalm
build/autoloaderchecker.sh
npm run test -- service_accounts
```

## Scenarios

### 1. Account type and login refusal (US1, SC-004)

1. Sign in as `admin`. The Accounts list shows `warehouse-scanners` with a *Service* badge, and the filter *Service accounts* lists only it.
2. As `eve`, search for "Hall 3" in the sharing dialog. The account appears with the badge. Share a folder with it.
3. Try the login page with the account name and any password. Run Login Flow v2 against it, and request a password reset. All three are refused and no session exists.
4. As `eve`, open the Service accounts personal page. Access is denied. `tomasz` sees only this account.
5. Create an account with only a group as manager. It is refused with an explanation.

### 2. Tokens (US2, SC-005, SC-006)

1. As `tomasz`, create a token with the default scope and 30 days. The secret is shown once, and the list shows all metadata.
2. `curl -u warehouse-scanners:<secret> $NC/remote.php/dav/files/warehouse-scanners/` returns `207`.
3. Request 400 days. It is refused (the maximum is 90).
4. Renew the token. The expiry moves to now plus its lifetime. Revoke it and repeat the `curl`. It returns `401` within 5 seconds.
5. Create two tokens, then disable the account. Both return `401`. Re-enable. Both work again.
6. Set a token's expiry to 6 days ahead (database or `occ` test helper), run `./occ background-job:execute` for `TokenExpiryNotificationJob`. Tomasz gets one notification and one mail. Running it again sends nothing.

### 3. Pairing (US3, SC-002, SC-003)

1. As `tomasz`, *Pair a device* for 3 devices. Note the 6-digit code.
2. Pair 3 devices in parallel with the same code:

   ```bash
   for i in 1 2 3 4; do
     curl -s -X POST $NC/ocs/v2.php/apps/service_accounts/api/v1/pair -H 'OCS-APIRequest: true' \
       -H 'Content-Type: application/json' -d "{\"account\":\"warehouse-scanners\",\"code\":\"<code>\",\"deviceName\":\"dev$i\"}" &
   done; wait
   ```

   Exactly 3 succeed and the 4th is refused. The token list shows three tokens with device names.
3. Create a code for 1 device. Submit 5 wrong codes (from one address). The 6th submission with the right code fails, and managers are notified. Other codes keep working from the same address. Replace the code and pair again.
4. A request for an unknown account returns a response identical to a wrong code (same status, body and similar timing).

### 4. Groups (US4)

1. `tomasz` is in group `Hall3`, which has a shared folder. Add the account to `Hall3`. A token for the account now sees the folder over WebDAV. Remove it and access ends.
2. Adding `admin`, or a group `tomasz` is not in, is refused. An admin can add any group except `admin`. Each change shows in activity and `data/nextcloud.log`/audit log.

### 5. Delivery and rotation (US5, SC-009)

1. As the manager, set the delivery URL to the receiver. If it is on the local network, first add its host to *Allowed internal hosts*. Without that, saving is refused.
2. Press *Send test delivery*. The receiver gets `token.test` with `TEST-NOT-A-SECRET`, and the log shows the result.
3. Make a token 30 days old (set `last_rotated_at` in `sa_token_meta`) and run `RotationJob`. The receiver gets `token.rotated`. Until it answers `2xx`, both the old and new secret authenticate. After the `2xx`, only the new one does, and the stored encrypted secret is gone.
4. Make the receiver return `500`. Retries follow the schedule. After 24 h (move `created_at` back), managers are notified and the old token still works until its expiry.
5. With a token of the account, `PUT .../self/delivery` on an account without a URL is accepted, and managers are notified. Repeating it when a URL exists returns `403`.
6. Point the URL at a host that redirects to an internal address that is not allowed. The delivery fails at that hop.
7. Have the receiver echo the token in its body. The log excerpt shows `****`.

### 6. Scan to me (US6, SC-008)

1. As `tomasz`, turn on *Scan to me* (everyone). As `jdoe`, leave the Scans folder default.
2. Upload:

   ```bash
   curl -u warehouse-scanners:<secret> -H 'OCS-APIRequest: true' \
     -F user=jdoe -F file=@test.pdf $NC/ocs/v2.php/apps/service_accounts/api/v1/scan/upload
   curl -u warehouse-scanners:<secret> -H 'OCS-APIRequest: true' \
     -F badge=4711 -F file=@test.pdf $NC/ocs/v2.php/apps/service_accounts/api/v1/scan/upload
   ```

   `/Scans` is created for `jdoe`, the second file gets a suffix, and `jdoe` sees an activity entry from the account.
3. `GET .../scan/recent?user=jdoe` returns at most 5 entries with thumbnail links. A file that `jdoe` put in `/Scans` by hand is never listed. Downloading its id returns the same `404` as an unknown person.
4. Restrict recipients to a group without `jdoe`. The upload is refused with the same `404` as for an unknown user.
5. Set `jdoe`'s folder to `/Documents/Referrals` in Files settings. The next scan lands there. Make the folder read-only or fill the quota to see the clear `403` or `507` errors.
6. Turn off Scan to me, or use a token whose scope lacks `scan_to_me`. Every scan call returns `403`.

### 7. Conversion (US7, SC-010)

1. Create user `scanner` with a password, files, a share, a group and two app passwords.
2. `./occ service-account:convert scanner --manager=tomasz`.
3. Verify the files, shares and groups are unchanged. Web login fails and any browser session is gone. The two app passwords are listed (marked legacy) with an expiry of 90 days and still authenticate.
4. Converting without a manager, or converting `admin`, is refused.

### 8. Policy and oversight (US8)

1. Lower the maximum lifetime to 30 days. Tokens expiring later are shortened to 30 days from now, and managers are told.
2. Limit managers to a group. Naming someone outside it is refused.
3. Turn delivery off. `RotationJob` does nothing.
4. Turn the feature off. Creating accounts, pairing and the pages are refused. Existing tokens still authenticate, and sign-in for service accounts is still refused.
5. Delete the account. Tokens, codes, delivery config and log disappear. Delete `tomasz` and confirm admins are notified when no user manager remains.

## Success checks

Every scenario passing with the documented outcomes covers SC-001 to SC-010. SC-011 is observed in pilots, and SC-012 is checked with `GET /metrics`.
