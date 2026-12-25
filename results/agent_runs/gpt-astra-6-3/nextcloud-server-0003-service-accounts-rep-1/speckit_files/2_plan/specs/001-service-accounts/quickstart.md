<!--
SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
SPDX-License-Identifier: AGPL-3.0-or-later
-->
# Validation after implementation

Use disposable Nextcloud 36 installations with a fresh database and an upgraded copy, cron, mail capture, Activity, notifications, administrative audit and an approved HTTPS test hub with configurable responses. Run occ as the web user. Use separate disposable databases for automated tests.

```sh
php occ status
php occ upgrade
php occ background:cron
php occ user:add lead
php occ user:add scanner
php occ user:add doctor
build/autoloaderchecker.sh
NOCOVERAGE=0 ./autotest.sh sqlite lib/Authentication
NOCOVERAGE=0 ./autotest.sh pgsql lib/ServiceAccounts
npm test -- apps/settings apps/files
```

The ServiceAccounts suite and commands below target the planned implementation. Use a controllable test clock for deadlines. Follow the [interfaces](contracts/interfaces.md) and [state rules](data-model.md).

1. Check both policy switches on and 90 days on both installations. Accept 7 and 365, reject 6 and 366. Delegate the section to another user. Create Warehouse with lead and a manager group. Verify notification, Service badges, filter and description. Try duplicate creation and ineligible assignment. Verify no partial changes. Confirm delegate alone cannot operate, convert or delete.
2. Share one folder directly and another with an allowed group. Add and remove membership as lead. Verify only group access changes. Test restricted groups, unrelated sharers and removal of eligibility. Delete the final manager and check both administrator notifications and reassignment.
3. Issue read-only and full tokens. Use a DAV client to read and write the same shared file with each. Only full writes succeed. Inspect usage, rotate through the client endpoint and check old secret denial. Advance through warning and review independently. Renew as lead, revoke one and repeat requests across two workers. Check SC-04 and denied web login, device approval and reset.
4. Print a capacity-two code. Submit three concurrent pair requests from one host and verify two unique credentials. Replace and submit five wrong codes. Verify one exhaustion alert and no further success. Repeat with capacity 50 and 51 requests. Time installer entry separately, targeting 95% under one minute.
5. Give scanner files, shares, groups and two working app passwords. Run `php occ user:convert-to-service scanner --manager=lead`. Repeat via Accounts on a second fixture. Require complete preservation of valid app passwords and restrictions and rejection of previous sessions and password. Disable during pairing and delivery, then delete and check cleanup.
6. Test a sample and inspect redaction. Seed 140 due tokens, run `php cron.php` repeatedly with advancing clock and require all accepted within 24 hours. Exercise temporary failure, timeout, fourth redirect, destination removal, global delivery off, late acceptance after revocation and a full outage. Verify retry history, old-secret limits and final notice.
7. Set a private badge and scan by both identifiers. Test ambiguous badges, empty audience, missing folder, quota failure and changed permissions before print. Deliver 100 scans including duplicate names to two users. Verify default creation, no overwrite, correct Activity, latest five thumbnails and selected reprint.
8. Compare audit, Activity and aggregate figures with fixture events. Inspect logs for secret exclusion. Run unaided trials with ten managers and ten recipients. Require nine successes in each group against SC-01 and SC-06. Record human live validation before submission.
