<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Validation after implementation

Use a disposable Nextcloud 36 installation with dependencies installed, HTTPS, cron, mail capture, Activity, notifications, admin_audit and a controlled receiver. Run occ as the web server user. Use a separate disposable test database for autotest. From the repository root run:

```sh
php occ status
php occ upgrade
php occ background:cron
php occ group:add warehouse
php occ user:add manager
php occ user:add technical
npm run build
npm test -- apps/settings apps/files apps/files_sharing
NOCOVERAGE=0 ./autotest.sh sqlite tests/lib/ServiceAccounts
NOCOVERAGE=0 ./autotest.sh pgsql tests/lib/ServiceAccounts
```

The test paths and [interfaces](contracts/interfaces.md) target the planned implementation. Use injected clocks for deadline trials. Repeat live checks as a human contributor before submission.

1. Verify [defaults](data-model.md) on fresh install and upgrade. Delegate only Service accounts to a second person. Create warehouse-bot with manager as named owner. Verify notification and personal visibility, reject duplicate and group-only creation. Confirm delegate can inspect but cannot issue. As an unrelated person find the badge and description, share a folder directly and another through warehouse. Remove membership and verify only direct access remains. Remove manager eligibility and verify immediate denial and both admin alerts.
2. Restore ownership. Issue read-only and full tokens. Use a DAV client against /remote.php/dav/files/warehouse-bot/ to verify allowed reads and denied writes, usage IP and time. Renew at reminder, verify both channels, expiry denial and renewal with same secret. Rotate through the client route and check old-secret rejection. Revoke one and verify the other remains valid. Check overdue review independently.
3. Generate a two-slot invitation. Set BASE to the HTTPS origin and CODE to the printed six digits in a private shell. Run once per device with distinct names.

```sh
curl --silent --show-error -H 'OCS-APIRequest: true' -H 'Content-Type: application/json' \
  "$BASE/ocs/v2.php/core/service-accounts/pair?format=json" \
  --data-binary @- <<EOF_PAIR
{"account":"warehouse-bot","code":"$CODE","deviceName":"copier-1"}
EOF_PAIR
```

   Expect two distinct credentials then refusal. In integration tests synchronize 60 requests against 50 slots and assert exactly 50 distinct credentials. Interleave four mistakes, success and a fifth mistake on another code. Verify exhaustion alert, replacement, seven-day expiry and unaffected neighbors on the same network.

4. Prepare technical and a UI counterpart with files, shares, groups, active sessions and app passwords. Try an ineligible manager first and verify no changes. Run `php occ user:convert-service technical --manager=manager --description="Warehouse client"` and convert the counterpart from Accounts. Reconcile every credential and deadline. Confirm unchanged permitted DAV access, rejected old sessions, web login, Flow v2 and reset.
5. Register the receiver, test without a valid secret and advance 140 devices to day 30. Fail then recover before retry. Verify all acknowledgements within 24 hours and predecessor retirement. Repeat with persistent failure, redirects and timeouts. Inspect masked history, alert and original expiry. Change destination or disable delivery during retry and verify cancellation.
6. Enable scanning for warehouse. Test username and unique badge, duplicate names, default and selected folders, six files and newest five, preview, reprint and recipient Activity. Move a file, remove eligibility, duplicate a badge and remove a chosen folder in separate trials. Expect no unintended data or fallback.
7. Disable during pairing and delivery. Verify next-request denial, feature suspension with preserved records and deletion cleanup. Compare audit, Activity and metrics with trial counts. For SC-001, SC-002 and SC-006 recruit ten participants per role and require nine unaided successes per scenario, timing installer completion under one minute from address entry.
