<!-- SPDX-FileCopyrightText: 2026 Nextcloud GmbH and Nextcloud contributors
     SPDX-License-Identifier: AGPL-3.0-or-later -->

# Live validation for Nextcloud 36

Run after implementation on a disposable TLS-enabled installation. Use a separate database for automated tests. Prepare two browser profiles, a DAV client, SMTP capture, background cron, an approved test HTTPS receiver that can return 503 or 204 and a controlled clock for deadline exercises. Enable Activity, notifications and administrative audit on the test instance. Keep secrets out of shell history, screenshots and receiver logs.

From the checkout, as the instance owner, confirm the installed version and provision fixtures. These commands assume a configured server and unused fixture names.

```sh
php occ status
php occ user:add warehouse-lead
php occ user:add ward-person
php occ user:add backup-fixture
php occ group:add warehouse
php occ group:adduser warehouse warehouse-lead
php occ background:cron
```

Use Settings to delegate the Service accounts section to a separate test user, authorize the warehouse group for membership grants and configure the receiver approval. Give the backup fixture a file, a direct folder share and two working app passwords before conversion. Use the [interface contracts](contracts/interfaces.md) for request fields and actor permissions.

1. **Ownership (SC-03).** As delegate create Warehouse scanners, assign warehouse-lead, then sign in as the lead and verify the notification. Share a folder directly with the account. Add and remove warehouse membership from Personal settings. Verify the group share appears/disappears via DAV and the direct folder remains visible. Try managing another account and granting an administrative group. Both must be denied. Check badge/filter in Accounts and badge/description in sharing search.
2. **Conversion and review (SC-02).** Run `php occ service-account:convert backup-fixture --manager=warehouse-lead`. Repeat the conversion scenario from Accounts with another fixture. Each old password must still fetch the original file after the native password recheck interval; its inventory entry retains scope and shows unknown historical values where appropriate. Try web login, previously open browser session, password reset and Login Flow v2 approval. All must fail. Create a Files read-only token, read a file, then try PUT. Renew and self-rotate it, repeat the read/write check, verify only the new secret works. Advance to the seven-day reminder, run `php -f cron.php`, and check in-app and SMTP delivery once per due deadline. Cross the review deadline, verify all access suspends, then confirm review. Revoke one token and verify its siblings still work. After account disablement they must all fail, even immediately after a cached successful request.
3. **Installer (SC-01).** Print a two-slot sheet. Enter its server address, account, code and distinct device names from three clients concurrently behind one address. Time first successful setup (under one minute). Two clients receive distinct working secrets. The third receives none. Repeat at capacity 50 and count unique inventory IDs. Test a fresh code at seven days and one after five wrong entries. Verify exhaustion notice, single-click replacement and continued access by already paired devices.
4. **Handover (SC-04).** Register the approved receiver as an integration, send a test, and inspect history. The sample contains no live secret. Seed 140 active tokens through the issuance endpoint; advance 30 days with review still current. Return 503, run scheduled work, then switch to 204 during the retry window. Check the old token before acknowledgement and the replacement immediately afterwards. Verify 140 distinct acknowledgements and no old credentials remaining. Repeat with a lost acknowledgement, disabled delivery, receiver change and revocation during retry. Simulate 24 hours of outage and a stopped worker at cutoff. Verify terminal denial and manager notice, then issue a fresh token. Exercise three approved redirects, a fourth redirect, an unapproved target and a slow receiver. Only approved deliveries within ten seconds succeed. Check bounded and redacted attempt diagnostics.
5. **Ward copier (SC-05).** Enable Scan to me for a group containing two people. Set one person's folder to Documents/Referrals and leave the other's unset. Identify each by username and badge and upload six distinguishable files, including duplicate names. Verify actual names, no overwritten files, literal /Scans on first delivery and recipient Activity naming the copier. Confirm as the matching signed-in recipient and list, preview and retrieve the newest five. Switch people, retry the earlier selection, move a selected file and remove a person from the allowed group. No stale preview or download succeeds. Repeat upload with an ambiguous badge, full quota and unavailable explicit folder. Verify clear device failure and unchanged files.
6. **Operations (SC-06).** Compare inventory and metric samples before/after creation, conversion, pairing, manual and automatic rotation, scan and print. Check the first-pair latency, daily counts and success fractions against fixture times and completed events. Inspect Activity and audit with secrets masked. Remove the last effective manager through a group change and verify both admin audiences receive an alert. Suspend the feature, check DAV, pairing and delivery, then restore policy and verify retained state. Delete a fixture as admin and check all credentials and delivery history disappear under normal user-deletion behavior.

For the automated layer run the native token suite with both supported test configurations below, then the new service-account suites, changed app tests and affected Vue specs. Verify installation and upgrade defaults separately. The contributor should repeat the live exercises before submission.

```sh
NOCOVERAGE=0 ./autotest.sh sqlite lib/Authentication/Token
NOCOVERAGE=0 ./autotest.sh pgsql lib/Authentication/Token
npm run test -- apps/settings/src
bash build/autoloaderchecker.sh
```
